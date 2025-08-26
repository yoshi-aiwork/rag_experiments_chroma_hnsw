import re, math
from typing import List, Dict

def naive_token_count(text: str) -> int:
    # Rough token proxy
    return max(1, len(re.findall(r"\w+|\S", text)))

def chunk_text(text: str, max_tokens: int = 600, overlap: int = 100) -> List[str]:
    """Simple paragraph-based chunking with overlap by sentence spillover."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: List[str] = []
    cur: List[str] = []
    cur_tokens = 0

    for para in paragraphs:
        ptoks = naive_token_count(para)
        if cur_tokens + ptoks > max_tokens and cur:
            chunks.append("\n\n".join(cur))
            # start new chunk with overlap by taking tail of previous chunk (approx by sentences)
            if overlap > 0 and chunks[-1]:
                tail = " ".join(chunks[-1].split()[-overlap:])
                cur = [tail, para]
                cur_tokens = naive_token_count(tail) + ptoks
            else:
                cur = [para]; cur_tokens = ptoks
        else:
            cur.append(para); cur_tokens += ptoks

    if cur:
        chunks.append("\n\n".join(cur))

    return chunks
