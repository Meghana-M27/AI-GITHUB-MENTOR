"""
Embedding pipeline for the RAG chat feature.

- Walks source files in the cloned repo
- Chunks them (simple fixed-size character chunking with overlap - fast and reliable)
- Embeds chunks with a local Sentence-Transformers model (no external API cost)
- Persists vectors in a per-repository ChromaDB collection on local disk
- Provides similarity search for the AI service to build RAG context
"""
import os
import threading

import chromadb
from sentence_transformers import SentenceTransformer

from app.core.config import settings
from app.services.analyzer_service import IGNORE_DIRS

# Text-ish extensions worth embedding for code understanding
INDEXABLE_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rb", ".php", ".c", ".cpp",
    ".h", ".cs", ".rs", ".kt", ".swift", ".sql", ".html", ".css", ".scss", ".vue",
    ".md", ".yml", ".yaml", ".json", ".toml", ".txt", ".dockerfile",
}

_model_lock = threading.Lock()
_model: SentenceTransformer | None = None


def get_embedding_model() -> SentenceTransformer:
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                _model = SentenceTransformer(settings.EMBEDDING_MODEL)
    return _model


def get_chroma_client() -> chromadb.ClientAPI:
    os.makedirs(settings.CHROMA_PERSIST_PATH, exist_ok=True)
    return chromadb.PersistentClient(path=settings.CHROMA_PERSIST_PATH)


def _collection_name(repo_id: str) -> str:
    return f"repo_{repo_id.replace('-', '')}"


def _chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    if len(text) <= chunk_size:
        return [text] if text.strip() else []
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap
        if start < 0 or end >= len(text):
            break
    return [c for c in chunks if c.strip()]


def _collect_indexable_files(root: str, max_files: int) -> list[str]:
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS and not d.startswith(".")]
        for fname in filenames:
            ext = os.path.splitext(fname)[1].lower()
            if ext in INDEXABLE_EXTENSIONS:
                files.append(os.path.join(dirpath, fname))
            if len(files) >= max_files:
                return files
    return files


def embed_repository(repo_id: str, root: str) -> int:
    """
    Chunks + embeds all indexable files in the repo and stores them in a
    dedicated Chroma collection. Returns total chunk count.
    """
    client = get_chroma_client()
    collection_name = _collection_name(repo_id)

    try:
        client.delete_collection(collection_name)
    except Exception:
        pass
    collection = client.create_collection(name=collection_name)

    model = get_embedding_model()
    files = _collect_indexable_files(root, settings.MAX_FILES_TO_INDEX)

    documents, metadatas, ids = [], [], []
    chunk_counter = 0

    for fpath in files:
        try:
            with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read(50_000)
        except (IOError, OSError):
            continue
        if not content.strip():
            continue

        rel_path = os.path.relpath(fpath, root)
        chunks = _chunk_text(content, settings.CHUNK_SIZE, settings.CHUNK_OVERLAP)
        for idx, chunk in enumerate(chunks):
            documents.append(chunk)
            metadatas.append({"file_path": rel_path, "chunk_index": idx})
            ids.append(f"{rel_path}::{idx}::{chunk_counter}")
            chunk_counter += 1

    if not documents:
        return 0

    batch_size = 128
    for i in range(0, len(documents), batch_size):
        batch_docs = documents[i:i + batch_size]
        batch_meta = metadatas[i:i + batch_size]
        batch_ids = ids[i:i + batch_size]
        embeddings = model.encode(batch_docs, show_progress_bar=False).tolist()
        collection.add(
            documents=batch_docs,
            metadatas=batch_meta,
            ids=batch_ids,
            embeddings=embeddings,
        )

    return chunk_counter


def query_repository(repo_id: str, question: str, top_k: int = 6) -> list[dict]:
    """Returns top-k most relevant chunks with their source file paths."""
    client = get_chroma_client()
    collection_name = _collection_name(repo_id)
    try:
        collection = client.get_collection(collection_name)
    except Exception:
        return []

    model = get_embedding_model()
    query_embedding = model.encode([question]).tolist()

    results = collection.query(query_embeddings=query_embedding, n_results=top_k)
    output = []
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    for doc, meta in zip(docs, metas):
        output.append({"content": doc, "file_path": meta.get("file_path"), "chunk_index": meta.get("chunk_index")})
    return output


def delete_repository_embeddings(repo_id: str) -> None:
    client = get_chroma_client()
    try:
        client.delete_collection(_collection_name(repo_id))
    except Exception:
        pass
