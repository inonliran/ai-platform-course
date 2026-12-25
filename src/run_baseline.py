"""Run the 30 questions through the naive RAG and write the baseline.

Usage:
  uv run python src/run_baseline.py            # run the questions
  uv run python src/run_baseline.py --rebuild  # rebuild the index first, then run
Outputs: results/baseline_run.jsonl (every answer) and results/baseline.md (scores).
Grades come from Claude and are a DRAFT: review them and flip "correct" by hand if needed,
then run:  uv run python src/run_baseline.py --report
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import pg8000.dbapi
from anthropic import Anthropic

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rag import DB, LLM_MODEL, ask  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS = ROOT / "data" / "questions.jsonl"
RESULTS = ROOT / "results"
RUN_FILE = RESULTS / "baseline_run.jsonl"
REPORT = RESULTS / "baseline.md"

SOURCE_KEYS = {"800-53": "80053", "800-171": "800171", "nasa": "nasa", "asvs": "asvs"}

JUDGE = """You grade answers from a document Q&A system.
Question: {q}
Expected answer: {expected}
System answer: {answer}

Is the system answer correct, meaning it states the key facts of the expected answer
without contradicting it? Extra detail is fine. "Not found" is wrong.
Reply with exactly one word: CORRECT or WRONG."""


def norm(s: str) -> str:
    return re.sub(r"[-_. ]", "", s.lower())


def retrieval_hit(q: dict, chunks: list[dict]) -> bool:
    pages = [int(p) for p in re.findall(r"\d+", str(q.get("page", "")))]
    keys = [v for k, v in SOURCE_KEYS.items() if norm(k) in norm(q.get("source", ""))]
    for c in chunks:
        if keys and not any(k in norm(c["source"]) for k in keys):
            continue
        if any(abs(c["page"] - p) <= 1 for p in pages):
            return True
    return False


def grade(client, q: dict, answer: str) -> bool:
    msg = client.messages.create(
        model=LLM_MODEL,
        max_tokens=2000,
        messages=[{"role": "user", "content": JUDGE.format(
            q=q["question"], expected=q["expected_answer"], answer=answer)}],
    )
    text = "".join(b.text for b in msg.content if b.type == "text").upper()
    verdicts = re.findall(r"\b(CORRECT|WRONG)\b", text)
    if not verdicts:
        raise RuntimeError(f"No grade for {q['id']}: {text!r} (stop: {msg.stop_reason})")
    return verdicts[-1] == "CORRECT"


def chunk_count() -> int:
    conn = pg8000.dbapi.connect(**DB)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM chunks")
    n = cur.fetchone()[0]
    conn.close()
    return n


def write_report(rows: list[dict]):
    by_type = defaultdict(lambda: [0, 0, 0])  # correct, hits, total
    for r in rows:
        t = by_type[r["type"]]
        t[0] += r["correct"]
        t[1] += r["retrieval_hit"]
        t[2] += 1
    total = len(rows)
    correct = sum(r["correct"] for r in rows)
    hits = sum(r["retrieval_hit"] for r in rows)
    tokens_in = sum(r["input_tokens"] for r in rows)
    tokens_out = sum(r["output_tokens"] for r in rows)
    avg_s = sum(r["seconds"] for r in rows) / total

    lines = [
        "# Baseline: naive RAG",
        "",
        "Setup: PyMuPDF, fixed-size chunks (~500 tokens, ~50 overlap), voyage-3.5-lite embeddings,",
        f"pgvector cosine top 5, {LLM_MODEL} answers. No metadata, keyword search or reranking.",
        "",
        f"- Chunks in index: **{chunk_count()}**",
        f"- Answer accuracy: **{correct}/{total} ({100 * correct / total:.0f}%)**",
        f"- Retrieval hit (expected page ±1 in top 5): **{hits}/{total}**",
        f"- Tokens: {tokens_in} in / {tokens_out} out, avg {avg_s:.1f}s per question",
        "",
        "| Type | Correct | Retrieval hit |",
        "|---|---|---|",
    ]
    for t, (c, h, n) in sorted(by_type.items()):
        lines.append(f"| {t} | {c}/{n} | {h}/{n} |")
    lines += ["", "## Per question", "", "| ID | Type | Correct | Hit | Answer |", "|---|---|---|---|---|"]
    for r in rows:
        ans = r["answer"].replace("|", "/").replace("\n", " ")[:120]
        lines.append(f"| {r['id']} | {r['type']} | {'yes' if r['correct'] else 'no'} | "
                     f"{'yes' if r['retrieval_hit'] else 'no'} | {ans} |")
    lines += ["", "Grades are drafted by an LLM judge, for review by hand."]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nAccuracy {correct}/{total}, retrieval hit {hits}/{total}")
    for t, (c, h, n) in sorted(by_type.items()):
        print(f"  {t:<11} correct {c}/{n}   hit {h}/{n}")
    print(f"Wrote {REPORT.relative_to(ROOT)}")


def main():
    RESULTS.mkdir(exist_ok=True)
    if "--report" in sys.argv:
        rows = [json.loads(l) for l in RUN_FILE.read_text(encoding="utf-8").splitlines() if l.strip()]
        write_report(rows)
        return
    if "--rebuild" in sys.argv:
        import build_index
        build_index.main()

    client = Anthropic()
    questions = [json.loads(l) for l in QUESTIONS.read_text(encoding="utf-8").splitlines() if l.strip()]
    rows = []
    for q in questions:
        res = ask(q["question"])
        ok = grade(client, q, res["answer"])
        hit = retrieval_hit(q, res["chunks"])
        rows.append({
            "id": q["id"], "type": q["type"], "question": q["question"],
            "expected": q["expected_answer"], "answer": res["answer"],
            "correct": ok, "retrieval_hit": hit,
            "retrieved": [f"{c['source']} p.{c['page']}" for c in res["chunks"]],
            "input_tokens": res["input_tokens"], "output_tokens": res["output_tokens"],
            "seconds": res["seconds"],
        })
        print(f"{q['id']} {q['type']:<11} {'CORRECT' if ok else 'wrong  '} hit={'Y' if hit else 'n'}", flush=True)
    RUN_FILE.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
                        encoding="utf-8")
    write_report(rows)


if __name__ == "__main__":
    main()
