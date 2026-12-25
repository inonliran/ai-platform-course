"""Module 0, Day 1: ask the same question with the same context several times."""
import json
from pathlib import Path

from anthropic import Anthropic

from rag import LLM_MODEL, PROMPT, retrieve
from run_baseline import QUESTIONS, grade

RUNS = 10
ROOT = Path(__file__).resolve().parent.parent


def main():
    lines = QUESTIONS.read_text(encoding="utf-8").splitlines()
    q = next(r for r in (json.loads(l) for l in lines if l.strip()) if r["id"] == "q05")

    chunks = retrieve(q["question"])
    context = "\n\n".join(
        f"[{i}] ({c['source']}, page {c['page']})\n{c['text']}" for i, c in enumerate(chunks, 1)
    )
    prompt = PROMPT.format(context=context, question=q["question"])

    client = Anthropic()
    answers, correct = [], 0
    for n in range(1, RUNS + 1):
        msg = client.messages.create(
            model=LLM_MODEL, max_tokens=2000, messages=[{"role": "user", "content": prompt}]
        )
        answer = "".join(b.text for b in msg.content if b.type == "text").strip()
        ok = grade(client, q, answer)
        answers.append(answer)
        correct += ok
        print(f"run {n:2}: {'CORRECT' if ok else 'wrong  '} {msg.usage.output_tokens:4} tokens  "
              f"{answer[:60]!r}", flush=True)

    print(f"\nDifferent answers: {len(set(answers))} of {RUNS}")
    print(f"Correct: {correct} of {RUNS}")
    out = ROOT / "results" / "m0_repeat.json"
    out.write_text(json.dumps(answers, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
