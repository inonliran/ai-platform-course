"""Validate data/questions.jsonl and report which answers are still missing."""
import json
from collections import Counter
from pathlib import Path

PATH = Path("data/questions.jsonl")
REQUIRED = ["id", "type", "source", "question", "expected_answer", "page"]


def main() -> None:
    rows, errors = [], []
    for n, line in enumerate(PATH.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as e:
            errors.append(f"line {n}: invalid JSON ({e.msg})")
            continue
        missing = [k for k in REQUIRED if k not in row]
        if missing:
            errors.append(f"line {n}: missing fields {missing}")
        rows.append(row)

    ids = [r.get("id") for r in rows]
    dupes = [i for i, c in Counter(ids).items() if c > 1]
    if dupes:
        errors.append(f"duplicate ids: {dupes}")

    print(f"Questions: {len(rows)}")
    print("By type:", dict(Counter(r.get("type") for r in rows)))

    empty = [r["id"] for r in rows if not str(r.get("expected_answer", "")).strip()]
    no_page = [r["id"] for r in rows if not str(r.get("page", "")).strip()]
    print(f"Answers filled: {len(rows) - len(empty)}/{len(rows)}")
    if empty:
        print("  Missing answer:", ", ".join(empty))
    if no_page:
        print("  Missing page:  ", ", ".join(no_page))

    if errors:
        print("\nERRORS:")
        for e in errors:
            print("  -", e)
    elif not empty and not no_page and len(rows) == 30:
        print("\nAll good. Ready to commit.")


if __name__ == "__main__":
    main()