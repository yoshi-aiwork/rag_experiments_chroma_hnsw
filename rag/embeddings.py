import os
from typing import List
import numpy as np

class SentenceTransformerEmbedder:
    def __init__(self, model_name: str = None):
        import sentence_transformers  # lazy import
        from sentence_transformers import SentenceTransformer
        self.model_name = model_name or os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
        self.model = SentenceTransformer(self.model_name, device="cpu")

    def embed(self, texts: List[str]) -> np.ndarray:
        vecs = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return np.asarray(vecs, dtype=np.float32)

def get_embedder():
    name = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
    return SentenceTransformerEmbedder(name)
