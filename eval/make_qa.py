#!/usr/bin/env python
import argparse, json, random, re

def question_from_title(title: str):
    title = title.strip()
    if re.search(r"^how to|^how do i|^set up|^configure", title, re.I):
        return title if title.endswith("?") else title + "?"
    if re.search(r"^what is|^what are", title, re.I):
        return title if title.endswith("?") else title + "?"
    # generic form
    return f"How do I {title.lower()}?" if not title.endswith("?") else title

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--out", default="eval/qa_pairs.jsonl")
    ap.add_argument("--n", type=int, default=60)
    args = ap.parse_args()

    docs = []
    with open(args.corpus, "r") as f:
        for line in f:
            d = json.loads(line)
            docs.append(d)
    random.shuffle(docs)

    out = []
    for d in docs[:args.n]:
        q = question_from_title(d["title"])
        out.append({"question": q, "doc_id": d["doc_id"], "title": d["title"]})

    with open(args.out, "w") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"Wrote {len(out)} QA pairs to {args.out}")

if __name__ == "__main__":
    main()
