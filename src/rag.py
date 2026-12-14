"""Naive RAG, part 2: question -> embed -> top 5 chunks by cosine -> Claude answer.

Usage: uv run python src/rag.py "your question"
Other scripts can import ask(question) -> dict.
"""
import os
import sys
import time
from pathlib import Path

import pg8000.dbapi
import requests
from anthropic import Anthropic
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
DB = dict(user="course", password="course", host="localhost", port=5433, database="course")

VOYAGE_URL = "https://api.voyageai.com/v1/embeddings"
EMBED_MODEL = "voyage-3.5-lite"
LLM_MODEL = "claude-sonnet-5-5"
TOP_K = 5

PROMPT = """Answer the question using only the context below.
If the context does not contain the answer, say "Not found in the documents."
Keep the answer short (2-4 sentences) and mention the document and page you used.

Context:
{context}

Question: {question}"""


def embed_query(text: str) -> str:
    for attempt in range(5):
        r = requests.post(
            VOYAGE_URL,
            headers={"Authorization": f"Bearer {os.environ['VOYAGE_API_KEY']}"},
            json={"input": [text], "model": EMBED_MODEL, "input_type": "query"},
            timeout=60,
        )
        if r.status_code == 429:
            time.sleep(10 * (attempt + 1))
            continue
        r.raise_for_status()
        vec = r.json()["data"][0]["embedding"]
        return "[" + ",".join(f"{x:.6f}" for x in vec) + "]"
    raise RuntimeError("Voyage rate limit")


def retrieve(question: str, k: int = TOP_K) -> list[dict]:
    qvec = embed_query(question)
    conn = pg8000.dbapi.connect(**DB)
    cur = conn.cursor()
    cur.execute(
        """SELECT source, page, text, embedding <=> %s::vector AS distance
           FROM chunks ORDER BY distance LIMIT %s""",
        (qvec, k),
    )
    rows = [dict(source=s, page=p, text=t, distance=float(d)) for s, p, t, d in cur.fetchall()]
    conn.close()
    return rows


def ask(question: str) -> dict:
    t0 = time.time()
    chunks = retrieve(question)
    context = "\n\n".join(
        f"[{i}] ({c['source']}, page {c['page']})\n{c['text']}" for i, c in enumerate(chunks, 1)
    )
    client = Anthropic()
    msg = client.messages.create(
        model=LLM_MODEL,
        max_tokens=600,
        messages=[{"role": "user", "content": PROMPT.format(context=context, question=question)}],
    )
    answer = "".join(b.text for b in msg.content if b.type == "text").strip()
    return {
        "answer": answer,
        "chunks": chunks,
        "input_tokens": msg.usage.input_tokens,
        "output_tokens": msg.usage.output_tokens,
        "seconds": round(time.time() - t0, 1),
    }


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "What does control AC-2 require?"
    res = ask(q)
    print(f"Q: {q}\n")
    print("Retrieved:")
    for c in res["chunks"]:
        print(f"  {c['source']} p.{c['page']}  distance={c['distance']:.3f}")
    print(f"\nA: {res['answer']}\n")
    print(f"({res['input_tokens']} in / {res['output_tokens']} out tokens, {res['seconds']}s)")
