from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

import chromadb
import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from openai import OpenAI
from pydantic import BaseModel

load_dotenv()

APP_DIR = Path(__file__).resolve().parent
DEFAULT_CHROMA_PATH = APP_DIR.parent.parent / "chroma_data"
CHROMA_PATH = os.getenv("CHROMA_PATH", str(DEFAULT_CHROMA_PATH))
COLLECTION_NAME = "opspilot_documents"

app = FastAPI(
    title="OpsPilot AI API",
    description="Business data profiling and document retrieval API.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_collection():
    """Create or retrieve the persistent ChromaDB collection."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="Set OPENAI_API_KEY to enable document ingestion and Q&A.",
        )
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    embedding_function = chromadb.utils.embedding_functions.OpenAIEmbeddingFunction(
        api_key=api_key,
        model_name="text-embedding-3-small",
    )
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_function,
        metadata={"hnsw:space": "cosine"},
    )


class AskRequest(BaseModel):
    question: str
    n_results: int = 4


class AskResponse(BaseModel):
    answer: str
    sources: list[str]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "opspilot-ai"}


@app.post("/analytics/csv")
async def analyze_csv(file: UploadFile = File(...)) -> dict[str, Any]:
    """Return a lightweight profile of an uploaded CSV file."""
    if not file.filename or Path(file.filename).suffix.lower() != ".csv":
        raise HTTPException(status_code=400, detail="Please upload a .csv file.")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    try:
        with tempfile.NamedTemporaryFile(suffix=".csv") as temp_file:
            temp_file.write(content)
            temp_file.flush()
            frame = pd.read_csv(temp_file.name)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read CSV: {exc}") from exc

    missing = frame.isna().sum().to_dict()
    numeric = frame.select_dtypes(include="number")
    numeric_summary = numeric.describe().replace({float("nan"): None}).to_dict()

    return {
        "filename": file.filename,
        "rows": int(frame.shape[0]),
        "columns_count": int(frame.shape[1]),
        "columns": [str(column) for column in frame.columns],
        "missing_values": {str(key): int(value) for key, value in missing.items()},
        "numeric_summary": numeric_summary,
        "preview": frame.head(10).where(pd.notna(frame.head(10)), None).to_dict(orient="records"),
    }


@app.post("/documents/ingest")
async def ingest_document(file: UploadFile = File(...)) -> dict[str, Any]:
    """Split a TXT/Markdown document into chunks and store them in ChromaDB."""
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".txt", ".md"}:
        raise HTTPException(status_code=400, detail="Upload a .txt or .md document.")

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="The document is empty.")

    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="Document must be UTF-8 encoded.") from exc

    chunks = [
        text[index : index + 900]
        for index in range(0, len(text), 750)
        if text[index : index + 900].strip()
    ]
    if not chunks:
        raise HTTPException(status_code=400, detail="No readable text found.")

    try:
        collection = get_collection()
        safe_name = Path(file.filename or "document").name
        ids = [f"{safe_name}-{i}" for i in range(len(chunks))]
        collection.upsert(
            ids=ids,
            documents=chunks,
            metadatas=[{"source": safe_name, "chunk": i} for i in range(len(chunks))],
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Indexing failed: {exc}") from exc

    return {"status": "indexed", "filename": file.filename, "chunks": len(chunks)}


@app.post("/documents/ask", response_model=AskResponse)
def ask_documents(request: AskRequest) -> AskResponse:
    """Retrieve relevant document chunks and answer using only that context."""
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        collection = get_collection()
        if collection.count() == 0:
            raise HTTPException(status_code=404, detail="No documents have been indexed yet.")

        results = collection.query(
            query_texts=[request.question],
            n_results=max(1, min(request.n_results, 8)),
            include=["documents", "metadatas"],
        )
        documents = (results.get("documents") or [[]])[0]
        metadatas = (results.get("metadatas") or [[]])[0]
        if not documents:
            raise HTTPException(status_code=404, detail="No relevant document chunks found.")

        context = "\n\n".join(documents)
        sources = sorted({str(item.get("source", "unknown")) for item in metadatas if item})
        client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
        completion = client.chat.completions.create(
            model=os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini"),
            temperature=0.2,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Answer the user's question using only the supplied context. "
                        "If the context does not contain the answer, say so clearly. "
                        "Do not invent facts."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Context:\n{context}\n\nQuestion: {request.question}",
                },
            ],
        )
        answer = completion.choices[0].message.content or "No answer was generated."
        return AskResponse(answer=answer, sources=sources)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Question answering failed: {exc}") from exc
