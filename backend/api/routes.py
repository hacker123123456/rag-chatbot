"""
routes.py
---------
All API endpoints live here.
Phase 1: /upload
Phase 2: /ingest (extract -> clean -> chunk)
Phase 4: /ingest extended (+ embed -> index), GET /documents, DELETE /documents/{filename}
Later:   /chat
"""

from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel
from pathlib import Path
import shutil

from backend.config import settings
from backend.ingestion.document_loader import load_document, SUPPORTED_EXTENSIONS
from backend.preprocessing.text_cleaner import clean_text
from backend.preprocessing.chunker import chunk_document
from backend.embeddings.embedding_service import get_embedding_service
from backend.vectorstore.faiss_store import get_faiss_store
from backend.retrieval.retriever import retrieve
from backend.rag.rag_pipeline import answer_query

router = APIRouter()


class IngestRequest(BaseModel):
    filename: str  # must already exist in data/documents/ (uploaded via /upload)


class SearchRequest(BaseModel):
    query: str
    top_k: int | None = None  # defaults to settings.TOP_K if not provided


class ChatRequest(BaseModel):
    query: str
    top_k: int | None = None
    conversation_id: str | None = None  # enables short-term memory when provided


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """
    Upload a document (.pdf, .txt, or .docx).

    Saves the raw file to disk under DOCUMENTS_DIR, then immediately
    runs it through the ingestion loader as a sanity check and returns
    a short preview of extracted text.

    NOTE: This does NOT chunk, embed, or index the document — that
    happens separately via /ingest, so you can inspect extraction
    before committing to the (slower) embedding step.
    """
    ext = Path(file.filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Supported: {sorted(SUPPORTED_EXTENSIONS)}",
        )

    dest_path = Path(settings.DOCUMENTS_DIR) / file.filename
    try:
        with open(dest_path, "wb") as out_file:
            shutil.copyfileobj(file.file, out_file)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")
    finally:
        file.file.close()

    try:
        extracted = load_document(str(dest_path))
    except (ValueError, FileNotFoundError) as e:
        dest_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        dest_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Unexpected extraction error: {e}")

    total_chars = sum(len(unit["text"]) for unit in extracted)
    preview = extracted[0]["text"][:300]

    return {
        "filename": file.filename,
        "saved_to": str(dest_path),
        "units_extracted": len(extracted),
        "total_characters": total_chars,
        "preview": preview,
    }


@router.post("/ingest")
async def ingest_document(request: IngestRequest):
    """
    Full ingestion pipeline for an already-uploaded document:
        extract -> clean -> chunk -> embed -> index into FAISS

    This is the endpoint that actually makes the document searchable.
    After this call succeeds, the document's chunks can be retrieved
    by /chat queries.
    """
    file_path = Path(settings.DOCUMENTS_DIR) / request.filename
    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"File '{request.filename}' not found in {settings.DOCUMENTS_DIR}. "
                   "Upload it first via /upload.",
        )

    # 1. Extract raw text (per-page for PDF, whole-doc for TXT/DOCX)
    try:
        extracted_units = load_document(str(file_path))
    except (ValueError, FileNotFoundError) as e:
        raise HTTPException(status_code=422, detail=str(e))

    # 2. Clean each unit's text
    cleaned_units = [
        {"text": clean_text(unit["text"]), "page": unit["page"]}
        for unit in extracted_units
    ]
    cleaned_units = [u for u in cleaned_units if u["text"]]

    if not cleaned_units:
        raise HTTPException(
            status_code=422,
            detail=f"No usable text remained in '{request.filename}' after cleaning.",
        )

    # 3. Chunk with configured size/overlap
    chunks = chunk_document(
        cleaned_units,
        filename=request.filename,
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
    )

    if not chunks:
        raise HTTPException(
            status_code=422,
            detail=f"Chunking produced 0 chunks for '{request.filename}'.",
        )

    # 4. Generate embeddings for every chunk's text
    #    (this is the step that loads/uses the sentence-transformers model)
    embedding_service = get_embedding_service()
    chunk_texts = [c["text"] for c in chunks]
    try:
        embeddings = embedding_service.embed_texts(chunk_texts)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Embedding generation failed: {e}")

    # 5. Add embeddings + chunk metadata into the FAISS index (persists to disk)
    store = get_faiss_store()
    try:
        assigned_ids = store.add_chunks(chunks, embeddings)
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "filename": request.filename,
        "chunk_size": settings.CHUNK_SIZE,
        "chunk_overlap": settings.CHUNK_OVERLAP,
        "chunks_created": len(chunks),
        "chunks_indexed": len(assigned_ids),
        "embedding_dimension": embedding_service.dimension,
        "total_vectors_in_index": store.total_vectors,
    }


@router.get("/documents")
async def list_documents():
    """
    List every document currently indexed in the vector store, with
    how many chunks each one contributed.
    """
    store = get_faiss_store()
    documents = store.list_documents()
    return {
        "documents": documents,
        "total_documents": len(documents),
        "total_vectors_in_index": store.total_vectors,
    }


@router.delete("/documents/{filename}")
async def delete_document(filename: str):
    """
    Remove a document: deletes its vectors + metadata from the FAISS
    index AND deletes the raw file from data/documents/.
    """
    store = get_faiss_store()
    removed_count = store.remove_document(filename)

    if removed_count == 0:
        raise HTTPException(
            status_code=404,
            detail=f"No indexed chunks found for document '{filename}'.",
        )

    # Also remove the raw uploaded file, if it still exists
    file_path = Path(settings.DOCUMENTS_DIR) / filename
    file_path.unlink(missing_ok=True)

    return {
        "filename": filename,
        "chunks_removed": removed_count,
        "total_vectors_in_index": store.total_vectors,
    }


@router.post("/search")
async def search_chunks(request: SearchRequest):
    """
    DEBUG / TESTING ENDPOINT — not part of the final chat flow.

    Runs just the retrieval step (query embedding -> FAISS search ->
    threshold check) WITHOUT calling the LLM. Lets you verify that
    retrieval is working correctly and inspect real similarity scores
    before wiring up the full /chat pipeline in the next phase.
    """
    if not request.query or not request.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty.")

    result = retrieve(request.query, top_k=request.top_k)
    return result


@router.post("/chat")
async def chat(request: ChatRequest):
    """
    Main RAG chat endpoint. Runs the full pipeline:
        retrieve -> confidence gate -> build context -> build prompt ->
        call LLM -> return answer + sources

    Response format:
        {
            "answer": "...",
            "sources": [
                {"document": "...", "page": 1, "chunk": "...", "score": 0.82},
                ...
            ]
        }
    """
    if not request.query or not request.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty.")

    result = answer_query(request.query, top_k=request.top_k, conversation_id=request.conversation_id)
    return result
