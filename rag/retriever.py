from dataclasses import dataclass
from typing import List, Dict, Optional, Any
import time, numpy as np

from rag.embeddings import get_embedder

@dataclass
class RetrievedChunk:
    id: str
    text: str
    metadata: Dict[str, Any]
    distance: float

@dataclass
class RetrievalResult:
    query: str
    chunks: List[RetrievedChunk]
    latency_ms: float

class Retriever:
    def __init__(self, persist_dir: str = "chroma_db", collection: str = "acmehelp"):
        import chromadb
        self.persist_dir = persist_dir
        self.collection_name = collection
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.collection = self.client.get_or_create_collection(name=collection)
        self.embedder = get_embedder()

    def query(self, query: str, k: int = 8, where: Optional[Dict] = None, mmr: bool = True, fetch_k: int = 20) -> RetrievalResult:
        t0 = time.time()
        qvec = self.embedder.embed([query])[0]
        include = ["documents","metadatas","distances"]
        res = self.collection.query(
            query_embeddings=[qvec.tolist()], n_results=min(fetch_k, max(k, 1)), where=where, include=include
        )
        docs = res["documents"][0]
        metas = res["metadatas"][0]
        dists = res["distances"][0]
        ids = res["ids"][0]

        # Convert to cosine similarities if metric is cosine distance (Chroma returns smaller=better).
        sims = 1.0 - np.asarray(dists, dtype=np.float32)

        # Optional MMR re-ranking for diversity
        order = list(range(len(docs)))
        if mmr and len(docs) > k:
            # Re-embed top candidates (cheap) for MMR
            cand_vecs = self.embedder.embed(docs)
            selected = []
            lambda_ = 0.5
            while len(selected) < k and order:
                if not selected:
                    j = int(np.argmax(sims))
                    selected.append(j)
                    order.remove(j)
                    continue
                # compute marginal gain
                remaining = [j for j in order]
                gains = []
                for j in remaining:
                    # diversity term is max sim to already selected
                    div = max(float(np.dot(cand_vecs[j], cand_vecs[s])) for s in selected)
                    gain = lambda_ * float(sims[j]) - (1 - lambda_) * div
                    gains.append(gain)
                j_star = remaining[int(np.argmax(gains))]
                selected.append(j_star)
                order.remove(j_star)
            order = selected + [j for j in order if j not in selected]

        chosen = order[:k]
        chunks = [RetrievedChunk(id=ids[i], text=docs[i], metadata=metas[i], distance=float(dists[i])) for i in chosen]
        latency = (time.time() - t0) * 1000.0
        return RetrievalResult(query=query, chunks=chunks, latency_ms=latency)
