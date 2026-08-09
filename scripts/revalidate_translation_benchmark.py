from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import get_session, init_db
from app.models import PracticeQuestion
from app.translation import (
    QA_VALIDATOR_VERSION,
    clean_text,
    validate_question_translation,
    validate_question_translation_warnings,
)

DATABASE_URL = f"sqlite:///{ROOT / 'data' / 'cissp.db'}"
FIELDS = ("prompt_zh", "option_a_zh", "option_b_zh", "option_c_zh", "option_d_zh", "explanation_zh")
DIFFICULT_FIELDS = (
    "prompt_zh",
    "option_a_zh",
    "option_b_zh",
    "option_c_zh",
    "option_d_zh",
    "option_e_zh",
    "option_f_zh",
    "explanation_zh",
)


def source_fields(question: PracticeQuestion) -> dict[str, str]:
    return {
        "prompt_zh": question.prompt,
        "option_a_zh": question.option_a,
        "option_b_zh": question.option_b,
        "option_c_zh": question.option_c,
        "option_d_zh": question.option_d,
        "explanation_zh": question.explanation,
    }


def translation_fields(question: PracticeQuestion, fields: tuple[str, ...] = FIELDS) -> dict[str, str]:
    return {field: clean_text(getattr(question, field, "")) for field in fields}


def difficult_source_fields(row: dict) -> dict[str, str] | None:
    diagnosis = row.get("source_diagnosis") or {}
    normalized = diagnosis.get("normalized_source") or {}
    if not normalized:
        return None
    return {field: clean_text(normalized.get(field.removesuffix("_zh"), "")) for field in DIFFICULT_FIELDS}


def revalidate_release_gate(row: dict) -> None:
    diagnosis = row["source_diagnosis"]
    normalized = diagnosis["normalized_source"]
    review = row.get("semantic_review") or {}
    candidate = row.get("candidate_preview") or {}
    blockers: list[str] = []
    if diagnosis.get("status") == "unresolvable" or int(diagnosis.get("confidence", 0)) < 5:
        blockers.append("source_requires_human_review")
    if len(normalized.get("answer_keys") or []) != 1:
        blockers.append("app_schema_does_not_support_multiple_answers")
    if normalized.get("option_e") or normalized.get("option_f"):
        blockers.append("app_schema_does_not_support_options_e_f")
    if int(review.get("candidate_score", 0)) < 5 or review.get("candidate_issues"):
        blockers.append("semantic_score_below_5")
    if row.get("candidate_failures"):
        blockers.append("qa_rule_failed")
    for field in DIFFICULT_FIELDS:
        source_key = field.removesuffix("_zh")
        if clean_text(normalized.get(source_key, "")) and not clean_text(candidate.get(field, "")):
            blockers.append("missing_translation_field")
            break
    row["release_gate_passed"] = not blockers
    row["release_blockers"] = blockers


def issue_counts(rows: list[dict], key: str) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for row in rows:
        for issues in row.get(key, {}).values():
            counts.update(issues)
    return dict(counts.most_common())


def main() -> None:
    parser = argparse.ArgumentParser(description="Revalidate a translation benchmark without making API calls.")
    parser.add_argument("report_path")
    parser.add_argument("--output", default="")
    args = parser.parse_args()

    source_path = Path(args.report_path).resolve()
    report = json.loads(source_path.read_text(encoding="utf-8"))
    rows = report.get("rows", [])
    init_db(DATABASE_URL)
    db = get_session()
    try:
        questions = {
            item.id: item
            for item in db.query(PracticeQuestion).filter(
                PracticeQuestion.id.in_([int(row["question_id"]) for row in rows])
            )
        }
        total_fields = 0
        current_passed_fields = 0
        candidate_passed_fields = 0
        for row in rows:
            question = questions.get(int(row["question_id"]))
            if question is None:
                row["error"] = "question_missing_during_revalidation"
                continue
            source = difficult_source_fields(row) or source_fields(question)
            fields = DIFFICULT_FIELDS if row.get("source_diagnosis") else FIELDS
            current = translation_fields(question, fields)
            candidate = {field: clean_text((row.get("candidate_preview") or {}).get(field, "")) for field in fields}
            row["current_failures"] = validate_question_translation(source, current)
            row["candidate_failures"] = validate_question_translation(source, candidate)
            row["current_warnings"] = validate_question_translation_warnings(current)
            row["candidate_warnings"] = validate_question_translation_warnings(candidate)
            if row.get("source_diagnosis"):
                revalidate_release_gate(row)
            for field, source_text in source.items():
                if not clean_text(source_text):
                    continue
                total_fields += 1
                current_passed_fields += field not in row["current_failures"]
                candidate_passed_fields += field not in row["candidate_failures"]
    finally:
        db.close()

    sample_size = len(rows)
    current_questions = sum(not row.get("current_failures") for row in rows)
    candidate_questions = sum(not row.get("candidate_failures") and not row.get("error") for row in rows)
    report["source_report"] = source_path.name
    report["qa_validator_version"] = QA_VALIDATOR_VERSION
    report["metric_label"] = "QA rule pass rate; not semantic accuracy"
    report["question_pass"] = {
        "current": current_questions,
        "candidate": candidate_questions,
        "current_rate": round(current_questions / sample_size, 4) if sample_size else 0,
        "candidate_rate": round(candidate_questions / sample_size, 4) if sample_size else 0,
    }
    report["field_pass"] = {
        "total_fields": total_fields,
        "current": current_passed_fields,
        "candidate": candidate_passed_fields,
        "current_rate": round(current_passed_fields / total_fields, 4) if total_fields else 0,
        "candidate_rate": round(candidate_passed_fields / total_fields, 4) if total_fields else 0,
    }
    report["issue_counts"] = {
        "current": issue_counts(rows, "current_failures"),
        "candidate": issue_counts(rows, "candidate_failures"),
    }
    if any("release_gate_passed" in row for row in rows):
        report["release_gate"] = {
            "passed": sum(bool(row.get("release_gate_passed")) for row in rows),
            "blocked": sum(not row.get("release_gate_passed", False) for row in rows),
        }

    version_slug = QA_VALIDATOR_VERSION.replace(".", "-")
    output_path = Path(args.output).resolve() if args.output else source_path.with_name(f"{source_path.stem}_qa_{version_slug}.json")
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"output={output_path}")
    print(f"question_pass={json.dumps(report['question_pass'])}")
    print(f"field_pass={json.dumps(report['field_pass'])}")


if __name__ == "__main__":
    main()
