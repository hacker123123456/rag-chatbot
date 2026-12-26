"""
faiss_store.py
---------------
Manages the FAISS vector index: creating it, adding chunk embeddings,
running similarity search, and persisting everything to disk so the
index survives a server restart.

INDEX TYPE CHOICE (explain in your viva):
We use IndexFlatIP wrapped in IndexIDMap:
- "Flat" = exact (brute-force) search, not approximate. For a
  college-scale knowledge base (hundreds to a few thousand chunks),
  exact search is fast enough (milliseconds) and gives 100% correct
  Top-K results — no accuracy trade-off like approximate indexes
  (e.g. IVF, HNSW) would introduce. Those approximate indexes only
  become necessary at millions-of-vectors scale.
- "IP" = Inner Product. Since embedding_service.py L2-normalizes every
  vector, inner product between two vectors equals their cosine
  similarity (see the math note in embedding_service.py). So
  IndexFlatIP effectively performs cosine similarity search directly.
- "IndexIDMap" wraps the flat index so we can assign OUR OWN integer
  IDs to vectors (instead of FAISS's default sequential-from-0 IDs)
  and, critically, so we can REMOVE specific vectors by ID later
  (needed for DELETE /documents/{id} — plain IndexFlatIP doesn't
  support removal on its own).

WHERE THINGS ARE STORED ON DISK (data/vectorstore/):
- index.faiss    -> the actual FAISS index (vectors)
- metadata.json  -> maps each vector's integer ID to its chunk info
                     (document name, page, chunk_id, original text)
- config.json    -> records the embedding dimension and which
                     embedding model built this index, so we can
                     detect a mismatch if EMBEDDING_MODEL is changed
                     later without rebuilding the index
"""

import json
from functools import lru_cache
from pathlib import Path

import faiss
import numpy as np

from backend.config import settings


class FAISSStore:
    def __init__(self):
        self.dim: int | None = None
        self.index: faiss.IndexIDMap | None = None
        self.metadata: dict[str, dict] = {}   # str(id) -> {chunk_id, document, page, text}
        self.next_id: int = 0

        self.index_path = Path(settings.VECTORSTORE_DIR) / "index.faiss"
        self.metadata_path = Path(settings.VECTORSTORE_DIR) / "metadata.json"
        self.config_path = Path(settings.VECTORSTORE_DIR) / "config.json"

        self._load_if_exists()

    # ---------- persistence ----------

    def _load_if_exists(self):
        if self.index_path.exists() and self.metadata_path.exists() and self.config_path.exists():
            with open(self.config_path) as f:
                cfg = json.load(f)
            self.dim = cfg["dimension"]
            self.next_id = cfg["next_id"]
            self.index = faiss.read_index(str(self.index_path))
            with open(self.metadata_path) as f:
                self.metadata = json.load(f)
            print(f"Loaded existing FAISS index: {self.index.ntotal} vectors, dim={self.dim}")
        else:
            print("No existing FAISS index found — will create one on first ingest.")

    def _persist(self):
        Path(settings.VECTORSTORE_DIR).mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(self.index_path))
        with open(self.metadata_path, "w") as f:
            json.dump(self.metadata, f)
        with open(self.config_path, "w") as f:
            json.dump(
                {
                    "dimension": self.dim,
                    "next_id": self.next_id,
                    "embedding_model": settings.EMBEDDING_MODEL,
                },
                f,
            )

    def _init_index(self, dim: int):
        self.dim = dim
        base_index = faiss.IndexFlatIP(dim)
        self.index = faiss.IndexIDMap(base_index)

    # ---------- core operations ----------

    def add_chunks(self, chunks: list[dict], embeddings: np.ndarray) -> list[int]:
        """
        Add a batch of chunks + their embeddings to the index.

        Args:
            chunks: list of {"chunk_id", "document", "page", "text"}
            embeddings: numpy array, shape (len(chunks), dim), float32,
                        L2-normalized (as produced by embedding_service)

        Returns:
            List of FAISS integer IDs assigned to these chunks.
        """
        if len(chunks) != embeddings.shape[0]:
            raise ValueError(
                f"Mismatch: {len(chunks)} chunks but {embeddings.shape[0]} embeddings"
            )

        if self.index is None:
            self._init_index(embeddings.shape[1])
        elif embeddings.shape[1] != self.dim:
            raise ValueError(
                f"Embedding dimension mismatch: index expects {self.dim}, "
                f"got {embeddings.shape[1]}. Did EMBEDDING_MODEL change? "
                "You may need to delete data/vectorstore/ and re-ingest everything."
            )

        ids = np.arange(self.next_id, self.next_id + len(chunks)).astype("int64")
        self.index.add_with_ids(embeddings.astype("float32"), ids)

        for chunk_id_int, chunk in zip(ids, chunks):
            self.metadata[str(int(chunk_id_int))] = chunk

        self.next_id += len(chunks)
        self._persist()
        return ids.tolist()

    def search(self, query_embedding: np.ndarray, top_k: int) -> list[dict]:
        """
        Find the Top-K most similar chunks to a query embedding.

        Returns:
            List of chunk dicts (chunk_id, document, page, text) each
            with an added "score" field (cosine similarity, -1 to 1,
            higher = more similar), sorted highest score first.
            Returns [] if the index is empty.
        """
        if self.index is None or self.index.ntotal == 0:
            return []

        query_embedding = query_embedding.reshape(1, -1).astype("float32")
        k = min(top_k, self.index.ntotal)
        scores, ids = self.index.search(query_embedding, k)

        results = []
        for score, idx in zip(scores[0], ids[0]):
            if idx == -1:
                continue
            meta = self.metadata.get(str(int(idx)))
            if meta is None:
                continue
            results.append({**meta, "score": float(score)})
        return results

    def list_documents(self) -> list[dict]:
        """Return each unique document name currently indexed, with its chunk count."""
        counts: dict[str, int] = {}
        for meta in self.metadata.values():
            doc = meta["document"]
            counts[doc] = counts.get(doc, 0) + 1
        return [{"document": d, "chunk_count": c} for d, c in counts.items()]

    def remove_document(self, document_name: str) -> int:
        """
        Remove all chunks/vectors belonging to a document.
        Returns the number of chunks removed.
        """
        ids_to_remove = [
            int(k) for k, v in self.metadata.items() if v["document"] == document_name
        ]
        if not ids_to_remove:
            return 0

        self.index.remove_ids(np.array(ids_to_remove, dtype="int64"))
        for k in ids_to_remove:
            del self.metadata[str(k)]

        self._persist()
        return len(ids_to_remove)

    @property
    def total_vectors(self) -> int:
        return self.index.ntotal if self.index is not None else 0


@lru_cache(maxsize=1)
def get_faiss_store() -> FAISSStore:
    """Singleton accessor — the whole app shares one in-memory FAISSStore instance."""
    return FAISSStore()