from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import get_session, init_db
from app.models import PracticeQuestion, QuestionBank

DATABASE_URL = f"sqlite:///{ROOT / 'data' / 'cissp.db'}"
SIMPLIFIED_ONLY_CHARS = set("后为这会术关体题项错误与译标记审")
ENGLISH_WORD_RE = re.compile(r"[A-Za-z]{4,}")
VALID_ANSWER_KEYS = {"A", "B", "C", "D"}


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    return " ".join(value.replace("\r", " ").split())


def contains_cjk(text: str) -> bool:
    return any("\u4e00" <= ch <= "\u9fff" for ch in text)


def contains_simplified_chars(text: str) -> bool:
    return any(ch in SIMPLIFIED_ONLY_CHARS for ch in text)


def english_word_count(text: str) -> int:
    return len(ENGLISH_WORD_RE.findall(text))


def analyze_translation(source: str, target: str, field_name: str) -> list[str]:
    source = clean_text(source)
    target = clean_text(target)
    reasons: list[str] = []

    if not source:
        return reasons
    if not target:
        return [f"{field_name}_translation_missing"]
    if source == target:
        reasons.append(f"{field_name}_translation_same_as_source")
    if contains_simplified_chars(target):
        reasons.append(f"{field_name}_contains_simplified_chinese")
    if english_word_count(target) >= 8 and contains_cjk(target):
        reasons.append(f"{field_name}_contains_excessive_english")
    return reasons


def analyze_question(question: PracticeQuestion) -> tuple[list[str], bool]:
    reasons: list[str] = []
    disable = False

    if not clean_text(question.prompt):
        reasons.append("prompt_missing")
        disable = True

    for letter in ("a", "b", "c", "d"):
        if not clean_text(getattr(question, f"option_{letter}")):
            reasons.append(f"option_{letter}_missing")
            disable = True

    if question.answer_key not in VALID_ANSWER_KEYS:
        reasons.append("answer_key_invalid")
        disable = True

    reasons.extend(analyze_translation(question.prompt, question.prompt_zh, "prompt"))
    reasons.extend(analyze_translation(question.option_a, question.option_a_zh, "option_a"))
    reasons.extend(analyze_translation(question.option_b, question.option_b_zh, "option_b"))
    reasons.extend(analyze_translation(question.option_c, question.option_c_zh, "option_c"))
    reasons.extend(analyze_translation(question.option_d, question.option_d_zh, "option_d"))

    if clean_text(question.explanation):
        reasons.extend(analyze_translation(question.explanation, question.explanation_zh, "explanation"))

    return sorted(set(reasons)), disable


def main() -> None:
    parser = argparse.ArgumentParser(description="Flag suspicious practice questions for review.")
    parser.add_argument("--bank", default="", help="Optional bank slug filter.")
    parser.add_argument("--apply", action="store_true", help="Write the review flags back to the database.")
    args = parser.parse_args()

    init_db(DATABASE_URL)
    db = get_session()
    try:
        query = db.query(PracticeQuestion).join(QuestionBank).order_by(PracticeQuestion.question_number.asc())
        if args.bank:
            query = query.filter(QuestionBank.slug == args.bank)
        questions = query.all()

        flagged = []
        reason_counter: Counter[str] = Counter()
        disabled_count = 0

        for question in questions:
            reasons, disable = analyze_question(question)
            if not reasons:
                continue

            flagged.append(
                {
                    "id": question.id,
                    "question_number": question.question_number,
                    "bank": question.bank.slug,
                    "disable": disable,
                    "reasons": reasons,
                }
            )
            reason_counter.update(reasons)

            if args.apply:
                question.needs_review = True
                question.issue_summary = ", ".join(reasons[:8])
                if disable:
                    question.is_disabled = True
                    disabled_count += 1

        if args.apply:
            db.commit()
    finally:
        db.close()

    summary = {
        "questions_scanned": len(questions),
        "flagged_questions": len(flagged),
        "disabled_questions": disabled_count,
        "top_reasons": dict(reason_counter.most_common(12)),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
