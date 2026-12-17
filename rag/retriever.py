"""Index and retrieve HR/IT policy context."""
import hashlib
import re
from pathlib import Path
from .chunking import chunk_text
from .document_loader import load_documents, policy_files
from .embeddings import embed
from .vector_store import PolicyVectorStore

ROOT = Path(__file__).resolve().parent.parent

# The embedding model doesn't know office abbreviations, so spell them out before searching.
ABBREVIATIONS = {"wfh": "work from home", "pf": "provident fund", "mfa": "multi-factor authentication"}
_ABBREVIATION = re.compile(r"\b(" + "|".join(ABBREVIATIONS) + r")\b", re.IGNORECASE)


def expand_abbreviations(query: str) -> str:
    return _ABBREVIATION.sub(lambda m: ABBREVIATIONS[m[0].lower()], query)


class PolicyRetriever:
    def __init__(self, documents_dir: str | Path = ROOT / "documents",
                 index_dir: str | Path = ROOT / "data" / "policy_index"):
        self.documents_dir, self.store = Path(documents_dir), PolicyVectorStore(index_dir)

    def _fingerprint(self) -> str:
        h = hashlib.sha256()
        for path in policy_files(self.documents_dir):
            h.update(path.name.encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest())
        return h.hexdigest()

    def index_documents(self) -> int:
        chunks = []
        for document in load_documents(self.documents_dir):
            for text in chunk_text(document["text"]):
                chunks.append({**document, "text": text})
        marker = self.store.directory / "fingerprint"
        if not chunks:
            self.store.index, self.store.records = None, []
            marker.unlink(missing_ok=True)
            return 0
        # Embed the document and section names with the text, so headings help retrieval.
        vectors = embed([f"{Path(c['source']).stem.replace('_', ' ')}. {c['section']}. {c['text']}" for c in chunks])
        self.store.save(vectors, chunks)
        marker.write_text(self._fingerprint())
        return len(chunks)

    def ensure_index(self) -> None:
        """Build the index on first use, and rebuild it when the documents change."""
        marker = self.store.directory / "fingerprint"
        fresh = marker.exists() and marker.read_text() == self._fingerprint()
        if not fresh:
            self.index_documents()
        elif self.store.index is None:
            self.store.load()

    def retrieve(self, query: str, limit: int = 4) -> list[dict]:
        self.ensure_index()
        if self.store.index is None:
            return []
        return self.store.search(embed([expand_abbreviations(query)]), limit)
