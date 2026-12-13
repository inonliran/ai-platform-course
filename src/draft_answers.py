"""Draft expected answers for data/questions.jsonl using Claude.

For each question with an empty expected_answer:
  1. pick the PDF(s) named in "source"
  2. score every page by keyword/ID matches, keep the top pages
  3. ask Claude for a short answer + the page it came from
Drafted rows get "verified": false so you know to review them.
"""
import json
import os
import re
import shutil
from pathlib import Path

import pymupdf
from anthropic import Anthropic

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS = ROOT / "data" / "questions.jsonl"
RAW = ROOT / "data" / "raw"
MODEL = "claude-sonnet-5-5"
TOP_PAGES = 8

# How to recognise each source in a file name (compared with - _ . and spaces removed)
SOURCE_KEYS = {
    "NIST 800-53": "80053",
    "NIST 800-171": "800171",
    "NASA SE Handbook": "nasa",
    "OWASP ASVS": "asvs",
}

STOPWORDS = {
    "what", "does", "about", "should", "which", "there", "their", "with", "that",
    "this", "when", "where", "from", "have", "between", "difference", "both",
    "each", "require", "requires", "requirement", "control", "say", "says",
}


def load_env() -> None:
    """Read ANTHROPIC_API_KEY from .env without extra libraries."""
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def normalize(name: str) -> str:
    return re.sub(r"[-_.\s]", "", name.lower())


def load_pdfs() -> dict[str, list[str]]:
    """Return {source name: [page text, ...]} for the 4 PDFs."""
    pdfs = {}
    files = list(RAW.glob("*.pdf"))
    print("PDFs in data/raw:", [f.name for f in files])
    for source, key in SOURCE_KEYS.items():
        match = [f for f in files if key in normalize(f.name)]
        if not match:
            print(f"WARNING: no PDF found for {source} (looking for '{key}' in file name)")
            continue
        with pymupdf.open(match[0]) as doc:
            pdfs[source] = [page.get_text() for page in doc]
        print(f"Loaded {source}: {match[0].name} ({len(pdfs[source])} pages)")
    return pdfs


def find_ids(question: str) -> list[str]:
    """Pull out identifiers like AC-2, AC-2(3), 3.1.1, V2.1.1, 4.2."""
    pattern = r"\b[A-Z]{2}-\d+(?:\(\d+\))?|\bV?\d+(?:\.\d+)+\b"
    return re.findall(pattern, question)


def top_pages(pages: list[str], question: str) -> list[int]:
    ids = find_ids(question)
    words = [w for w in re.findall(r"[a-z]{4,}", question.lower()) if w not in STOPWORDS]
    scores = []
    for i, text in enumerate(pages):
        low = text.lower()
        score = sum(low.count(w) for w in words)
        for ident in ids:
            # exact ID, not followed by another digit (so AC-2 doesn't match AC-20)
            score += 20 * len(re.findall(re.escape(ident) + r"(?!\d)", text))
        scores.append((score, i))
    scores.sort(reverse=True)
    return sorted(i for s, i in scores[:TOP_PAGES] if s > 0)


def build_context(row: dict, pdfs: dict[str, list[str]]) -> str:
    parts = []
    for source in pdfs:
        if source.split()[-1] in row["source"]:  # e.g. "800-53" in "NIST 800-53 + NIST 800-171"
            pages = pdfs[source]
            for i in top_pages(pages, row["question"]):
                parts.append(f"=== {source}, PDF page {i + 1} ===\n{pages[i]}")
    return "\n\n".join(parts)


def ask_claude(client: Anthropic, row: dict, context: str) -> dict:
    prompt = f"""You are building a ground-truth answer key from official documents.
Answer the question using ONLY the pages below.

Question: {row['question']}

Pages:
{context}

Reply with JSON only, no other text:
{{"expected_answer": "1-3 sentence answer", "page": "PDF page number(s) you used, e.g. 19 or 19, 42"}}
If the pages do not contain the answer, use "NOT FOUND" as the expected_answer."""
    resp = client.messages.create(
        model=MODEL,
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}],
    )
    text = "".join(b.text for b in resp.content if b.type == "text")
    match = re.search(r"\{.*\}", text, re.DOTALL)
    return json.loads(match.group(0)) if match else {"expected_answer": "PARSE ERROR: " + text[:200], "page": ""}


def main() -> None:
    load_env()
    client = Anthropic()
    pdfs = load_pdfs()

    rows = [json.loads(l) for l in QUESTIONS.read_text(encoding="utf-8").splitlines() if l.strip()]
    shutil.copy(QUESTIONS, QUESTIONS.with_suffix(".jsonl.bak"))  # safety backup

    for row in rows:
        if str(row.get("expected_answer", "")).strip():
            print(f"{row['id']}: already filled, skipping")
            continue
        context = build_context(row, pdfs)
        if not context:
            print(f"{row['id']}: no matching pages found, skipping")
            continue
        result = ask_claude(client, row, context)
        row["expected_answer"] = result.get("expected_answer", "")
        row["page"] = str(result.get("page", ""))
        row["verified"] = False
        print(f"{row['id']}: p.{row['page']} | {row['expected_answer'][:90]}")

        # save after every question, so a crash loses nothing
        QUESTIONS.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")

    print("\nDone. Backup saved as data/questions.jsonl.bak")


if __name__ == "__main__":
    main()