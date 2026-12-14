"""Naive RAG, part 1: parse PDFs -> fixed-size chunks -> embeddings -> Postgres.

Embeddings come from the Voyage AI HTTP API, and Postgres is reached through pg8000.
Both are pure Python, because Windows Application Control blocks native DLLs.
Re-running it drops and rebuilds the chunks table from scratch.
"""
import os
import re
import time
from pathlib import Path

import pg8000.dbapi
import pymupdf
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
load_dotenv(ROOT / ".env")
DB = dict(user="course", password="course", host="localhost", port=5433, database="course")

VOYAGE_URL = "https://api.voyageai.com/v1/embeddings"
EMBED_MODEL = "voyage-3.5-lite"
DIM = 1024
CHUNK_WORDS = 375    # ~500 tokens
OVERLAP_WORDS = 38   # ~50 tokens
BATCH = 64


def clean(text: str) -> str:
    """Normalize special hyphens to '-' and collapse whitespace."""
    text = re.sub(r"[‐‑‒–—­]", "-", text)
    return re.sub(r"\s+", " ", text).strip()


def chunk_pdf(path: Path) -> list[dict]:
    """Split one PDF into overlapping word windows; page = page of the first word."""
    words, pages = [], []
    with pymupdf.open(path) as doc:
        for i, page in enumerate(doc, start=1):
            w = clean(page.get_text()).split()
            words += w
            pages += [i] * len(w)
    chunks, step = [], CHUNK_WORDS - OVERLAP_WORDS
    for start in range(0, len(words), step):
        piece = words[start:start + CHUNK_WORDS]
        if len(piece) < 20:
            break
        chunks.append({"source": path.name, "page": pages[start], "text": " ".join(piece)})
    return chunks


def embed(texts: list[str], input_type: str = "document") -> list[list[float]]:
    """Call Voyage in batches, retrying on rate limits."""
    key = os.environ["VOYAGE_API_KEY"]
    out = []
    for i in range(0, len(texts), BATCH):
        batch = texts[i:i + BATCH]
        for attempt in range(6):
            r = requests.post(
                VOYAGE_URL,
                headers={"Authorization": f"Bearer {key}"},
                json={"input": batch, "model": EMBED_MODEL, "input_type": input_type},
                timeout=120,
            )
            if r.status_code == 429:
                wait = 20 * (attempt + 1)
                print(f"  rate limited, waiting {wait}s...")
                time.sleep(wait)
                continue
            r.raise_for_status()
            break
        else:
            raise RuntimeError("Voyage kept rate-limiting; add a payment method on the dashboard")
        data = sorted(r.json()["data"], key=lambda d: d["index"])
        out += [d["embedding"] for d in data]
        print(f"  embedded {min(i + BATCH, len(texts))}/{len(texts)}")
    return out


def to_pgvector(vec) -> str:
    return "[" + ",".join(f"{x:.6f}" for x in vec) + "]"


def main():
    t0 = time.time()
    chunks = []
    for pdf in sorted(RAW.glob("*.pdf")):
        c = chunk_pdf(pdf)
        print(f"{pdf.name}: {len(c)} chunks")
        chunks += c
    print(f"Total: {len(chunks)} chunks")

    print(f"Embedding with {EMBED_MODEL}...")
    vectors = embed([c["text"] for c in chunks])

    conn = pg8000.dbapi.connect(**DB)
    cur = conn.cursor()
    cur.execute("CREATE EXTENSION IF NOT EXISTS vector")
    cur.execute("DROP TABLE IF EXISTS chunks")
    cur.execute(f"""
        CREATE TABLE chunks (
            id SERIAL PRIMARY KEY,
            source TEXT NOT NULL,
            page INT NOT NULL,
            text TEXT NOT NULL,
            embedding vector({DIM}) NOT NULL
        )""")
    rows = [(c["source"], c["page"], c["text"], to_pgvector(v)) for c, v in zip(chunks, vectors)]
    for i in range(0, len(rows), 200):
        cur.executemany(
            "INSERT INTO chunks (source, page, text, embedding) VALUES (%s, %s, %s, %s::vector)",
            rows[i:i + 200],
        )
    conn.commit()
    cur.execute("SELECT source, COUNT(*) FROM chunks GROUP BY source ORDER BY source")
    for source, n in cur.fetchall():
        print(f"  {source}: {n} rows")
    conn.close()
    print(f"Done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
