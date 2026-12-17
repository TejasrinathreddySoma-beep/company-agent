"""Create embeddings for document chunks and queries."""
from functools import lru_cache


@lru_cache(maxsize=1)
def get_embedder():
    from sentence_transformers import SentenceTransformer
    try:
        return SentenceTransformer("all-MiniLM-L6-v2", local_files_only=True)  # works offline
    except Exception:
        return SentenceTransformer("all-MiniLM-L6-v2")


def embed(texts: list[str]):
    return get_embedder().encode(texts, normalize_embeddings=True)
