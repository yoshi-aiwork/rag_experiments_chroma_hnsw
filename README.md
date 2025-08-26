# AcmeHelp — RAG MVP (Chroma + HNSW)

This starter pack gives you:
- **Mock dataset** for a fictional SaaS (Acme Issue Tracker)
- **Ingestion** into **ChromaDB** with HNSW parameters exposed
- **Tiny API** (FastAPI) for `/ask` retrieval + optional generation
- **Evaluator harness** for retrieval metrics (Recall@k, MRR), plus exact baseline

> No external services are required to run the retrieval. If you want LLM answers,
> set `OPENAI_API_KEY` (optional) or plug in your own generator.

## Quickstart

```bash
# 1) Create a virtual environment
python -m venv .venv && source .venv/bin/activate

# 2) Install deps
pip install -r requirements.txt

# 3) Generate a mock corpus (150 docs)
python scripts/generate_corpus.py --out corpus/corpus.jsonl --docs_dir corpus/docs --n 150

# 4) Ingest into Chroma (set HNSW params if you like)
python ingest/ingest_chroma.py --corpus corpus/corpus.jsonl --persist_dir chroma_db \
  --collection acmehelp --metric cosine --m 16 --ef_construction 200 --ef_search 80

# 5) Run the API
uvicorn api.app:app --reload --port 8000

# 6) Try a query (new terminal)
curl -s -X POST http://localhost:8000/ask -H "Content-Type: application/json" \  -d '{"query":"How do I reset 2FA for a user?","k":5,"filters":{"product_area":"auth"}}' | jq .

# 7) Generate QA pairs & evaluate retrieval
python eval/make_qa.py --corpus corpus/corpus.jsonl --out eval/qa_pairs.jsonl --n 60
python eval/evaluate_retrieval.py --qa eval/qa_pairs.jsonl --artifacts artifacts --k 5
```

### What you get
- `corpus/` — generated docs (JSONL + readable Markdown for a sample)
- `ingest/` — chunking + ingestion into Chroma + artifact dumps for evaluation
- `rag/` — embedder and retriever with MMR + citation structs
- `api/` — FastAPI app exposing `/ask`
- `eval/` — QA generator + retrieval evaluator (exact baseline vs. HNSW)

### Notes on HNSW params in Chroma
Different Chroma versions expose HNSW knobs via collection metadata. This starter tries common keys and logs if unsupported:
- `hnsw:space` in {`cosine`, `l2`, `ip`}
- `hnsw:M`, `hnsw:efConstruction`, `hnsw:efSearch`

Even if a given key is ignored by your version, retrieval still works with defaults. Check your logs for warnings.

### Optional LLM generation
Set `OPENAI_API_KEY` to enable answer generation. Otherwise, the API returns a concise extractive summary from top chunks.
You can also wire your own model inside `rag/generator.py`.

---

MIT License © 2025
