import os
import json
import numpy as np
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

# Initialize FastAPI app
app = FastAPI(title="Abiraterone Medical API")

# Load Vector Store
VECTOR_STORE_PATH = "./data_ingestion/vector_store.json"
vector_store = []
try:
    if os.path.exists(VECTOR_STORE_PATH):
        with open(VECTOR_STORE_PATH, 'r', encoding='utf-8') as f:
            vector_store = json.load(f)
        print(f"Loaded {len(vector_store)} chunks from vector store.")
    else:
        print("Warning: Vector store not found. Please run data ingestion.")
except Exception as e:
    print(f"Warning: Could not load vector store: {e}")

# Initialize Gemini GenAI Client
api_key = os.environ.get("GEMINI_API_KEY")
if api_key:
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-2.5-flash')
else:
    model = None
    print("Warning: GEMINI_API_KEY not found in .env")

def get_gemini_embedding(text):
    if not api_key:
        return []
    try:
        result = genai.embed_content(
            model="models/gemini-embedding-001",
            content=text,
            task_type="retrieval_query"
        )
        return result['embedding']
    except Exception as e:
        print(f"Error generating query embedding: {e}")
        return []

def cosine_similarity(vec1, vec2):
    vec1 = np.array(vec1)
    vec2 = np.array(vec2)
    return np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))

# Pydantic models for request/response
class SuggestionRequest(BaseModel):
    text: str
    num_suggestions: int = 3

class SourceMetadata(BaseModel):
    title: str
    url: str
    source: str

class SuggestionResult(BaseModel):
    id: int
    text: str
    citation: SourceMetadata

class SuggestionResponse(BaseModel):
    suggestions: list[SuggestionResult]

class ExportRequest(BaseModel):
    text: str

@app.get("/")
def read_root():
    return {"status": "Medical API is running."}

@app.post("/get-suggestions", response_model=SuggestionResponse)
def get_suggestions(req: SuggestionRequest):
    if not vector_store:
        raise HTTPException(status_code=500, detail="Vector Database is empty or not loaded.")
    if not model:
         raise HTTPException(status_code=500, detail="Gemini API Key not set.")

    try:
        # 1. Embed Query
        query_emb = get_gemini_embedding(req.text)
        if not query_emb:
            raise HTTPException(status_code=500, detail="Failed to embed query.")

        # 2. Retrieve Context via Cosine Similarity
        scored_docs = []
        for doc in vector_store:
            score = cosine_similarity(query_emb, doc['embedding'])
            scored_docs.append((score, doc))
        
        # Sort by score descending and take top 3
        scored_docs.sort(key=lambda x: x[0], reverse=True)
        top_docs = [doc for score, doc in scored_docs[:3]]
        
        # Format the retrieved context
        formatted_context = ""
        context_metadatas = []
        for i, doc in enumerate(top_docs):
            meta = doc['metadata']
            context_metadatas.append(meta)
            formatted_context += f"--- Document {i+1} ---\nSource: {meta['source']}\nTitle: {meta['title']}\nContent: {doc['text']}\n\n"

        # 2. Build the LLM Prompt
        prompt = f"""
You are an expert medical writing assistant specializing in the drug Abiraterone.
The user is writing a document and has provided the following drafted text:
'{req.text}'

Based on the medically verified context below, please generate {req.num_suggestions} distinct and professional continuations or relevant completions for the user's text.
Do not repeat the user's text, just provide the continuation. Ensure your suggestions are highly factual and derived ONLY from the provided context.

Context:
{formatted_context}

Format your response strictly as a JSON array where each element has:
- "text": The suggested continuation text.
- "source_index": The index (1, 2, or 3) indicating which context document you primarily used for this suggestion.

Reply ONLY with the raw JSON array.
"""
        # 3. Call Gemini
        response = model.generate_content(prompt)
        response_text = response.text.strip()
        
        # Clean up json formatting if the model wraps it in markdown blocks
        if response_text.startswith("```json"):
            response_text = response_text[7:-3].strip()
        elif response_text.startswith("```"):
            response_text = response_text[3:-3].strip()

        # Parse JSON
        import json
        try:
            suggestions_data = json.loads(response_text)
        except json.JSONDecodeError:
            raise HTTPException(status_code=500, detail=f"Failed to parse LLM response: {response_text}")

        # 4. Format Output with citations
        final_suggestions = []
        for i, item in enumerate(suggestions_data):
            src_idx = item.get('source_index', 1) - 1
            if src_idx < 0 or src_idx >= len(context_metadatas):
                src_idx = 0
            
            meta = context_metadatas[src_idx]
            final_suggestions.append(
                SuggestionResult(
                    id=i,
                    text=item.get('text', ''),
                    citation=SourceMetadata(
                        title=meta.get('title', 'Unknown'),
                        url=meta.get('url', ''),
                        source=meta.get('source', 'Unknown')
                    )
                )
            )

        return SuggestionResponse(suggestions=final_suggestions)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


from fastapi.responses import StreamingResponse
from docx import Document
import io

@app.post("/export-document")
def export_document(req: ExportRequest):
    try:
        # Create a new Word Document in memory
        document = Document()
        document.add_heading('MedAssist Document Export', 0)
        
        for paragraph in req.text.split('\n'):
            if paragraph.strip():
                document.add_paragraph(paragraph.strip())
                
        # Save to memory stream
        file_stream = io.BytesIO()
        document.save(file_stream)
        file_stream.seek(0)
        
        headers = {
            'Content-Disposition': 'attachment; filename="medical_document.docx"'
        }
        
        return StreamingResponse(
            file_stream, 
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers=headers
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating document: {e}")
