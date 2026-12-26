"""
main.py
-------
FastAPI application entrypoint.

Run with:
    uvicorn backend.main:app --reload --port 8000

Then visit http://localhost:8000/docs for interactive Swagger UI
(auto-generated API docs — very useful for demoing every endpoint
in your viva without needing Postman).
"""

# IMPORTANT: this block must run before faiss or torch/sentence-transformers
# are imported anywhere in the app.
#
# On macOS (especially Apple Silicon), faiss and torch each bundle their
# own copy of the OpenMP threading runtime. Just importing both together
# can crash Python outright ("Python quit unexpectedly" / segmentation
# fault) -- not a Python exception, a hard process crash that can't be
# caught with try/except. Worse, even if imports succeed, actually USING
# both libraries in the same request (embedding a query with torch, then
# searching with faiss) can still crash because their thread pools
# collide at runtime.
#
# Fix: tolerate the duplicate OpenMP runtime, AND force both libraries
# to use a single thread each so their thread pools never fight over
# CPU cores. For a college-project-scale knowledge base (hundreds to a
# few thousand chunks), single-threaded FAISS/embedding is still fast
# (well under a second per query) so there's no real performance cost.
import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["OMP_NUM_THREADS"] = "1"

import faiss
faiss.omp_set_num_threads(1)

import torch
torch.set_num_threads(1)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import requests

from backend.config import settings

app = FastAPI(
    title="RAG-Based Intelligent Information Retrieval Chatbot",
    description="ISR PBL Project — Retrieval-Augmented Generation over a custom knowledge base",
    version="0.1.0",
)

# Allow the React frontend (running on a different port) to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # for a college project, open CORS is fine
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    """
    Basic health check.
    Also pings Ollama so you can immediately see, at a glance,
    whether the local LLM server is reachable — this saves a lot of
    confused debugging later ("why isn't /chat working?").
    """
    ollama_status = "unreachable"
    try:
        resp = requests.get(f"{settings.OLLAMA_URL}/api/tags", timeout=2)
        if resp.status_code == 200:
            ollama_status = "running"
    except requests.exceptions.RequestException:
        pass

    return {
        "status": "ok",
        "service": "rag-chatbot-backend",
        "ollama": ollama_status,
        "config": {
            "llm_model": settings.LLM_MODEL,
            "embedding_model": settings.EMBEDDING_MODEL,
            "top_k": settings.TOP_K,
            "similarity_threshold": settings.SIMILARITY_THRESHOLD,
            "chunk_size": settings.CHUNK_SIZE,
            "chunk_overlap": settings.CHUNK_OVERLAP,
        },
    }


# Routers from other phases will be attached here, e.g.:
from backend.api.routes import router
app.include_router(router)