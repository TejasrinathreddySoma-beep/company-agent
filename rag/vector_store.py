"""Small persistent FAISS vector store for policy chunks."""
from pathlib import Path
import pickle


class PolicyVectorStore:
    def __init__(self, directory: str | Path = "data/policy_index"):
        self.directory = Path(directory)
        self.index = None
        self.records: list[dict] = []

    def save(self, vectors, records: list[dict]) -> None:
        import faiss
        self.directory.mkdir(parents=True, exist_ok=True)
        self.index = faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors.astype("float32"))
        self.records = records
        faiss.write_index(self.index, str(self.directory / "index.faiss"))
        (self.directory / "records.pkl").write_bytes(pickle.dumps(records))

    def load(self) -> bool:
        import faiss
        index_path = self.directory / "index.faiss"
        records_path = self.directory / "records.pkl"
        if not index_path.exists() or not records_path.exists():
            return False
        self.index = faiss.read_index(str(index_path))
        self.records = pickle.loads(records_path.read_bytes())
        return True

    def search(self, vector, limit: int = 4) -> list[dict]:
        if self.index is None:
            return []
        scores, ids = self.index.search(vector.astype("float32"), limit)
        return [{**self.records[i], "score": float(score)} for score, i in zip(scores[0], ids[0]) if i >= 0]
