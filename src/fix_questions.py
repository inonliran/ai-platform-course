"""One-off fix: rewrite 8 questions so they match the real PDF wording, and clear their answers."""
import json
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "data" / "questions.jsonl"

FIXES = {
    "q02": "According to NIST 800-53 control AU-6, how often must audit records be reviewed and analyzed?",
    "q15": "What does control SC-7 Boundary Protection require?",
    "q16": "What does NIST 800-171 requirement 03.01.01 Account Management say?",
    "q17": "What does NIST 800-171 requirement 03.05.03 Multi-Factor Authentication require?",
    "q19": "What does ASVS requirement 2.1.1 say about password length?",
    "q21": "Which NIST 800-53 controls are the source of NIST 800-171 requirement 03.01.01 Account Management?",
    "q25": "What is the difference between a Preliminary Design Review and a Critical Design Review?",
    "q30": "What does NIST 800-53 control SC-28 Protection of Information at Rest require, and which NIST 800-171 requirement covers protecting CUI at rest?",
}

rows = [json.loads(l) for l in PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
for row in rows:
    if row["id"] in FIXES:
        row["question"] = FIXES[row["id"]]
        row["expected_answer"] = ""
        row["page"] = ""
        print(f"fixed {row['id']}")
PATH.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")