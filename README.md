# AcmeHelp — RAG MVP (Chroma + HNSW)

A lightweight Retrieval-Augmented Generation (RAG) starter that stores chunked knowledge in **ChromaDB** (HNSW index) and serves grounded, cited answers via a tiny **FastAPI** service. It includes a synthetic dataset generator, ingestion pipeline, retrieval, and a simple evaluator.

---

## 1) Business problem & goals

**Problem.** Support and success teams waste time hunting for answers across scattered docs, leading to slow responses and inconsistent guidance.

**Solution.** A Q&A assistant that retrieves the most relevant chunks from a unified knowledge base and generates concise answers **with citations** to build trust.

**Primary KPIs (MVP)**
- **Time-to-first-useful-answer**: ≤ **2.0 s** (p95 retrieval ≤ 300 ms; generation ≤ 1.7 s with a small model).
- **Retrieval quality**: **Recall@5 ≥ 0.75** on a held-out QA set.
- **Helpfulness** (1–5): **≥ 4.0** in dogfooding.
- **Abstain correctness**: declines to answer when confidence is low, offering related sources.

**Personas**
- **Support Agent** — needs fast, consistent “how-to” steps.
- **Customer Admin** — wants role/product-area filtered answers.
- **Developer** — needs code-adjacent snippets and API guidance.
- **Content Owner** — updates docs; monitors feedback to improve coverage.

---

## 2) System architecture (high-level)

+-------------------+ +--------------------+
| Client / UI | ---> | FastAPI /ask |
| (curl, app, etc) | | (citations out) |
+-------------------+ +---------+----------+
|
v
+---------+----------+
| Retriever |
| (filters, MMR) |
+----+----------+----+
| |
| v
| +------+-------------------+
| | Embedding Model |
| | (SentenceTransformers) |
| +-------------------------+
v
+-----------+------------------------------+
| ChromaDB (HNSW index) |
| • vector store + metadata filters |
| • tunable M, efConstruction, efSearch |
+-----------+------------------------------+
|
v
+---------+---------+
| Logs & Artifacts |
| (chunks, eval) |
+-------------------+

vbnet
Always show details

Copy

**Key flows**
1) **Ingestion** → Clean → Chunk (≈600 tokens, 100 overlap) → Embed (L2-normalized) → Upsert to Chroma with metadata (`product_area`, `audience`, etc.).  
2) **Query** → Embed query → HNSW retrieve `k=8–12` (fetch more, then **MMR** down to top-k) → Compose answer with **citations** → Optional LLM generation.  
3) **Evaluation** → Generate QA pairs → Compare **exact cosine baseline** vs **HNSW** (Recall@k, MRR, latency).

**HNSW knobs**
- `M` (graph degree): 8–32 (↑memory, ↑recall)
- `efConstruction`: 100–500 (↑build time, ↑recall)
- `efSearch`: 40–200 (↑latency, ↑recall)
- `space/metric`: `cosine` (default here). Keep embeddings normalized.

---

## 3) Data model & chunking

**Document schema (JSONL)**
```yaml
doc_id: string
title: string
body: string            # markdown allowed
metadata:
  product_area: ["auth","projects","notifications","billing","integrations","search","api","security"]
  audience: ["admin","end_user","developer","support"]
  version: "YYYY.MM"
  last_updated: "YYYY-MM-DD"
  tags: [string]
```
Chunking strategy

Target ≈600 tokens with ≈100-token overlap.

Split by paragraphs/headers; store inherited metadata + section index.

Encourage diversity with MMR and cap over-citation from the same doc_id.

## 4) Roadmap (4 sprints)
### Sprint 1 — Corpus & ingestion

Generate ~150 synthetic docs (FAQs, how-tos, troubleshooting, release notes, pricing).

Implement chunking & embeddings; upsert to Chroma with metadata filters.

Persist HNSW index; expose metric and index knobs in CLI.

### Sprint 2 — Retrieval & API

Query → embed → HNSW retrieve → MMR rank → citations.

Minimal /ask endpoint (FastAPI) with latency & score logging.

Smoke tests for filters and k/threshold behavior.

### Sprint 3 — Prompting & quality

Prompt template with strict use-only-context rule and abstain behavior.

Offline evaluation harness: Recall@k, MRR, latency p50/p95.

Parameter sweeps: chunk size/overlap, M, efSearch, model choice.

### Sprint 4 — UX & polish

Lightweight UI (optional): input, filters, answer panel with source chips.

Feedback loop (👍/👎) with error taxonomy (hallucinated / outdated / partial).

Runbook: re-index cadence, index maintenance, monitoring basics.

### 5) User stories (with acceptance criteria)
End users

As a support agent, I can ask “How do I reset 2FA for a user?” and get a step-by-step answer with 2–3 citations.
Acceptance: Response ≤ 2 s; at least 2 sources; no contradictions.

As a customer admin, I can filter answers to product_area="auth" to increase relevance.
Acceptance: Retrieval respects metadata filters; unrelated areas do not appear in top-k.

As a developer, I see code-adjacent snippets when available, with doc_id/section for deep-linking.
Acceptance: Citations include doc_id and section; snippet appears in the cited doc.

Operators / Admin

As a content owner, I can add/update docs and see them reflected after ingestion.
Acceptance: Re-ingestion upserts new chunks and updates metadata; duplicates are de-duplicated by id.

As a QA lead, I can run the evaluator and view Recall@5/MRR to track regressions.
Acceptance: CLI prints metrics and writes JSON/CSV artifacts.

As a platform engineer, I can tune efSearch to meet latency SLOs without large recall loss.
Acceptance: Config param changes are picked up without code edits; logs show effective values.

### 6) Evaluation plan
Offline

Create 60–80 QA pairs; mark expected doc_id.

Report: Recall@k, MRR@k, p50/p95 latency.

Experiments: chunk size/overlap, embedding model, M, efSearch, with/without MMR.

Live

Log query, retrieved IDs/scores, answer length, and latency.

Collect feedback (👍/👎 + reason) and track abstain rate.

Audit a sample of answers weekly for citation correctness.

### 7) Risks & mitigations
Hallucinations → strict “use-only-context” prompting + abstain threshold + shorter answers.

Over/under-chunking → run parameter sweeps; inspect misses by query type.

Index drift (stale/deleted docs) → version docs; periodic rebuild or incremental upserts.

Latency spikes → cap k, tune efSearch, warm the embedder, cache frequent queries.

### 8) Getting started
bash
Always show details

Copy
# 1) Create a virtual environment
python -m venv .venv && source .venv/bin/activate

# 2) Install dependencies
pip install -r requirements.txt

# 3) Generate a mock corpus (150 docs)
python scripts/generate_corpus.py --out corpus/corpus.jsonl --docs_dir corpus/docs --n 150

# 4) Ingest into Chroma (tune HNSW params as needed)
python ingest/ingest_chroma.py --corpus corpus/corpus.jsonl --persist_dir chroma_db \
  --collection acmehelp --metric cosine --m 16 --ef_construction 200 --ef_search 80

# 5) Run the API
uvicorn api.app:app --reload --port 8000

# 6) Try a query
curl -s -X POST http://localhost:8000/ask -H "Content-Type: application/json" \
  -d '{"query":"How do I reset 2FA for a user?","k":5,"filters":{"product_area":"auth"}}' | jq .

# 7) Make QA and evaluate retrieval
python eval/make_qa.py --corpus corpus/corpus.jsonl --out eval/qa_pairs.jsonl --n 60
python eval/evaluate_retrieval.py --qa eval/qa_pairs.jsonl --artifacts artifacts --k 5
Environment variables

OPENAI_API_KEY=         # optional; enables generation
EMBEDDING_MODEL=all-MiniLM-L6-v2

### 9) Repository layout
bash
Always show details

Copy
acmehelp/
  api/
    app.py                  # FastAPI `/ask`
  corpus/
    corpus.jsonl            # generated JSONL
    docs/                   # readable markdown copies (samples)
  eval/
    make_qa.py              # create synthetic QA pairs
    evaluate_retrieval.py   # exact vs HNSW metrics
  ingest/
    chunking.py             # chunking utilities
    ingest_chroma.py        # corpus → Chroma (HNSW params exposed)
  rag/
    embeddings.py           # (SentenceTransformers) normalized embeddings
    retriever.py            # retrieval + MMR
    generator.py            # extractive or LLM-based answerer
  scripts/
    generate_corpus.py      # synth corpus generator
  artifacts/                # (created after ingest/eval)
  requirements.txt
  .env.example
  README.md

### 10) Design principles
Ground first. Retrieval quality and citations before fancy generation.

Small, composable pieces. Each module can be swapped independently.

Measure everything. Exact baseline, latency, and Recall/MRR in CLI tools.

Safe defaults. Cosine similarity with normalized vectors; conservative thresholds; graceful abstain.


This starter pack gives you:
- **Mock dataset** for a fictional SaaS (Acme Issue Tracker)
- **Ingestion** into **ChromaDB** with HNSW parameters exposed
- **Tiny API** (FastAPI) for `/ask` retrieval + optional generation
- **Evaluator harness** for retrieval metrics (Recall@k, MRR), plus exact baseline

> No external services are required to run the retrieval. If you want LLM answers,
> set `OPENAI_API_KEY` (optional) or plug in your own generator.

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
