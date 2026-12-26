"""
retriever.py
------------
Given a user query, retrieves the Top-K most relevant chunks from the
FAISS vector store and applies a similarity threshold check to decide
whether the retrieval is confident enough to build an answer from.

This implements the "Query Processing -> Query Embedding -> Vector DB
Search -> Retrieve Top-K -> Rank" portion of the RAG pipeline.
"""

from backend.config import settings
from backend.embeddings.embedding_service import get_embedding_service
from backend.vectorstore.faiss_store import get_faiss_store


def retrieve(query: str, top_k: int | None = None, similarity_threshold: float | None = None) -> dict:
    """
    Retrieve the Top-K most relevant chunks for a query.

    Args:
        query: user's natural language question
        top_k: how many chunks to retrieve (defaults to settings.TOP_K)
        similarity_threshold: minimum best-match score to be considered
                               "confident" (defaults to settings.SIMILARITY_THRESHOLD)

    Returns:
        {
            "query": "...",
            "results": [ {chunk_id, document, page, text, score}, ... ],  # ranked, highest score first
            "best_score": float or None,
            "is_confident": bool,
        }

    WHY THE THRESHOLD CHECK MATTERS (hallucination prevention):
    FAISS's search() always returns the Top-K closest vectors, even if
    none of them are actually relevant -- "closest available" is not
    the same as "relevant". If we always hand these chunks to the LLM
    regardless of how weak the match is, the LLM either answers from
    barely-related context (producing a subtly wrong answer) or falls
    back on its own un-grounded general knowledge -- exactly the failure
    mode this whole project is designed to prevent.

    So we compare the best (highest) score against SIMILARITY_THRESHOLD.
    If even the best match falls short, is_confident=False, and the RAG
    pipeline (next phase) uses this to say "I could not find this in
    the knowledge base" instead of guessing.
    """
    if not query or not query.strip():
        return {"query": query, "results": [], "best_score": None, "is_confident": False}

    k = top_k if top_k is not None else settings.TOP_K
    threshold = (
        similarity_threshold if similarity_threshold is not None else settings.SIMILARITY_THRESHOLD
    )

    # Embed the query with the SAME model used to embed the documents.
    # (This is essential -- comparing vectors from two different models
    # is mathematically meaningless, since they don't share a coordinate space.)
    embedding_service = get_embedding_service()
    query_embedding = embedding_service.embed_query(query)

    # Search FAISS for the Top-K most similar chunks
    store = get_faiss_store()
    results = store.search(query_embedding, top_k=k)

    best_score = results[0]["score"] if results else None
    is_confident = best_score is not None and best_score >= threshold

    return {
        "query": query,
        "results": results,
        "best_score": best_score,
        "is_confident": is_confident,
        "threshold_used": threshold,
    }