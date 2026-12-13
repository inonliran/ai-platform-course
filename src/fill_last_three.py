"""Fill q02, q15, q25 with hand-written answers; find each page in the PDF automatically."""
import json
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
PATH = ROOT / "data" / "questions.jsonl"
RAW = ROOT / "data" / "raw"

ANSWERS = {
    "q02": ("nist_800_53r5.pdf", "AU-6 AUDIT RECORD REVIEW",
            "There is no fixed interval. AU-6 requires reviewing and analyzing audit records at an "
            "organization-defined frequency for signs of inappropriate or unusual activity, and "
            "reporting findings to organization-defined personnel."),
    "q15": ("nist_800_53r5.pdf", "SC-7 BOUNDARY PROTECTION",
            "SC-7 requires monitoring and controlling communications at the system's external and key "
            "internal managed interfaces, putting publicly accessible components in separate subnetworks "
            "(e.g. a DMZ), and connecting to external networks only through managed interfaces such as "
            "gateways and firewalls."),
    "q25": ("nasa_se_handbook.pdf", "Critical Design Review",
            "The PDR shows the preliminary design meets all system requirements with acceptable risk and "
            "is ready to proceed to detailed design. The CDR shows the detailed design is mature enough "
            "to proceed to full-scale fabrication, assembly, integration and test."),
}


def clean(text: str) -> str:
    """Turn special hyphens into '-', collapse all whitespace to single spaces, lowercase."""
    text = re.sub(r"[‐‑‒–—­]", "-", text)
    return re.sub(r"\s+", " ", text).lower()


def find_page(pdf_name: str, phrase: str) -> str:
    """Return the PDF page where the phrase appears with the most text after it (skips the table of contents)."""
    target = clean(phrase)
    best, best_len = "", -1
    with pymupdf.open(RAW / pdf_name) as doc:
        for i, page in enumerate(doc):
            text = clean(page.get_text())
            pos = text.find(target)
            if pos != -1 and "...." not in text[pos:pos + 200]:
                after = len(text) - pos
                if after > best_len:
                    best, best_len = str(i + 1), after
    return best


rows = [json.loads(l) for l in PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
for row in rows:
    if row["id"] in ANSWERS:
        pdf, phrase, answer = ANSWERS[row["id"]]
        row["expected_answer"] = answer
        row["page"] = find_page(pdf, phrase)
        row["verified"] = False
        print(f"{row['id']}: page {row['page'] or 'NOT FOUND'}")
PATH.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")