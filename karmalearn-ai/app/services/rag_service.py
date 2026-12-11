"""RAG service managing embeddings, FAISS vector indexing, disk persistence, and grounded context retrieval."""

import json
import math
import os
import re
from pathlib import Path
from typing import Any, Optional
import numpy as np

from app.core.config import settings
from app.core.logging import logger, log_stage
from app.models.document import DocumentChunk

try:
    import faiss  # type: ignore[import-untyped]
    _FAISS_AVAILABLE = True
    _FAISS_IMPORT_ERROR: Optional[str] = None
except (ImportError, OSError) as exc:
    faiss = None  # type: ignore[assignment]
    _FAISS_AVAILABLE = False
    _FAISS_IMPORT_ERROR = str(exc)


class _NumpyIndexFlatIP:
    """Exact inner-product index fallback when native FAISS library cannot load."""

    def __init__(self, dimension: int):
        self.d = dimension
        self._vectors = np.empty((0, dimension), dtype=np.float32)

    @property
    def ntotal(self) -> int:
        return int(self._vectors.shape[0])

    def add(self, vectors: np.ndarray) -> None:
        arr = np.asarray(vectors, dtype=np.float32)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        if self._vectors.shape[0] == 0:
            self._vectors = arr.copy()
        else:
            self._vectors = np.vstack([self._vectors, arr])

    def search(self, query_vec: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
        if self.ntotal == 0 or k <= 0:
            return np.empty((1, 0), dtype=np.float32), np.empty((1, 0), dtype=np.int64)
        q = np.asarray(query_vec, dtype=np.float32)
        if q.ndim == 1:
            q = q.reshape(1, -1)
        scores = np.dot(q, self._vectors.T)
        top_k = min(k, self.ntotal)
        distances_rows = []
        indices_rows = []
        for row in scores:
            order = np.argsort(-row)[:top_k]
            distances_rows.append(row[order].astype(np.float32))
            indices_rows.append(order.astype(np.int64))
        return np.vstack(distances_rows), np.vstack(indices_rows)


class EmbeddingProvider:
    """Configurable embedding provider supporting deterministic local and API-based vectors."""

    def __init__(self, provider_type: Optional[str] = None):
        self.provider_type = (provider_type or settings.EMBEDDING_PROVIDER).lower().strip()
        if self.provider_type == "openai" and settings.OPENAI_API_KEY:
            self.dimension = 1536
        elif self.provider_type == "gemini" and settings.GEMINI_API_KEY:
            self.dimension = 768
        else:
            self.dimension = 128
            if self.provider_type not in ("local", "mock"):
                logger.info(f"API key missing for embedding provider '{self.provider_type}'. Using local deterministic embedder.")
                self.provider_type = "local"

    def embed_texts(self, texts: list[str]) -> np.ndarray:
        """Embeds a list of texts into L2-normalized float32 numpy arrays."""
        if not texts:
            return np.empty((0, self.dimension), dtype=np.float32)

        # Real OpenAI Embeddings
        if self.provider_type == "openai" and settings.OPENAI_API_KEY:
            try:
                import urllib.request
                url = f"{settings.OPENAI_BASE_URL.rstrip('/')}/embeddings"
                payload = json.dumps({"model": "text-embedding-3-small", "input": texts}).encode("utf-8")
                req = urllib.request.Request(
                    url,
                    data=payload,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {settings.OPENAI_API_KEY}"
                    }
                )
                with urllib.request.urlopen(req, timeout=settings.LLM_TIMEOUT_SECONDS) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    vectors = np.array([item["embedding"] for item in data["data"]], dtype=np.float32)
                    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
                    norms[norms == 0] = 1.0
                    return vectors / norms
            except Exception as e:
                logger.warning(f"OpenAI embedding call failed: {e}. Falling back to local embedder.")

        # Real Gemini Embeddings
        elif self.provider_type == "gemini" and settings.GEMINI_API_KEY:
            try:
                import urllib.request
                url = f"https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:batchEmbedContents?key={settings.GEMINI_API_KEY}"
                requests_payload = [
                    {"model": "models/text-embedding-004", "content": {"parts": [{"text": t}]}}
                    for t in texts
                ]
                payload = json.dumps({"requests": requests_payload}).encode("utf-8")
                req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=settings.LLM_TIMEOUT_SECONDS) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    vectors = np.array([item["values"] for item in data["embeddings"]], dtype=np.float32)
                    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
                    norms[norms == 0] = 1.0
                    return vectors / norms
            except Exception as e:
                logger.warning(f"Gemini embedding call failed: {e}. Falling back to local embedder.")

        # High-performance, deterministic n-gram TF hashing embedding (offline mode)
        embeddings = np.zeros((len(texts), self.dimension), dtype=np.float32)
        for i, text in enumerate(texts):
            words = re.findall(r"\b\w{3,}\b", text.lower())
            if not words:
                embeddings[i, 0] = 1.0
                continue
            for w in words:
                bucket = abs(hash(w)) % self.dimension
                embeddings[i, bucket] += 1.0

            norm = np.linalg.norm(embeddings[i])
            if norm > 0:
                embeddings[i] /= norm

        return embeddings

    def embed_query(self, query: str) -> np.ndarray:
        """Embeds a single query string into a 1xD normalized vector."""
        return self.embed_texts([query])


class RAGService:
    """Manages document vector storage using FAISS, disk persistence, and provides grounded chunk retrieval."""

    def __init__(self, embedding_provider: Optional[EmbeddingProvider] = None):
        self.embedder = embedding_provider or EmbeddingProvider()
        # In-memory document storage: doc_id -> (faiss_or_numpy_index, list[DocumentChunk])
        self.document_stores: dict[str, tuple[Any, list[DocumentChunk]]] = {}
        self.document_metadata: dict[str, dict[str, Any]] = {}
        # Ensure vector store directory exists
        settings.VECTOR_STORE_DIR.mkdir(parents=True, exist_ok=True)
        if not _FAISS_AVAILABLE:
            logger.warning(
                f"Native FAISS could not load ({_FAISS_IMPORT_ERROR}); "
                "using deterministic NumPy IndexFlatIP fallback."
            )

    def _get_paths(self, document_id: str) -> tuple[Path, Path]:
        """Returns disk paths for index and metadata files."""
        safe_id = re.sub(r"[^a-zA-Z0-9_-]", "_", document_id)
        index_path = settings.VECTOR_STORE_DIR / f"{safe_id}.faiss"
        meta_path = settings.VECTOR_STORE_DIR / f"{safe_id}_meta.json"
        return index_path, meta_path

    def _get_docinfo_path(self, document_id: str) -> Path:
        """Returns disk path for analyzed document metadata (topics, competencies)."""
        safe_id = re.sub(r"[^a-zA-Z0-9_-]", "_", document_id)
        return settings.VECTOR_STORE_DIR / f"{safe_id}_docinfo.json"

    def store_document_metadata(self, document_id: str, metadata: dict[str, Any]) -> None:
        """Stores analyzed document topics and competency mappings in memory and on disk."""
        self.document_metadata[document_id] = dict(metadata)
        try:
            info_path = self._get_docinfo_path(document_id)
            with open(info_path, "w", encoding="utf-8") as f:
                json.dump(metadata, f, indent=2)
        except Exception as e:
            logger.warning(f"Failed to persist docinfo for {document_id}: {e}")

    def get_document_metadata(self, document_id: str) -> Optional[dict[str, Any]]:
        """Retrieves analyzed document metadata if available."""
        if document_id in self.document_metadata:
            return self.document_metadata[document_id]
        info_path = self._get_docinfo_path(document_id)
        if info_path.exists():
            try:
                with open(info_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.document_metadata[document_id] = data
                return data
            except Exception as e:
                logger.warning(f"Failed to read docinfo for {document_id}: {e}")
        return None

    def _create_index(self, vectors: np.ndarray) -> Any:
        if _FAISS_AVAILABLE and faiss is not None:
            index = faiss.IndexFlatIP(self.embedder.dimension)
        else:
            index = _NumpyIndexFlatIP(self.embedder.dimension)
        index.add(vectors)
        return index

    def index_chunks(self, document_id: str, chunks: list[DocumentChunk]) -> int:
        """Indexes document chunks into a dedicated FAISS/NumPy vector index and persists to disk."""
        if not chunks:
            return 0

        texts = [f"{c.text} {' '.join(c.topics)}" for c in chunks]
        vectors = self.embedder.embed_texts(texts)

        # Create cosine similarity index (IndexFlatIP on normalized vectors)
        index = self._create_index(vectors)

        # In-memory storage
        self.document_stores[document_id] = (index, chunks)

        # Disk persistence
        try:
            index_path, meta_path = self._get_paths(document_id)
            if _FAISS_AVAILABLE and faiss is not None:
                faiss.write_index(index, str(index_path))
            else:
                with open(index_path, "wb") as f:
                    np.save(f, index._vectors, allow_pickle=False)
            with open(meta_path, "w", encoding="utf-8") as f:
                json.dump([c.model_dump() for c in chunks], f, indent=2)
            log_stage("RAG_PERSISTENCE", "persisted", {"document_id": document_id, "path": str(index_path)})
        except Exception as e:
            logger.error(f"Failed to persist FAISS index for {document_id}: {e}")

        log_stage("RAG_INDEXING", "completed", {"document_id": document_id, "chunk_count": len(chunks)})
        return len(chunks)

    def index_documents(self, document_id: str, chunks: list[DocumentChunk]) -> int:
        """Alias for index_chunks."""
        return self.index_chunks(document_id, chunks)

    def _ensure_loaded(self, document_id: str) -> bool:
        """Loads index and metadata from disk if not already in memory."""
        if document_id in self.document_stores:
            return True

        index_path, meta_path = self._get_paths(document_id)
        if index_path.exists() and meta_path.exists():
            try:
                with open(meta_path, "r", encoding="utf-8") as f:
                    meta_raw = json.load(f)
                chunks = [DocumentChunk(**item) for item in meta_raw]

                index = None
                if _FAISS_AVAILABLE and faiss is not None:
                    try:
                        index = faiss.read_index(str(index_path))
                    except Exception:
                        index = None
                else:
                    try:
                        with open(index_path, "rb") as vf:
                            magic = vf.read(6)
                            vf.seek(0)
                            if magic == b"\x93NUMPY":
                                vecs = np.load(vf, allow_pickle=False)
                                np_idx = _NumpyIndexFlatIP(self.embedder.dimension)
                                np_idx.add(vecs)
                                index = np_idx
                    except Exception:
                        index = None

                if index is None and chunks:
                    texts = [f"{c.text} {' '.join(c.topics)}" for c in chunks]
                    vectors = self.embedder.embed_texts(texts)
                    index = self._create_index(vectors)

                if index is not None:
                    self.document_stores[document_id] = (index, chunks)
                    log_stage("RAG_PERSISTENCE", "loaded_from_disk", {"document_id": document_id})
                    return True
            except Exception as e:
                logger.error(f"Error loading persisted FAISS index for {document_id}: {e}")
        return False

    def retrieve_chunks_with_scores(
        self,
        document_id: str,
        query: str,
        top_k: int = 4
    ) -> list[tuple[DocumentChunk, float]]:
        """Retrieves top-K most relevant chunks along with cosine similarity scores."""
        if not self._ensure_loaded(document_id):
            logger.warning(f"Document ID '{document_id}' not found in memory or disk vector store.")
            return []

        index, chunks = self.document_stores[document_id]
        if index.ntotal == 0:
            return []

        k = min(top_k, index.ntotal)
        query_vec = self.embedder.embed_query(query)
        # Inner product on normalized vectors equals cosine similarity
        distances, indices = index.search(query_vec, k)

        retrieved: list[tuple[DocumentChunk, float]] = []
        for dist, idx in zip(distances[0], indices[0]):
            if 0 <= idx < len(chunks):
                retrieved.append((chunks[idx], float(dist)))

        return retrieved

    def retrieve_relevant_chunks(
        self,
        document_id: str,
        query: str,
        top_k: int = 4
    ) -> list[DocumentChunk]:
        """Retrieves top-K most relevant chunks from the specified document."""
        scored = self.retrieve_chunks_with_scores(document_id, query, top_k=top_k)
        return [chunk for chunk, _ in scored]

    def search(self, document_id: str, query: str, top_k: int = 4) -> list[tuple[DocumentChunk, float]]:
        """Searches document vector store and returns chunks with similarity scores."""
        return self.retrieve_chunks_with_scores(document_id, query, top_k=top_k)

    def get_all_chunks(self, document_id: str) -> list[DocumentChunk]:
        """Returns all chunks stored for a document."""
        if self._ensure_loaded(document_id):
            return self.document_stores[document_id][1]
        return []

    def get_chunk_text_map(self, document_id: str) -> dict[str, str]:
        """Returns mapping of chunk_id -> chunk text for groundedness validation."""
        chunks = self.get_all_chunks(document_id)
        return {c.chunk_id: c.text for c in chunks}


# Global singleton instance for application lifespan
rag_service = RAGService()

