"""One-time fix of the answer key for q11, q12 and q24, then re-score the saved run."""
import json
import re
import sys
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_baseline import QUESTIONS, RUN_FILE, retrieval_hit, write_report  # noqa: E402

PDF = Path(__file__).resolve().parent.parent / "data" / "raw" / "nist_800_53r5.pdf"

HEADINGS = {
    "AC-2": r"AC-2\s+ACCOUNT MANAGEMENT",
    "AC-3": r"AC-3\s+ACCESS ENFORCEMENT",
    "AU-6": r"AU-6\s+AUDIT RECORD REVIEW",
}

EXPECTED = {
    "q12": "AU-6 is Audit Record Review, Analysis, and Reporting. The organization reviews and "
           "analyzes system audit records at a defined frequency for signs of inappropriate or "
           "unusual activity, reports findings to defined personnel or roles, and adjusts the level "
           "of review and reporting when risk changes.",
    "q24": "AC-2 is Account Management: defining account types, assigning account managers, and "
           "approving, creating, modifying, disabling, removing, monitoring and reviewing accounts. "
           "AC-3 is Access Enforcement: the system enforces approved authorizations for logical "
           "access to information and resources according to access control policies.",
}


def find_pages() -> dict[str, int]:
    doc = pymupdf.open(PDF)
    texts = [re.sub(r"[\u2010\u2011\u2012\u2013]", "-", p.get_text()) for p in doc]
    found = {}
    for key, pattern in HEADINGS.items():
        for i, text in enumerate(texts):
            m = re.search(pattern, text)
            if not m:
                continue
            following = text[m.end():] + (texts[i + 1] if i + 1 < len(texts) else "")
            if "Control:" in following[:600]:
                found[key] = i + 1
                break
        if key not in found:
            raise SystemExit(f"Could not find the {key} definition, nothing changed.")
    return found


def load(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def save(path: Path, rows: list[dict]):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def main():
    pages = find_pages()
    print("Control pages:", pages)
    new_pages = {
        "q11": str(pages["AC-2"]),
        "q12": str(pages["AU-6"]),
        "q24": f"{pages['AC-2']}, {pages['AC-3']}",
    }

    questions = load(QUESTIONS)
    for q in questions:
        if q["id"] in new_pages:
            print(f"{q['id']}: page {q.get('page')} -> {new_pages[q['id']]}")
            q["page"] = new_pages[q["id"]]
            q["source"] = "NIST 800-53"
        if q["id"] in EXPECTED:
            q["expected_answer"] = EXPECTED[q["id"]]
    save(QUESTIONS, questions)

    by_id = {q["id"]: q for q in questions}
    rows = load(RUN_FILE)
    for r in rows:
        if r["id"] not in new_pages:
            continue
        chunks = []
        for item in r["retrieved"]:
            source, page = item.rsplit(" p.", 1)
            chunks.append({"source": source, "page": int(page)})
        r["retrieval_hit"] = retrieval_hit(by_id[r["id"]], chunks)
        r["expected"] = by_id[r["id"]]["expected_answer"]
        if r["id"] == "q12":
            r["correct"] = False
    save(RUN_FILE, rows)
    write_report(rows)


if __name__ == "__main__":
    main()
