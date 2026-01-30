# Document Question Answering System using Batched Gemini API Calls

## Overview
This project is a **document question-answering system** built using **FastAPI** for the backend and supports Google Gemini API for LLM-powered responses. It allows users to upload PDF, TXT, or DOCX documents, process them into text chunks, ask questions, and retrieve answers with source references. The system also tracks sessions, token usage, and allows exporting conversation history as PDF.

---

## Project Structure
```
document_qa_system/
├── backend/
│   └── main.py            # FastAPI backend
├── docker-compose.yml      # Docker Compose file
├── .env.example            # Environment variables template
├── README.md               # Project documentation
└── frontend/               # Frontend (Streamlit or Gradio) if implemented
```

---

## Setup Instructions

### 1. Clone the Repository
```bash
git clone <your-repo-url>
cd document_qa_system
```

### 2. Create Environment File
Copy the example file and add your Gemini API key:
```bash
cp .env.example .env
```
Edit `.env` and set:
```
GEMINI_API_KEY="your_gemini_api_key_here"
API_PORT=8000
UI_PORT=8501
```

### 3. Build and Run Docker Services
```bash
docker-compose up --build
```
Check that both **api** and **ui** services are healthy.

### 4. Backend API Endpoints
- **Health Check**
  ```http
  GET /health
  Response: {"status": "ok"}
  ```

- **Upload Document**
  ```http
  POST /upload
  multipart/form-data: file=@yourfile.pdf
  Response: {"document_id": "<id>", "filename": "<name>", "message": "Document accepted for processing."}
  ```

- **Check Document Status**
  ```http
  GET /documents/{document_id}/status
  Response: {"document_id": "<id>", "status": "processing|completed|failed"}
  ```

- **Retrieve Chunks**
  ```http
  GET /documents/{document_id}/chunks
  Response: {"document_id": "<id>", "chunks": [{"chunk_id": 0, "text": "..."}, ...]}
  ```

- **Ask a Question**
  ```http
  POST /ask
  Body: {
    "session_id": "<optional>",
    "document_ids": ["<doc_id>"],
    "question": "Your question here"
  }
  Response: {
    "answer": "...",
    "session_id": "<id>",
    "source_chunks": [...],
    "batch_size": <integer>,
    "tokens_used": {"prompt_tokens": 0, "candidates_tokens": 0, "total_tokens": 0}
  }
  ```

- **View Session History**
  ```http
  GET /session/{session_id}
  Response: {"session_id": "<id>", "history": [{"role": "user", "content": "..."}, ...]}
  ```

- **Export Session as PDF**
  ```http
  GET /session/{session_id}/export
  Response: PDF file download
  ```

---

## Notes
- Ensure that **documents are fully processed** before calling `/ask`.
- API uses in-memory storage for sessions and documents; restart will clear data.
- Gemini API key is required and must be valid.
- The system currently supports simple keyword-based chunk retrieval.
- You can expand with a frontend in `frontend/` using **Streamlit** or **Gradio**.

---

## Submission Checklist
- [ ] `main.py` fully implemented and tested
- [ ] `docker-compose.yml` working
- [ ] `.env.example` exists
- [ ] README.md (this document)
- [ ] Optional: frontend service for UI

---

## References
- FastAPI Documentation: https://fastapi.tiangolo.com/
- Google Gemini API: https://developers.generativeai.google/
- PyPDF2: https://pypi.org/project/PyPDF2/
- python-docx: https://python-docx.readthedocs.io/
- FPDF2: https://pyfpdf.github.io/fpdf2/

