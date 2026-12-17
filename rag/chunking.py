"""Split loaded documents into retrieval chunks."""


def chunk_text(text: str, size: int = 800, overlap: int = 150) -> list[str]:
    if size <= overlap:
        raise ValueError("size must be greater than overlap")
    return [text[i : i + size] for i in range(0, len(text), size - overlap) if text[i : i + size].strip()]
