import os, time
from typing import List, Dict

def simple_extractive_answer(question: str, contexts: List[Dict], max_tokens: int = 120) -> str:
    # naive extractive: take the most relevant chunk's first sentences
    if not contexts:
        return "I couldn’t find relevant content to answer that."
    top = contexts[0]["text"]
    # Take first ~max_tokens words
    words = top.split()
    snippet = " ".join(words[:max_tokens])
    cites = " ".join([f"[{i+1}: {c['metadata'].get('title','')}]" for i, c in enumerate(contexts[:3])])
    return f"{snippet}\n\nSources: {cites}"

def generate_with_openai(question: str, contexts: List[Dict]) -> str:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return simple_extractive_answer(question, contexts)
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        context_text = "\n\n".join([f"Title: {c['metadata'].get('title','')}\nText: {c['text']}" for c in contexts[:4]])
        prompt = (
            "You are AcmeHelp. Answer the user question using only the context. "
            "Cite sources as [1], [2], etc. If unsure, say you don't know.\n\n"
            f"Question: {question}\n\nContext:\n{context_text}"
        )
        rsp = client.chat.completions.create(
            model="gpt-4o-mini", messages=[{"role":"user","content":prompt}], temperature=0.2, max_tokens=350
        )
        return rsp.choices[0].message.content
    except Exception as e:
        return simple_extractive_answer(question, contexts)

def answer(question: str, contexts: List[Dict]) -> str:
    return generate_with_openai(question, contexts)
