"""Module 0, Day 1: what one question costs, and the average over the 30 baseline questions."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from rag import ask  # noqa: E402

PRICE_IN = 2.0    # USD per million input tokens (Sonnet 5.5)
PRICE_OUT = 10.0  # USD per million output tokens


def show(title: str, tokens_in: float, tokens_out: float):
    cost_in = tokens_in * PRICE_IN / 1_000_000
    cost_out = tokens_out * PRICE_OUT / 1_000_000
    total = cost_in + cost_out
    print(f"\n{title}")
    print(f"  input : {tokens_in:7.0f} tokens  ${cost_in:.5f}  ({100 * cost_in / total:.0f}%)")
    print(f"  output: {tokens_out:7.0f} tokens  ${cost_out:.5f}  ({100 * cost_out / total:.0f}%)")
    print(f"  total : ${total:.5f} per question, ${total * 1000:.2f} per 1,000 questions")


def main():
    question = "How should CUI on portable storage devices be protected?"
    res = ask(question)
    show("One question", res["input_tokens"], res["output_tokens"])

    path = ROOT / "results" / "baseline_run.jsonl"
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    show("Average of your 30 questions",
         sum(r["input_tokens"] for r in rows) / len(rows),
         sum(r["output_tokens"] for r in rows) / len(rows))


if __name__ == "__main__":
    main()
