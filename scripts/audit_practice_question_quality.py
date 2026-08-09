from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import get_session, init_db
from app.models import PracticeQuestion, QuestionBank

DATABASE_URL = f"sqlite:///{ROOT / 'data' / 'cissp.db'}"
DEFAULT_REPORT_PATH = ROOT / "data" / "practice_question_quality_report.json"
DEFAULT_FINDINGS_PATH = ROOT / "data" / "practice_question_quality_findings.json"
SIMPLIFIED_ONLY_CHARS = set("?蛹餈??臬雿?憿寥?霂臭?霂?霈啣恣")
ENGLISH_WORD_RE = re.compile(r"[A-Za-z]{4,}")
ASCII_LONG_RE = re.compile(r"[A-Za-z][A-Za-z0-9/().,:;_-]{8,}")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
VALID_ANSWER_KEYS = {"A", "B", "C", "D"}

KNOWN_BAD_TRANSLATIONS = [
    {
        "field": "option_c_zh",
        "source_contains": "SLE",
        "target_contains": "紅斑狼瘡",
        "reason": "sle_mistranslated_as_lupus",
        "severity": "high",
    },
    {
        "field": "option_a_zh",
        "source_contains": "policy",
        "target_contains": "策略",
        "reason": "policy_translated_as_strategy",
        "severity": "medium",
    },
    {
        "field": "option_b_zh",
        "source_contains": "policy",
        "target_contains": "策略",
        "reason": "policy_translated_as_strategy",
        "severity": "medium",
    },
    {
        "field": "option_c_zh",
        "source_contains": "policy",
        "target_contains": "策略",
        "reason": "policy_translated_as_strategy",
        "severity": "medium",
    },
    {
        "field": "option_d_zh",
        "source_contains": "policy",
        "target_contains": "策略",
        "reason": "policy_translated_as_strategy",
        "severity": "medium",
    },
]


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    return " ".join(value.replace("\r", " ").split())


def contains_cjk(text: str) -> bool:
    return bool(CJK_RE.search(text))


def english_word_count(text: str) -> int:
    return len(ENGLISH_WORD_RE.findall(text))


def long_ascii_fragment_count(text: str) -> int:
    return len(ASCII_LONG_RE.findall(text))


def contains_simplified_chars(text: str) -> bool:
    return any(ch in SIMPLIFIED_ONLY_CHARS for ch in text)


def shorten(text: str, limit: int = 240) -> str:
    text = clean_text(text)
    return text[:limit]


def add_reason(reasons: list[dict], reason: str, severity: str, field: str, detail: str = "") -> None:
    reasons.append(
        {
            "reason": reason,
            "severity": severity,
            "field": field,
            "detail": detail,
        }
    )


def analyze_bilingual_field(*, source: str, target: str, field: str) -> list[dict]:
    reasons: list[dict] = []
    source = clean_text(source)
    target = clean_text(target)

    if not source:
        return reasons
    if not target:
        add_reason(reasons, "translation_missing", "high", field)
        return reasons
    if source == target:
        add_reason(reasons, "translation_same_as_source", "high", field)
    if contains_simplified_chars(target):
        add_reason(reasons, "contains_simplified_or_mojibake_chars", "high", field)
    if english_word_count(target) >= 8 and contains_cjk(target):
        add_reason(reasons, "contains_excessive_english", "medium", field)
    if long_ascii_fragment_count(target) >= 2 and contains_cjk(target):
        add_reason(reasons, "contains_long_ascii_fragments", "medium", field)
    return reasons


def analyze_question(question: PracticeQuestion) -> tuple[list[dict], dict]:
    reasons: list[dict] = []

    source_fields = {
        "prompt_zh": (question.prompt, question.prompt_zh),
        "option_a_zh": (question.option_a, question.option_a_zh),
        "option_b_zh": (question.option_b, question.option_b_zh),
        "option_c_zh": (question.option_c, question.option_c_zh),
        "option_d_zh": (question.option_d, question.option_d_zh),
        "explanation_zh": (question.explanation, question.explanation_zh),
    }
    for field, (source, target) in source_fields.items():
        reasons.extend(analyze_bilingual_field(source=source, target=target, field=field))

    if not clean_text(question.detailed_explanation):
        add_reason(reasons, "detailed_explanation_missing", "high", "detailed_explanation")
    elif len(clean_text(question.detailed_explanation)) < 240:
        add_reason(reasons, "detailed_explanation_too_short", "medium", "detailed_explanation")

    if not clean_text(question.detailed_explanation_zh):
        add_reason(reasons, "detailed_explanation_zh_missing", "high", "detailed_explanation_zh")
    else:
        detailed_zh = clean_text(question.detailed_explanation_zh)
        if len(detailed_zh) < 120:
            add_reason(reasons, "detailed_explanation_zh_too_short", "medium", "detailed_explanation_zh")
        if english_word_count(detailed_zh) >= 10 and contains_cjk(detailed_zh):
            add_reason(reasons, "detailed_explanation_zh_contains_excessive_english", "medium", "detailed_explanation_zh")

    for field, source, target in (
        ("option_a_zh", question.option_a, question.option_a_zh),
        ("option_b_zh", question.option_b, question.option_b_zh),
        ("option_c_zh", question.option_c, question.option_c_zh),
        ("option_d_zh", question.option_d, question.option_d_zh),
    ):
        source_text = clean_text(source)
        target_text = clean_text(target)
        if source_text in VALID_ANSWER_KEYS and target_text and target_text != source_text:
            add_reason(reasons, "answer_label_should_not_be_translated", "high", field, f"{source_text} -> {target_text}")

    for rule in KNOWN_BAD_TRANSLATIONS:
        source_text = clean_text(getattr(question, rule["field"].replace("_zh", "")))
        target_text = clean_text(getattr(question, rule["field"]))
        if rule["source_contains"].lower() in source_text.lower() and rule["target_contains"] in target_text:
            add_reason(reasons, rule["reason"], rule["severity"], rule["field"], target_text)

    if question.answer_key not in VALID_ANSWER_KEYS:
        add_reason(reasons, "answer_key_invalid", "high", "answer_key", str(question.answer_key))

    prompt_text = clean_text(question.prompt)
    if re.search(r"\b(?:choose|select)\s+(?:the\s+)?two\b|\(\s*choose\s+two\s*\)", prompt_text, re.IGNORECASE):
        if question.answer_key in VALID_ANSWER_KEYS:
            add_reason(
                reasons,
                "multi_select_question_has_single_answer_key",
                "high",
                "answer_key",
                str(question.answer_key),
            )

    for field in ("option_a", "option_b", "option_c", "option_d"):
        option_text = clean_text(getattr(question, field))
        if re.search(r"(?:^|\s)[EF][.)]\s+", option_text):
            add_reason(reasons, "extra_options_merged_into_abcd", "high", field, shorten(option_text))

    explanation_prefix = re.match(r"^[\s,;:]*([A-D](?:\s*[,/&+]\s*[A-D])+)", clean_text(question.explanation), re.IGNORECASE)
    if explanation_prefix and question.answer_key not in set(re.findall(r"[A-D]", explanation_prefix.group(1).upper())):
        add_reason(
            reasons,
            "answer_key_conflicts_with_explanation_prefix",
            "high",
            "answer_key",
            f"key={question.answer_key}; explanation={explanation_prefix.group(1)}",
        )

    severity_rank = {"high": 3, "medium": 2, "low": 1}
    highest = max((severity_rank[item["severity"]] for item in reasons), default=0)
    severity = {3: "high", 2: "medium", 1: "low", 0: "ok"}[highest]

    return reasons, {"severity": severity}


def build_question_record(question: PracticeQuestion, reasons: list[dict], meta: dict) -> dict:
    return {
        "id": question.id,
        "question_number": question.question_number,
        "bank": question.bank.slug if question.bank else "",
        "severity": meta["severity"],
        "reason_codes": [item["reason"] for item in reasons],
        "reasons": reasons,
        "snippets": {
            "prompt": shorten(question.prompt),
            "prompt_zh": shorten(question.prompt_zh),
            "option_a": shorten(question.option_a),
            "option_a_zh": shorten(question.option_a_zh),
            "option_b": shorten(question.option_b),
            "option_b_zh": shorten(question.option_b_zh),
            "option_c": shorten(question.option_c),
            "option_c_zh": shorten(question.option_c_zh),
            "option_d": shorten(question.option_d),
            "option_d_zh": shorten(question.option_d_zh),
            "explanation_zh": shorten(question.explanation_zh),
            "detailed_explanation_zh": shorten(question.detailed_explanation_zh),
        },
    }


def build_recommendation(summary: dict) -> str:
    total = summary["questions_scanned"] or 1
    high = summary["severity_counts"].get("high", 0)
    medium = summary["severity_counts"].get("medium", 0)
    untranslated = summary["reason_counts"].get("translation_same_as_source", 0)
    missing_detail = summary["reason_counts"].get("detailed_explanation_zh_missing", 0)
    bad_english = summary["reason_counts"].get("contains_excessive_english", 0) + summary["reason_counts"].get("detailed_explanation_zh_contains_excessive_english", 0)
    source_integrity = sum(
        summary["reason_counts"].get(code, 0)
        for code in (
            "extra_options_merged_into_abcd",
            "answer_key_conflicts_with_explanation_prefix",
            "multi_select_question_has_single_answer_key",
            "answer_key_invalid",
        )
    )

    if source_integrity:
        return "recommend_fix_source_integrity_before_translation"
    if high / total >= 0.20 or untranslated >= 100 or missing_detail >= 100 or bad_english >= 300:
        return "recommend_full_ai_overwrite"
    if high > 0 or medium / total >= 0.15:
        return "recommend_targeted_rerun_with_quality_rules"
    return "recommend_keep_current_data_and_only_fix_small_subset"


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit practice question translation quality and export a review report.")
    parser.add_argument("--bank", default="", help="Optional bank slug filter.")
    parser.add_argument("--report-path", default=str(DEFAULT_REPORT_PATH))
    parser.add_argument("--findings-path", default=str(DEFAULT_FINDINGS_PATH))
    parser.add_argument("--sample-limit", type=int, default=15, help="Max example questions per reason code in the summary.")
    args = parser.parse_args()

    init_db(DATABASE_URL)
    db = get_session()
    try:
        query = db.query(PracticeQuestion).join(QuestionBank).order_by(PracticeQuestion.question_number.asc())
        if args.bank:
            query = query.filter(QuestionBank.slug == args.bank)
        questions = query.all()
        findings: list[dict] = []
        reason_counter: Counter[str] = Counter()
        severity_counter: Counter[str] = Counter()
        reason_examples: dict[str, list[dict]] = defaultdict(list)

        for question in questions:
            reasons, meta = analyze_question(question)
            if not reasons:
                continue

            record = build_question_record(question, reasons, meta)
            findings.append(record)
            severity_counter.update([meta["severity"]])

            seen_codes: set[str] = set()
            for item in reasons:
                code = item["reason"]
                reason_counter.update([code])
                if code in seen_codes:
                    continue
                seen_codes.add(code)
                if len(reason_examples[code]) < args.sample_limit:
                    reason_examples[code].append(
                        {
                            "id": question.id,
                            "question_number": question.question_number,
                            "severity": meta["severity"],
                            "field": item["field"],
                            "detail": item["detail"],
                            "prompt": shorten(question.prompt),
                            "prompt_zh": shorten(question.prompt_zh),
                        }
                    )
    finally:
        db.close()

    summary = {
        "questions_scanned": len(questions),
        "flagged_questions": len(findings),
        "severity_counts": dict(severity_counter),
        "reason_counts": dict(reason_counter.most_common()),
    }
    summary["recommendation"] = build_recommendation(summary)

    report = {
        "summary": summary,
        "examples_by_reason": reason_examples,
    }

    report_path = Path(args.report_path)
    findings_path = Path(args.findings_path)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    findings_path.write_text(json.dumps(findings, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"report_path={report_path}")
    print(f"findings_path={findings_path}")


if __name__ == "__main__":
    main()
