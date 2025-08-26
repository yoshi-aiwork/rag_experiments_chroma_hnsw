#!/usr/bin/env python
import argparse, os, json, time, sys, numpy as np
from typing import Dict, List
from tqdm import tqdm

from ingest.chunking import chunk_text
from rag.embeddings import get_embedder

def try_create_collection(client, name: str, metric: str, hnsw_params: dict):
    # Chroma metadata keys vary by version; we try a few common forms.
    meta = {"hnsw:space": metric}
    meta.update({k: v for k, v in hnsw_params.items()})
    try:
        col = client.get_or_create_collection(name=name, metadata=meta)
        print(f"[chroma] Created/loaded collection '{name}' with metadata={meta}")
        return col
    except Exception as e:
        print(f"[warn] Failed to set HNSW metadata directly: {e}")
        # Fallback: create without metadata
        col = client.get_or_create_collection(name=name)
        print(f"[chroma] Created/loaded collection '{name}' with default metadata")
        return col

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True, help="Path to corpus JSONL")
    ap.add_argument("--persist_dir", default="chroma_db")
    ap.add_argument("--collection", default="acmehelp")
    ap.add_argument("--metric", default="cosine", choices=["cosine","l2","ip"])
    ap.add_argument("--m", type=int, default=16)
    ap.add_argument("--ef_construction", type=int, default=200)
    ap.add_argument("--ef_search", type=int, default=80)
    ap.add_argument("--max_tokens", type=int, default=600)
    ap.add_argument("--overlap", type=int, default=100)
    args = ap.parse_args()

    import chromadb
    from chromadb.config import Settings
    client = chromadb.PersistentClient(path=args.persist_dir, settings=Settings(anonymized_telemetry=False))

    hnsw_params = {
        "hnsw:M": args.m,
        "hnsw:efConstruction": args.ef_construction,
        "hnsw:efSearch": args.ef_search,
    }
    collection = try_create_collection(client, args.collection, args.metric, hnsw_params)

    embedder = get_embedder()

    ids, docs, metas, embeds = [], [], [], []
    chunk_records = []
    with open(args.corpus, "r") as f:
        for line in tqdm(f, desc="Reading corpus"):
            doc = json.loads(line)
            chunks = chunk_text(doc["body"], max_tokens=args.max_tokens, overlap=args.overlap)
            for i, ch in enumerate(chunks):
                cid = f"{doc['doc_id']}::ch{i:03d}"
                ids.append(cid)
                docs.append(ch)
                meta = {**doc["metadata"], "doc_id": doc["doc_id"], "title": doc["title"], "section": i}
                metas.append(meta)
                chunk_records.append({"id": cid, "text": ch, "metadata": meta})

    # Embed in batches
    B = 64
    for i in tqdm(range(0, len(docs), B), desc="Embedding"):
        batch = docs[i:i+B]
        vecs = embedder.embed(batch)
        embeds.append(vecs)
    X = np.vstack(embeds)

    # Upsert to Chroma
    print(f"[ingest] Upserting {len(ids)} chunks to Chroma…")
    collection.upsert(ids=ids, documents=docs, metadatas=metas, embeddings=X.tolist())
    print("[ingest] Done.")

    # Dump artifacts for evaluator
    os.makedirs("artifacts", exist_ok=True)
    with open("artifacts/chunks.jsonl", "w") as out:
        for rec in chunk_records:
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
    np.save("artifacts/embeddings.npy", X)
    meta = {"collection": args.collection, "metric": args.metric, **hnsw_params, "max_tokens": args.max_tokens, "overlap": args.overlap}
    with open("artifacts/ingest_meta.json", "w") as f:
        json.dump(meta, f, indent=2)
    print("[artifacts] Wrote artifacts/ (chunks.jsonl, embeddings.npy, ingest_meta.json)")

if __name__ == "__main__":
    main()
