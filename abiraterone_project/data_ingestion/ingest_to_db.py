import os
import json
from langchain_text_splitters import RecursiveCharacterTextSplitter
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

def get_gemini_embedding(text):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY is missing from environment/env file. Cannot generate embeddings.")
        return []
        
    genai.configure(api_key=api_key)
    try:
        result = genai.embed_content(
            model="models/gemini-embedding-001",
            content=text,
            task_type="retrieval_document",
            title="Abiraterone Context"
        )
        return result['embedding']
    except Exception as e:
        print(f"Error generating embedding: {e}")
        return []

def ingest_data():
    input_file = "raw_abiraterone_data.json"
    if not os.path.exists(input_file):
        print(f"File {input_file} not found. Please run fetch_data.py first.")
        return

    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # Initialize Text Splitter for chunking
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        length_function=len,
    )

    vector_store = []
    chunk_id_counter = 0

    print("Chunking documents and fetching embeddings from Gemini...")
    for item in data:
        content = item.get("content", "")
        if not content:
            continue
            
        chunks = text_splitter.split_text(content)
        for chunk in chunks:
            # Get vector embedding from Gemini
            emb = get_gemini_embedding(chunk)
            
            if emb:
                vector_store.append({
                    "id": f"doc_{chunk_id_counter}",
                    "text": chunk,
                    "embedding": emb,
                    "metadata": {
                        "title": item.get("title", "No Title"),
                        "url": item.get("url", ""),
                        "source": item.get("source", "Unknown"),
                    }
                })
                chunk_id_counter += 1
                
        print(f"Processed item. Total chunks so far: {chunk_id_counter}")

    output_db = "data_ingestion/vector_store.json"
    os.makedirs("data_ingestion", exist_ok=True)
    with open(output_db, 'w', encoding='utf-8') as f:
        json.dump(vector_store, f)

    print(f"Ingestion complete. Lightweight Vector Store saved {len(vector_store)} chunks to {output_db}.")

if __name__ == "__main__":
    ingest_data()

