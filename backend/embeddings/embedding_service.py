"""
embedding_service.py
---------------------
Generates vector embeddings for text using a local sentence-transformers
model. This is where the RAG pipeline's dense vector representations
are created.

WHERE EMBEDDINGS ARE GENERATED AND STORED (important for your viva):
- GENERATED: here, in this file, using a local sentence-transformers
  model running entirely on your own CPU. No API call, no internet
  needed after the model weights are downloaded once.
- STORED: NOT here. This file only produces embeddings in memory as
  numpy arrays. They get written to disk by vectorstore/faiss_store.py
  (next phase) as a FAISS index file, alongside a metadata.json that
  maps each vector back to its original chunk text and source.

WHY sentence-transformers (all-MiniLM-L6-v2) by default:
- Runs entirely locally on CPU — no GPU, no API key, no cost
- Small (~80MB), fast to load and fast to embed with
- 384-dimensional output — a good quality/speed balance for a
  college-scale knowledge base (hundreds to low-thousands of chunks)
- Specifically trained with a contrastive (similarity) objective,
  which is exactly the property retrieval depends on: semantically
  similar sentences should end up with high cosine similarity.

The model is configurable via EMBEDDING_MODEL in .env — you could
swap in a larger model (e.g. all-mpnet-base-v2) or an Ollama embedding
model later without touching any other part of the pipeline.
"""

from functools import lru_cache
import numpy as np
from sentence_transformers import SentenceTransformer

from backend.config import settings


class EmbeddingService:
    """
    Thin wrapper around a SentenceTransformer model.

    Loaded ONCE (singleton, via get_embedding_service() below) because
    loading the model from disk takes a second or two — you don't want
    to reload it on every single request.
    """

    def __init__(self, model_name: str):
        print(f"Loading embedding model '{model_name}' ... (first run downloads it, ~80MB)")
        self.model = SentenceTransformer(model_name)
        self.model_name = model_name
        self.dimension = self.model.get_sentence_embedding_dimension()
        print(f"Embedding model loaded. Output dimension: {self.dimension}")

    def embed_texts(self, texts: list[str]) -> np.ndarray:
        """
        Embed a list of texts into vectors.

        Returns:
            numpy array of shape (len(texts), dimension), dtype float32,
            L2-NORMALIZED (unit length).

            We normalize here so that a plain dot product between two
            embeddings equals their cosine similarity:
                cosine_similarity(A, B) = (A . B) / (||A|| ||B||)
            If ||A|| = ||B|| = 1 (normalized), this simplifies to just A . B.
            This lets FAISS's IndexFlatIP (inner product index, Phase 4)
            compute cosine similarity directly and efficiently, without
            a separate normalization step at search time.
        """
        if not texts:
            return np.zeros((0, self.dimension), dtype="float32")

        embeddings = self.model.encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return embeddings.astype("float32")

    def embed_query(self, query: str) -> np.ndarray:
        """Embed a single query string. Returns shape (dimension,)."""
        return self.embed_texts([query])[0]


@lru_cache(maxsize=1)
def get_embedding_service() -> EmbeddingService:
    """
    Returns the single shared EmbeddingService instance, creating it
    (and loading the model into memory) on first call.
    @lru_cache(maxsize=1) makes this a simple singleton without needing
    a manual global variable — every subsequent call returns the same
    already-loaded instance instantly.
    """
    return EmbeddingService(settings.EMBEDDING_MODEL)


def cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    """
    Standard cosine similarity: (A . B) / (||A|| ||B||)

    If vec_a and vec_b are already L2-normalized (as embed_texts()
    produces), this is equivalent to a plain dot product — but we
    compute it the general way here so this function is correct even
    for non-normalized vectors.
    """
    dot = float(np.dot(vec_a, vec_b))
    norm_a = float(np.linalg.norm(vec_a))
    norm_b = float(np.linalg.norm(vec_b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


if __name__ == "__main__":
    # Self-test: run with `python -m backend.embeddings.embedding_service`
    # Demonstrates the core IR concept this whole phase is about:
    # semantically similar sentences get HIGH cosine similarity,
    # unrelated sentences get LOW cosine similarity.
    service = get_embedding_service()

    sentences = [
        "Information retrieval finds relevant documents from a large collection.",   # 0
        "IR systems search through large sets of documents to find relevant ones.",  # 1 (similar to 0)
        "Cricket is a popular sport played with a bat and ball.",                    # 2 (unrelated)
    ]

    embeddings = service.embed_texts(sentences)
    print(f"\nEmbeddings shape: {embeddings.shape}  (should be [3, {service.dimension}])")

    sim_similar = cosine_similarity(embeddings[0], embeddings[1])
    sim_different = cosine_similarity(embeddings[0], embeddings[2])

    print("\nPairwise cosine similarities:")
    print(f"  Sentence 0 vs 1 (both about IR):      {sim_similar:.4f}")
    print(f"  Sentence 0 vs 2 (IR vs cricket):       {sim_different:.4f}")
    print(f"\nExpected: the IR-vs-IR pair should score noticeably higher")
    print(f"than the IR-vs-cricket pair. Got: {sim_similar:.4f} > {sim_different:.4f} -> "
          f"{'PASS' if sim_similar > sim_different else 'FAIL'}")