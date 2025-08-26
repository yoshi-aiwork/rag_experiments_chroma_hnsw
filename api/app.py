from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import time

from rag.retriever import Retriever
from rag.generator import answer as generate_answer

app = FastAPI(title="AcmeHelp RAG API")
retriever = Retriever()

class AskRequest(BaseModel):
    query: str
    k: int = 5
    filters: Optional[Dict[str, Any]] = None

class AskResponse(BaseModel):
    answer: str
    citations: List[Dict[str, Any]]
    latency_ms: float

@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    r = retriever.query(req.query, k=req.k, where=req.filters, mmr=True, fetch_k=max(20, req.k))
    contexts = [{"id": c.id, "text": c.text, "metadata": c.metadata, "distance": c.distance} for c in r.chunks]
    ans = generate_answer(req.query, contexts)
    cites = [{"id": c["id"], "title": c["metadata"].get("title"), "doc_id": c["metadata"].get("doc_id")} for c in contexts]
    return AskResponse(answer=ans, citations=cites, latency_ms=r.latency_ms)
