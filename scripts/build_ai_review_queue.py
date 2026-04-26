from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import get_session, init_db
from app.models import Term

DATABASE_URL = f"sqlite:///{ROOT / 'data' / 'cissp.db'}"
JSON_PATH = ROOT / "data" / "ai_review_candidates.json"
CSV_PATH = ROOT / "data" / "ai_review_candidates.csv"
SUMMARY_PATH = ROOT / "data" / "ai_review_summary.json"
SIMPLIFIED_ONLY_CHARS = set("网证钥进项选审备复数长顺输输出录权级构设务计统")
ENGLISH_WORD_RE = re.compile(r"[A-Za-z]{4,}")


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    return " ".join(value.replace("\r", " ").split())


def contains_cjk(text: str) -> bool:
    return any("\u4e00" <= ch <= "\u9fff" for ch in text)


def contains_simplified_chars(text: str) -> bool:
    return any(ch in SIMPLIFIED_ONLY_CHARS for ch in text)


def has_repeated_clause(text: str) -> bool:
    separators = ["，", "；", ";", ","]
    for sep in separators:
        parts = [part.strip() for part in text.split(sep) if part.strip()]
        if len(parts) != len(set(parts)):
            return True
    return False


def english_word_count(text: str) -> int:
    return len(ENGLISH_WORD_RE.findall(text))


def should_review_term(source: str, target: str) -> tuple[int, list[str]]:
    reasons: list[str] = []
    score = 0
    source = clean_text(source)
    target = clean_text(target)

    if not source:
        return 0, reasons
    if not target:
        return 5, ["term_translation_missing"]

    if source == target and (" " in source or "-" in source) and english_word_count(source) >= 2:
        score += 4
        reasons.append("term_left_in_english")

    if contains_simplified_chars(target):
        score += 4
        reasons.append("term_contains_simplified_chinese")

    if english_word_count(target) >= 3 and contains_cjk(target):
        score += 2
        reasons.append("term_contains_excessive_english")

    return score, reasons


def should_review_definition(source: str, target: str) -> tuple[int, list[str]]:
    reasons: list[str] = []
    score = 0
    source = clean_text(source)
    target = clean_text(target)

    if not source:
        return 0, reasons
    if not target:
        return 5, ["definition_translation_missing"]

    if contains_simplified_chars(target):
        score += 4
        reasons.append("definition_contains_simplified_chinese")

    if has_repeated_clause(target):
        score += 4
        reasons.append("definition_contains_repeated_clause")

    if english_word_count(target) >= 6 and contains_cjk(target):
        score += 3
        reasons.append("definition_contains_excessive_english")

    if ("<" in source or ">" in source) and len(target) >= 80:
        score += 2
        reasons.append("definition_markup_or_formula_heavy")

    if len(target) >= 180:
        score += 2
        reasons.append("definition_long_and_likely_literal")

    if source == target:
        score += 5
        reasons.append("definition_left_in_english")

    return score, reasons


def priority_from_score(score: int) -> str:
    if score >= 6:
        return "high"
    if score >= 3:
        return "medium"
    return "low"


def main() -> None:
    init_db(DATABASE_URL)
    db = get_session()
    try:
        records = db.query(Term).order_by(Term.id.asc()).all()
    finally:
        db.close()

    candidates: list[dict] = []
    reason_counter: Counter[str] = Counter()
    priority_counter: Counter[str] = Counter()

    for record in records:
        field_reviews = []

        term_score, term_reasons = should_review_term(record.term, record.term_zh)
        if term_score >= 3:
            field_reviews.append(
                {
                    "field": "term_zh",
                    "score": term_score,
                    "source_text": clean_text(record.term),
                    "machine_translation": clean_text(record.term_zh),
                    "reasons": term_reasons,
                }
            )

        definition_score, definition_reasons = should_review_definition(record.definition, record.definition_zh)
        if definition_score >= 3:
            field_reviews.append(
                {
                    "field": "definition_zh",
                    "score": definition_score,
                    "source_text": clean_text(record.definition),
                    "machine_translation": clean_text(record.definition_zh),
                    "reasons": definition_reasons,
                }
            )

        extended_score, extended_reasons = should_review_definition(
            record.extended_definition,
            record.extended_definition_zh,
        )
        if extended_score >= 3:
            field_reviews.append(
                {
                    "field": "extended_definition_zh",
                    "score": extended_score,
                    "source_text": clean_text(record.extended_definition),
                    "machine_translation": clean_text(record.extended_definition_zh),
                    "reasons": extended_reasons,
                }
            )

        if not field_reviews:
            continue

        total_score = sum(item["score"] for item in field_reviews)
        priority = priority_from_score(max(item["score"] for item in field_reviews))
        priority_counter[priority] += 1
        for item in field_reviews:
            reason_counter.update(item["reasons"])

        candidates.append(
            {
                "id": record.id,
                "term": record.term,
                "term_zh": record.term_zh,
                "authority": record.authority,
                "domain_slug": record.domain_slug,
                "source_url": record.source_url,
                "priority": priority,
                "total_score": total_score,
                "fields": field_reviews,
            }
        )

    candidates.sort(key=lambda item: ({"high": 0, "medium": 1, "low": 2}[item["priority"]], -item["total_score"], item["id"]))

    JSON_PATH.write_text(json.dumps(candidates, ensure_ascii=False, indent=2), encoding="utf-8")

    with CSV_PATH.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "id",
                "priority",
                "term",
                "term_zh",
                "authority",
                "domain_slug",
                "field",
                "score",
                "reasons",
                "source_text",
                "machine_translation",
                "source_url",
            ],
        )
        writer.writeheader()
        for item in candidates:
            for field in item["fields"]:
                writer.writerow(
                    {
                        "id": item["id"],
                        "priority": item["priority"],
                        "term": item["term"],
                        "term_zh": item["term_zh"],
                        "authority": item["authority"],
                        "domain_slug": item["domain_slug"],
                        "field": field["field"],
                        "score": field["score"],
                        "reasons": "|".join(field["reasons"]),
                        "source_text": field["source_text"],
                        "machine_translation": field["machine_translation"],
                        "source_url": item["source_url"],
                    }
                )

    summary = {
        "candidate_records": len(candidates),
        "priorities": dict(priority_counter),
        "reasons": dict(reason_counter.most_common()),
        "json_path": str(JSON_PATH),
        "csv_path": str(CSV_PATH),
    }
    SUMMARY_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
