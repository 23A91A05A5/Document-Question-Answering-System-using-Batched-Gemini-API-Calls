import streamlit as st
import requests
import os

API_URL = f"http://api:{os.getenv('API_PORT')}"

st.title("📄 Gemini Document Question Answering")

uploaded = st.file_uploader("Upload document", type=["pdf","txt","docx"])

if uploaded:
    r = requests.post(f"{API_URL}/upload", files={"file": uploaded})
    st.session_state["doc_id"] = r.json()["document_id"]
    st.success("Document uploaded & processing")

question = st.text_input("Ask question")

if st.button("Ask"):
    payload = {
        "session_id": st.session_state.get("session_id"),
        "document_ids": [st.session_state["doc_id"]],
        "question": question
    }

    r = requests.post(f"{API_URL}/ask", json=payload)
    data = r.json()
    st.session_state["session_id"] = data["session_id"]

    st.markdown("### Answer")
    st.write(data["answer"])

    st.markdown("### Source Chunks")
    for c in data["source_chunks"]:
        st.code(c["text"])

    st.markdown("### Token Usage")
    st.json(data["tokens_used"])
