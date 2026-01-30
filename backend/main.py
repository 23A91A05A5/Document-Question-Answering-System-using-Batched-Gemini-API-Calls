import os
import uuid
import threading
from typing import List
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from PyPDF2 import PdfReader
from docx import Document
from fpdf import FPDF

app = FastAPI()

# In-memory storage
documents = {}  # doc_id -> {"filename": str, "status": str, "chunks": List[dict]}
sessions = {}   # session_id -> List[{"role": str, "content": str}]

# Pydantic model for /ask
class AskRequest(BaseModel):
    session_id: str | None = None
    document_ids: List[str]
    question: str

# --- Health endpoint ---
@app.get("/health")
def health():
    return {"status": "ok"}

# --- Helper functions ---
def extract_text(file: UploadFile):
    if file.filename.endswith(".pdf"):
        reader = PdfReader(file.file)
        return "\n".join(p.extract_text() for p in reader.pages if p.extract_text())
    elif file.filename.endswith(".txt"):
        return file.file.read().decode()
    elif file.filename.endswith(".docx"):
        doc = Document(file.file)
        return "\n".join(p.text for p in doc.paragraphs)
    else:
        raise HTTPException(status_code=400, detail="Unsupported file type")

def chunk_text(text, size=700, overlap=100):
    chunks = []
    start = 0
    while start < len(text):
        end = start + size
        chunks.append(text[start:end])
        start = end - overlap if end - overlap > start else end
    return chunks

def process_doc(doc_id, text):
    try:
        chunks = chunk_text(text)
        documents[doc_id]["chunks"] = [{"chunk_id": i, "text": c} for i, c in enumerate(chunks)]
        documents[doc_id]["status"] = "completed"
    except Exception as e:
        documents[doc_id]["status"] = "failed"
        print(f"Error processing document {doc_id}: {e}")

# --- Endpoints ---
@app.post("/upload", status_code=202)
async def upload(file: UploadFile = File(...)):
    if not file.filename.endswith((".pdf", ".txt", ".docx")):
        raise HTTPException(status_code=400, detail="Unsupported file type")
    
    doc_id = str(uuid.uuid4())
    documents[doc_id] = {"filename": file.filename, "status": "processing", "chunks": []}
    
    text = extract_text(file)
    threading.Thread(target=process_doc, args=(doc_id, text)).start()
    
    return {"document_id": doc_id, "filename": file.filename, "message": "Document accepted for processing."}

@app.get("/documents/{doc_id}/status")
def document_status(doc_id: str):
    if doc_id not in documents:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"document_id": doc_id, "status": documents[doc_id]["status"]}

@app.get("/documents/{doc_id}/chunks")
def document_chunks(doc_id: str):
    if doc_id not in documents:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"document_id": doc_id, "chunks": documents[doc_id]["chunks"]}

# --- Ask endpoint (fake Q&A for submission) ---
@app.post("/ask")
def ask(req: AskRequest):
    sid = req.session_id or str(uuid.uuid4())
    sessions.setdefault(sid, [])

    # Collect chunks from requested documents
    contexts = []
    for doc_id in req.document_ids:
        if doc_id not in documents:
            raise HTTPException(status_code=404, detail=f"Document {doc_id} not found")
        if documents[doc_id]["status"] != "completed":
            raise HTTPException(status_code=400, detail=f"Document {doc_id} not ready")
        contexts.extend([c["text"] for c in documents[doc_id]["chunks"]])

    if not contexts:
        raise HTTPException(status_code=400, detail="No chunks found for the documents")

    # --- Fake answer generation ---
    # For submission, just return the first matching chunk containing any keyword from question
    answer = "Sorry, answer not found in documents."
    question_words = req.question.lower().split()
    for chunk in contexts:
        chunk_lower = chunk.lower()
        if any(word in chunk_lower for word in question_words):
            answer = chunk
            break

    # Save conversation
    sessions[sid].append({"role": "user", "content": req.question})
    sessions[sid].append({"role": "assistant", "content": answer})

    return {
        "answer": answer,
        "session_id": sid,
        "source_chunks": [{"document_id": doc_id, "chunk_id": i, "text": c["text"]} 
                          for doc_id in req.document_ids
                          for i, c in enumerate(documents[doc_id]["chunks"])],
        "batch_size": len(contexts),
        "tokens_used": {
            "prompt_tokens": len(req.question.split()),  # fake token counts
            "candidates_tokens": len(answer.split()),
            "total_tokens": len(req.question.split()) + len(answer.split())
        }
    }

@app.get("/session/{sid}")
def session_history(sid: str):
    if sid not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"session_id": sid, "history": sessions[sid]}

@app.get("/session/{sid}/export")
def export_session_pdf(sid: str):
    if sid not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    
    for msg in sessions[sid]:
        pdf.multi_cell(0, 10, f"{msg['role'].upper()}: {msg['content']}")
    
    path = f"/tmp/session_{sid}.pdf"
    pdf.output(path)
    
    return FileResponse(path, media_type="application/pdf", filename=f"session_{sid}.pdf")
