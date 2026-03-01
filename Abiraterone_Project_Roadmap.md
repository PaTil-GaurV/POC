# Medical Drug Suggestion Tool - Project Roadmap

## 1. Project Overview
This project acts as an AI-powered medical writing assistant. It allows users to write text in an editor, analyzes the text, and provides medical content suggestions and citations from a curated vector database of medical documents. Currently, the scope is limited to the drug "abiraterone" (Zytiga).

## 2. Technology Stack Selection
*   **Frontend:** Streamlit (*Open-source, Python-driven, highly suitable for fast MVP AI interfaces*)
*   **Backend:** FastAPI (*Python, highly performant, open-source*)
*   **AI/LLM:** Google Gemini API (*For generating suggestions contextually based on Vector DB retrieval*)
*   **Document Export:** Python open-source libraries `python-docx` (for Word) and `reportlab` or `pdfkit` (for PDF)
*   **Vector Database Options (Open Source):**
    *   **ChromaDB (Highly Recommended):** It is open-source, runs locally as a library or self-hosted server, integrates natively with Python/LangChain, and is very simple to set up for prototypes.
    *   **Qdrant:** Excellent open-source option, available locally or via Docker. Very fast and scalable.
    *   **Milvus / Zilliz (local):** Good but might be overkill for a small prototype.
    *   *Decision:* **ChromaDB** is the best choice for this project due to its lightweight nature and ease of integration with FastAPI and Python.

## 3. System Architecture
1.  **Data Scraping/Collection:** Python scripts pull articles from PubMed, MedlinePlus, ClinicalTrials.gov, and DrugBank for the keyword "abiraterone".
2.  **Data Processing:** Text is extracted, cleaned, chunked into smaller paragraphs, and converted into vector embeddings.
3.  **Vector Store (ChromaDB):** Embeddings and metadata (source URL, title, document type) are stored here.
4.  **FastAPI Backend:** Exposes endpoints to search the vector DB based on the user's drafted text, construct prompts, call the Gemini API to format multiple suggestions, and return citations.
5.  **Streamlit Frontend:** Provides the text area editor, Suggestion logic, multiple-choice UI for suggestions, and Document Export functionality.

---

## 4. Step-by-Step Implementation Roadmap

### Phase 1: Data Collection & Preprocessing
**Objective:** Gather the knowledge base for "abiraterone" from the specified sources.
1.  **Source APIs/Scraping:**
    *   *PubMed:* Use the `Biopython` library (Entrez API) to search and download scientific abstracts for "abiraterone".
    *   *ClinicalTrials.gov:* Use their public REST API to pull trial summaries and results.
    *   *MedlinePlus:* Use the MedlinePlus Web Service API.
    *   *DrugBank:* Download the open-source dataset (if available) or use web scraping (e.g., `BeautifulSoup`) on relevant public pages.
2.  **Text Extraction & Cleaning:** Write Python scripts to clean HTML/XML tags and extract plain text.
3.  **Chunking:** Use LangChain's `RecursiveCharacterTextSplitter` to split documents into ~500-1000 word chunks. Keep track of metadata (Source Name, URL, Title) which will act as your Wikipedia-style citations.

### Phase 2: Vector Database Setup
**Objective:** Store chunks intelligently for semantic search.
1.  **Initialize ChromaDB:** Set up a local ChromaDB instance.
2.  **Embedding Generation:** You can use Google Gemini's Embedding API (`models/embedding-001`) or a free open-source HuggingFace model (`sentence-transformers/all-MiniLM-L6-v2`) to turn text chunks into vectors.
3.  **Populate DB:** Loop through the chunked documents, generate embeddings, and insert them into ChromaDB along with their source metadata.

### Phase 3: Backend API Development (FastAPI)
**Objective:** Bridge the database, AI, and frontend.
1.  **Project Initialization:** Create a FastAPI application running on `uvicorn`.
2.  **Endpoint 1: `/get-suggestions` (POST):**
    *   Accepts the user's current sentence/paragraph from the editor.
    *   Converts the input into a vector embedding.
    *   Queries ChromaDB for the Top 3-5 most semantically similar document chunks.
    *   Constructs a prompt containing the user's text and the retrieved DB chunks.
    *   Calls **Google Gemini API** with the prompt: *"Based on the user's text and the provided context, generate 3 distinct completion suggestions. Format them nicely and include the source metadata as citations."*
    *   Returns the suggestions and their citations (metadata) as a JSON array to the frontend.
3.  **Endpoint 2: `/export-document` (POST):**
    *   Accepts the final text from the frontend editor.
    *   Uses `python-docx` to generate a `.docx` file or `reportlab` to generate a `.pdf`.
    *   Returns the file as a downloadable streaming response.

### Phase 4: Frontend Development (Streamlit)
**Objective:** Build the User Interface.
1.  **Editor UI:** Create a large `st.text_area` acting as the main editor, managed via Streamlit's `st.session_state`.
2.  **Suggestion Trigger:** Add a "Get Suggestions" button below the editor.
3.  **Display Suggestions:** When clicked, send the typed text to the FastAPI backend. Display the returned suggestions in a visually distinct way (e.g., using `st.expander` or radio buttons with "Select this suggestion" buttons underneath each).
4.  **Insert Logic:** When a user selects a specific suggestion, append the selected text and its `[Citation]` to the editor's text state and rerun the app to refresh the text box.
5.  **Export Buttons:** Add "Export to Word" and "Export to PDF" buttons. These will trigger the FastAPI export endpoint and utilize Streamlit's `st.download_button` to serve the resulting file natively.

---

## 5. Next Steps to Kick-Off
1.  **Create Project Directories:** Set up `frontend/`, `backend/`, and `data_ingestion/` folders.
2.  **Create Virtual Environment:** `python -m venv venv`
3.  **Install Requirements:** 
    ```bash
    pip install fastapi uvicorn streamlit chromadb langchain google-generativeai python-docx reportlab beautifulsoup4 biopython requests
    ```
4.  **API Keys:** Obtain your Google Gemini API Key and set it in a `.env` file.
5.  **Start Coding:** Begin with Phase 1 (Data Collection scripts) to secure your dataset before building the API.
