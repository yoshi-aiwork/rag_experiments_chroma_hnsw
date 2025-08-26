#!/usr/bin/env python
import argparse, json, numpy as np
from collections import defaultdict
from tqdm import tqdm

from rag.embeddings import get_embedder
from rag.retriever import Retriever

def cosine_sim(a, b):
    a = a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-9)
    b = b / (np.linalg.norm(b, axis=1, keepdims=True) + 1e-9)
    return a @ b.T

def load_artifacts(art_dir):
    import json, numpy as np
    chunks, texts, metas, ids = [], [], [], []
    with open(f"{art_dir}/chunks.jsonl", "r") as f:
        for line in f:
            r = json.loads(line)
            chunks.append(r)
            ids.append(r["id"])
            texts.append(r["text"])
            metas.append(r["metadata"])
    X = np.load(f"{art_dir}/embeddings.npy")
    return ids, texts, metas, X

def recall_at_k(pred_ids, gold_doc_id, metas, k):
    preds = pred_ids[:k]
    hits = 0
    for pid in preds:
        # match by parent doc id
        # id format: "{doc_id}::chNNN"
        doc_id = pid.split("::")[0]
        if doc_id == gold_doc_id:
            hits = 1
            break
    return hits

def mrr_at_k(pred_ids, gold_doc_id, metas, k):
    for rank, pid in enumerate(pred_ids[:k], start=1):
        if pid.split("::")[0] == gold_doc_id:
            return 1.0 / rank
    return 0.0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--qa", required=True, help="qa_pairs.jsonl")
    ap.add_argument("--artifacts", default="artifacts")
    ap.add_argument("--k", type=int, default=5)
    args = ap.parse_args()

    ids, texts, metas, X = load_artifacts(args.artifacts)
    embedder = get_embedder()
    retriever = Retriever()

    recs_ann, mrrs_ann = [], []
    recs_exact, mrrs_exact = [], []

    # build mapping id->index
    idx_map = {ids[i]: i for i in range(len(ids))}

    # precompute doc_id per chunk id
    chunk_doc = {ids[i]: metas[i]["doc_id"] for i in range(len(ids))}

    with open(args.qa, "r") as f:
        qa = [json.loads(line) for line in f]

    for row in tqdm(qa, desc="Evaluating"):
        q = row["question"]
        gold_doc = row["doc_id"]
        qv = embedder.embed([q])

        # exact baseline over all chunks
        sims = cosine_sim(qv, X)[0]
        order = np.argsort(-sims)  # descending
        exact_ids = [ids[i] for i in order[:args.k]]

        # ANN via retriever (Chroma HNSW)
        res = retriever.collection.query(
            query_embeddings=qv.tolist(), n_results=args.k, where=None, include=["metadatas","distances","documents","ids"]
        )
        ann_ids = res["ids"][0]

        recs_exact.append(recall_at_k(exact_ids, gold_doc, metas, args.k))
        mrrs_exact.append(mrr_at_k(exact_ids, gold_doc, metas, args.k))
        recs_ann.append(recall_at_k(ann_ids, gold_doc, metas, args.k))
        mrrs_ann.append(mrr_at_k(ann_ids, gold_doc, metas, args.k))

    def avg(xs): return float(np.mean(xs)) if xs else 0.0

    print("--- Retrieval metrics ---")
    print(f"Recall@{args.k}  exact : {avg(recs_exact):.3f}")
    print(f"Recall@{args.k}  HNSW  : {avg(recs_ann):.3f}")
    print(f"MRR@{args.k}     exact : {avg(mrrs_exact):.3f}")
    print(f"MRR@{args.k}     HNSW  : {avg(mrrs_ann):.3f}")

if __name__ == "__main__":
    main()
