# MedAssist: Abiraterone Project - Complete System Explanation

This document serves as a comprehensive technical guide explaining the **MedAssist AI Medical Writing Tool**, developed specifically for the study and documentation of the cancer drug **Abiraterone**.

It covers the project architecture, data flow, setup, and distinct modules developed to create the Retrieval-Augmented Generation (RAG) system.

---

## 🏗️ 1. Architecture Overview

MedAssist uses a standard decoupled client-server architecture. It is built entirely in Python using modern, fast, and asynchronous frameworks.

The system is composed of three distinct boundaries:
1. **Data Ingestion Pipeline**: Scrapes medical websites, chunks the text, and vectorizes it.
2. **FastAPI Backend (RAG Engine)**: Acts as the intelligence layer. It receives user text, searches the vector database for relevant medical evidence, and prompts the Google Gemini AI to generate intelligent completions.
3. **Streamlit Frontend (UI)**: Provides a simple, reactive web application for doctors/researchers to draft documents.

### Technology Stack
*   **Vector Database**: Custom Lightweight JSON-NumPy Store (to bypass Python 3.14 native binary issues with traditional vector stores).
*   **Backend framework**: `FastAPI` + `Uvicorn`
*   **Frontend framework**: `Streamlit`
*   **LLM Engine**: `Google Gemini 2.5 Flash` (for text completion) and `Gemini Embedding 001` (for vector embeddings).
*   **Data Scrapers**: `BioPython` (PubMed), `BeautifulSoup` (MedlinePlus), `requests` (ClinicalTrials.gov).

---

## ⚙️ 2. Core Modules Breakdown

### A. Data Ingestion Pipeline (`data_ingestion/`)
This module is responsible for building the localized "Brain" or "Knowledge Base" for the AI.

**1. `fetch_data.py`**
*   **Purpose**: Gathers raw text data from authoritative medical sources.
*   **How it works**:
    *   It hits the PubMed API (via Entrez) to pull scientific abstracts regarding "abiraterone".
    *   It hits MedlinePlus to pull health topic summaries.
    *   It hits ClinicalTrials.gov to pull brief summaries of ongoing or completed clinical trials.
    *   It cleans the HTML tags from the responses and dumps everything into a single file called `raw_abiraterone_data.json`.

**2. `ingest_to_db.py`**
*   **Purpose**: Converts the raw text into searchable mathematical vectors.
*   **How it works**:
    *   Loads the raw JSON file.
    *   Uses **LangChain's \`RecursiveCharacterTextSplitter\`** to chop the long articles into smaller, mathematically digestable "chunks" (500 characters each).
    *   Uses the **Google Gemini Embedding API (`models/gemini-embedding-001`)** to convert each text chunk into a dense vector array (a list of hundreds of floating-point numbers representing the semantic meaning of the text).
    *   Saves these vectors, along with the original text and source metadata (Title, URL), into `vector_store.json`.

### B. The Intelligence Engine (`backend/main.py`)
This is a FastAPI application that acts as the bridge between the UI and the AI.

**How the `/get-suggestions` endpoint works:**
1.  **Receive Input**: The frontend sends the user's currently drafted paragraph to this endpoint.
2.  **Embed User Query**: The backend converts the user's text into a vector using the same Gemini Embedding model used during ingestion.
3.  **Semantic Search (Cosine Similarity)**: The backend compares the user's vector against all the vectors in `vector_store.json` using **Cosine Similarity** mathematics. It ranks the chunks and picks the **Top 3** most mathematically similar (i.e., relevant) pieces of medical text.
4.  **Prompt Engineering**: It constructs a rigorous prompt for the `gemini-2.5-flash` model. The prompt explicitly instructs the AI to act as a medical assistant, provides the user's drafted text, and injects the Top 3 retrieved medical chunks as strict context.
5.  **AI Generation**: Gemini reads the context and generates 3 distinct ways to continue the user's sentence, ensuring the continuations are factual based *only* on the provided context.
6.  **Return Data**: The backend formats the AI's suggestions and attaches the exact Source Metadata (URL, Title, Origin) from which the AI derived its answer, sending it back to the frontend.

**The `/export-document` endpoint:**
*   Receives the final, complete text from the UI.
*   Uses the `python-docx` library to programmatically generate a `.docx` Microsoft Word file in memory and streams it back to the user as a downloadable file.

### C. The User Interface (`frontend/app.py`)
Built with Streamlit, this allows a user to interact with the backend without knowing how to code.

*   **Editor Area**: A large `st.text_area` where the user types their draft.
*   **"Get AI Suggestions" Button**: When clicked, it pauses the UI, displays a spinner, and sends the text to the FastAPI backend.
*   **Suggestions View**: Renders the 3 AI suggestions elegantly in expander boxes. Critically, it displays the **Citation (Source Name, Title, and clickable URL)** right below the suggestion so the doctor knows exactly where the medical fact came from.
*   **Append Logic**: Clicking "Append Suggestion" automatically adds the selected AI text *and its citation* to the main editor window.
*   **Export Button**: Triggers the backend export endpoint and uses Streamlit's native `st.download_button` to prompt a file save dialog for the `.docx` file.

---

## 🚀 3. System Data Flow Summary (The User Journey)

1.  **Preparation**: The developer runs `fetch_data.py` and `ingest_to_db.py` once. The Knowledge Base is created physically on the hard drive (`vector_store.json`).
2.  **Start Services**: The developer starts the FastAPI backend and Streamlit frontend.
3.  **User Interaction**: The user opens the web browser and types: *"Abiraterone acetate is commonly prescribed for"*
4.  **Action**: The user clicks "Get AI Suggestions".
5.  **RAG Flow**:
    *   Frontend -> (sends text) -> Backend.
    *   Backend -> (embeds text via Gemini API) -> Computes Math.
    *   Backend searches `vector_store.json` -> Finds chunks about prostate cancer treatments.
    *   Backend -> (sends user text + prostate cancer chunks) -> Gemini 2.5 LLM.
    *   Gemini -> (generates completion: *"...the treatment of metastatic castration-resistant prostate cancer."*) -> Backend.
    *   Backend -> (attaches PubMed citation) -> Frontend.
6.  **Resolution**: The user sees the suggestion, verifies the attached URL, clicks "Append", and exports the document.
