from __future__ import annotations

import argparse
import json
import os
import random
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import get_session, init_db
from app.models import PracticeQuestion, QuestionBank, QuestionTranslationSnapshot, TranslationRun
from app.translation import (
    QA_VALIDATOR_VERSION,
    clean_text,
    extract_approved_terminology,
    normalize_zh_text,
    termbase_version,
    validate_question_translation,
    validate_question_translation_warnings,
)

DATABASE_URL = f"sqlite:///{ROOT / 'data' / 'cissp.db'}"
DEFAULT_BANK_SLUG = "honghu-cissp-1400"
DEFAULT_QUESTION_NUMBERS = (710, 726, 983, 1155, 1408)
TRANSLATOR_MODEL = "gpt-5.6-terra"
JUDGE_MODEL = "gpt-5.6-sol"
PROMPT_VERSION = "difficult-terra-sol-2026-07-20.1"
SOURCE_FIELDS = ("prompt", "option_a", "option_b", "option_c", "option_d", "option_e", "option_f", "explanation")
TRANSLATION_FIELDS = tuple(f"{field}_zh" for field in SOURCE_FIELDS)


def object_schema(properties: dict, required: list[str]) -> dict:
    return {"type": "object", "additionalProperties": False, "properties": properties, "required": required}


def source_schema() -> dict:
    normalized_properties = {field: {"type": "string"} for field in SOURCE_FIELDS}
    normalized_properties["answer_keys"] = {
        "type": "array",
        "items": {"type": "string", "enum": ["A", "B", "C", "D", "E", "F"]},
        "minItems": 1,
        "maxItems": 6,
    }
    return object_schema(
        {
            "status": {"type": "string", "enum": ["valid", "repairable", "unresolvable"]},
            "confidence": {"type": "integer", "minimum": 1, "maximum": 5},
            "issues": {"type": "array", "items": {"type": "string"}, "maxItems": 12},
            "repair_notes": {"type": "string"},
            "normalized_source": object_schema(normalized_properties, [*SOURCE_FIELDS, "answer_keys"]),
        },
        ["status", "confidence", "issues", "repair_notes", "normalized_source"],
    )


def translation_schema() -> dict:
    return object_schema(
        {field: {"type": "string"} for field in TRANSLATION_FIELDS},
        list(TRANSLATION_FIELDS),
    )


def judge_schema() -> dict:
    field_list = {"type": "array", "items": {"type": "string", "enum": list(TRANSLATION_FIELDS)}}
    return object_schema(
        {
            "winner": {"type": "string", "enum": ["version_a", "version_b", "tie", "both_problematic"]},
            "version_a_score": {"type": "integer", "minimum": 1, "maximum": 5},
            "version_b_score": {"type": "integer", "minimum": 1, "maximum": 5},
            "version_a_issues": {"type": "array", "items": {"type": "string"}, "maxItems": 12},
            "version_b_issues": {"type": "array", "items": {"type": "string"}, "maxItems": 12},
            "version_a_fields_to_fix": field_list,
            "version_b_fields_to_fix": field_list,
            "reason": {"type": "string"},
        },
        [
            "winner",
            "version_a_score",
            "version_b_score",
            "version_a_issues",
            "version_b_issues",
            "version_a_fields_to_fix",
            "version_b_fields_to_fix",
            "reason",
        ],
    )


def original_source(question: PracticeQuestion) -> dict:
    return {
        "prompt": question.prompt,
        "option_a": question.option_a,
        "option_b": question.option_b,
        "option_c": question.option_c,
        "option_d": question.option_d,
        "option_e": "",
        "option_f": "",
        "answer_key": question.answer_key,
        "explanation": question.explanation,
    }


def current_translation(question: PracticeQuestion) -> dict:
    return {
        "prompt_zh": question.prompt_zh,
        "option_a_zh": question.option_a_zh,
        "option_b_zh": question.option_b_zh,
        "option_c_zh": question.option_c_zh,
        "option_d_zh": question.option_d_zh,
        "option_e_zh": "",
        "option_f_zh": "",
        "explanation_zh": question.explanation_zh,
    }


def usage_dict(response) -> dict[str, int]:
    usage = getattr(response, "usage", None)
    return {
        "input_tokens": int(getattr(usage, "input_tokens", 0) or 0),
        "output_tokens": int(getattr(usage, "output_tokens", 0) or 0),
        "total_tokens": int(getattr(usage, "total_tokens", 0) or 0),
    }


def add_usage(total: dict[str, int], item: dict[str, int]) -> None:
    for key in total:
        total[key] += item.get(key, 0)


def unique_in_order(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))


def write_json_atomic(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(path.suffix + ".tmp")
    temp_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    temp_path.replace(path)


def call_json(
    client: OpenAI,
    *,
    model: str,
    effort: str,
    name: str,
    schema: dict,
    system: str,
    payload: dict,
    max_output_tokens: int,
):
    total_usage = {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}
    for attempt in range(2):
        token_limit = max_output_tokens if attempt == 0 else max(max_output_tokens * 2, 4000)
        response = client.responses.create(
            model=model,
            reasoning={"effort": effort},
            store=False,
            max_output_tokens=token_limit,
            input=[
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
            text={
                "verbosity": "low",
                "format": {"type": "json_schema", "name": name, "schema": schema, "strict": True},
            },
        )
        add_usage(total_usage, usage_dict(response))
        try:
            return json.loads(response.output_text), total_usage, response.model
        except json.JSONDecodeError as exc:
            if attempt == 1:
                incomplete = getattr(response, "incomplete_details", None)
                raise RuntimeError(
                    f"{name} returned invalid JSON after retry; status={response.status}, "
                    f"incomplete_details={incomplete}"
                ) from exc
    raise AssertionError("unreachable")


def diagnose_source(client: OpenAI, question: PracticeQuestion):
    system = (
        "You audit OCR-imported CISSP multiple-choice source questions before translation. Separate obvious OCR or "
        "format damage from factual or answer-key uncertainty. Repair only high-confidence formatting, spelling, "
        "merged option, missing slash, and explicit answer-key/explanation alignment issues. Never invent a missing "
        "choice or silently resolve a disputed security fact. Use status unresolvable when a human must decide. "
        "Preserve intentionally incorrect distractor wording. Return a normalized A-F structure; unused E/F are empty."
    )
    result, usage, returned_model = call_json(
        client,
        model=JUDGE_MODEL,
        effort="low",
        name="cissp_source_diagnosis",
        schema=source_schema(),
        system=system,
        payload={"original_source": original_source(question)},
        max_output_tokens=1800,
    )
    result["normalized_source"]["answer_keys"] = unique_in_order(
        result["normalized_source"]["answer_keys"]
    )
    return result, usage, returned_model


def translate_source(client: OpenAI, normalized_source: dict):
    terminology = extract_approved_terminology([str(value) for value in normalized_source.values()])
    system = (
        "You translate a normalized CISSP question into precise Traditional Chinese used in Taiwan. Preserve every "
        "condition, negation, answer distinction, command, path, law, standard, acronym, brand, and proper noun. "
        "Follow termbase modes exactly. Never delete unfamiliar English or translate individual words inside an "
        "official English name. Do not add teaching content. Omit only source attribution, author, book, and page metadata."
    )
    result, usage, returned_model = call_json(
        client,
        model=TRANSLATOR_MODEL,
        effort="none",
        name="cissp_difficult_translation",
        schema=translation_schema(),
        system=system,
        payload={"normalized_source": normalized_source, "approved_terminology": terminology},
        max_output_tokens=2200,
    )
    return {
        field: normalize_zh_text(result.get(field, ""), field_name=field) for field in TRANSLATION_FIELDS
    }, usage, returned_model


def judge_pair(client: OpenAI, normalized_source: dict, current: dict, candidate: dict, seed: int):
    candidate_is_a = random.Random(seed).choice([True, False])
    version_a = candidate if candidate_is_a else current
    version_b = current if candidate_is_a else candidate
    system = (
        "You are a strict bilingual CISSP translation reviewer. Compare anonymized versions against the normalized "
        "English source. A 5 requires complete semantic fidelity, unchanged answer logic, correct CISSP terminology, "
        "natural Taiwan Traditional Chinese, no missing content, and no invented facts. Do not penalize omission of "
        "source attribution, author, book, or page metadata. English commands, paths, standards, laws, acronyms, and "
        "brands are valid when required. Identify exact fields needing repair."
    )
    raw, usage, returned_model = call_json(
        client,
        model=JUDGE_MODEL,
        effort="low",
        name="cissp_difficult_translation_judge",
        schema=judge_schema(),
        system=system,
        payload={"normalized_source": normalized_source, "version_a": version_a, "version_b": version_b},
        max_output_tokens=1500,
    )
    candidate_prefix = "version_a" if candidate_is_a else "version_b"
    current_prefix = "version_b" if candidate_is_a else "version_a"
    winner = raw["winner"]
    if raw["version_a_score"] == raw["version_b_score"] and winner != "both_problematic":
        verdict = "equal"
    elif winner == candidate_prefix:
        verdict = "candidate_better"
    elif winner == current_prefix:
        verdict = "current_better"
    else:
        verdict = "both_wrong"
    return {
        "verdict": verdict,
        "current_score": raw[f"{current_prefix}_score"],
        "candidate_score": raw[f"{candidate_prefix}_score"],
        "current_issues": raw[f"{current_prefix}_issues"],
        "candidate_issues": raw[f"{candidate_prefix}_issues"],
        "candidate_fields_to_fix": unique_in_order(raw[f"{candidate_prefix}_fields_to_fix"]),
        "reason": raw["reason"],
        "blind_order": "candidate_is_a" if candidate_is_a else "candidate_is_b",
    }, usage, returned_model


def repair_candidate(client: OpenAI, normalized_source: dict, candidate: dict, review: dict):
    system = (
        "Repair only the translation defects identified by an independent reviewer. Preserve already-correct fields "
        "exactly. Do not change the normalized source, answer keys, commands, paths, acronyms, brands, or standards. "
        "Do not add explanations or facts absent from the source. Return every translation field."
    )
    result, usage, returned_model = call_json(
        client,
        model=TRANSLATOR_MODEL,
        effort="none",
        name="cissp_difficult_translation_repair",
        schema=translation_schema(),
        system=system,
        payload={
            "normalized_source": normalized_source,
            "current_candidate": candidate,
            "fields_to_fix": review["candidate_fields_to_fix"],
            "reviewer_issues": review["candidate_issues"],
        },
        max_output_tokens=2200,
    )
    return {
        field: normalize_zh_text(result.get(field, ""), field_name=field) for field in TRANSLATION_FIELDS
    }, usage, returned_model


def qa_result(normalized_source: dict, translation: dict):
    source = {f"{field}_zh": normalized_source.get(field, "") for field in SOURCE_FIELDS}
    failures = validate_question_translation(source, translation)
    warnings = validate_question_translation_warnings(translation)
    return failures, warnings


def release_gate(diagnosis: dict, normalized_source: dict, translation: dict, review: dict, failures: dict) -> tuple[bool, list[str]]:
    blockers: list[str] = []
    if diagnosis["status"] == "unresolvable" or diagnosis["confidence"] < 5:
        blockers.append("source_requires_human_review")
    if len(normalized_source["answer_keys"]) != 1:
        blockers.append("app_schema_does_not_support_multiple_answers")
    if normalized_source.get("option_e") or normalized_source.get("option_f"):
        blockers.append("app_schema_does_not_support_options_e_f")
    if review["candidate_score"] < 5 or review["candidate_issues"]:
        blockers.append("semantic_score_below_5")
    if failures:
        blockers.append("qa_rule_failed")
    if any(not clean_text(translation.get(f"{field}_zh", "")) for field in SOURCE_FIELDS if clean_text(normalized_source.get(field, ""))):
        blockers.append("missing_translation_field")
    return not blockers, blockers


def count_fields(normalized_source: dict) -> int:
    return sum(bool(clean_text(normalized_source.get(field, ""))) for field in SOURCE_FIELDS)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Terra translation, Sol source audit/judging, and targeted repair.")
    parser.add_argument("--bank", default=DEFAULT_BANK_SLUG)
    parser.add_argument("--questions", default=",".join(str(item) for item in DEFAULT_QUESTION_NUMBERS))
    parser.add_argument("--report-path", default=str(ROOT / "data" / "sample_translation_eval_difficult_5_terra_sol.json"))
    args = parser.parse_args()
    question_numbers = sorted({int(value.strip()) for value in args.questions.split(",") if value.strip()})
    report_path = Path(args.report_path).resolve()
    partial_path = report_path.with_suffix(report_path.suffix + ".partial.json")

    load_dotenv(ROOT / ".env")
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("OPENAI_API_KEY is missing.")
    client = OpenAI(api_key=api_key, timeout=180.0, max_retries=2)
    available = {item.id for item in client.models.list().data}
    for model in (TRANSLATOR_MODEL, JUDGE_MODEL):
        if model not in available:
            raise SystemExit(f"Model unavailable: {model}")

    init_db(DATABASE_URL)
    db = get_session()
    run = TranslationRun(
        run_type="difficult_semantic_benchmark",
        model=f"{TRANSLATOR_MODEL}+{JUDGE_MODEL}",
        prompt_version=PROMPT_VERSION,
        termbase_version=termbase_version(),
        qa_validator_version=QA_VALIDATOR_VERSION,
        sample_size=len(question_numbers),
        status="running",
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    total_usage = {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}
    rows: list[dict] = []
    returned_models: set[str] = set()
    try:
        bank = db.query(QuestionBank).filter_by(slug=args.bank).one_or_none()
        if bank is None:
            raise RuntimeError(f"Question bank not found: {args.bank}")
        questions = (
            db.query(PracticeQuestion)
            .filter(PracticeQuestion.bank_id == bank.id, PracticeQuestion.question_number.in_(question_numbers))
            .order_by(PracticeQuestion.question_number)
            .all()
        )
        found = {item.question_number for item in questions}
        if found != set(question_numbers):
            raise RuntimeError(f"Missing questions: {sorted(set(question_numbers) - found)}")

        for index, question in enumerate(questions, 1):
            original = original_source(question)
            current = current_translation(question)
            diagnosis, usage, returned = diagnose_source(client, question)
            add_usage(total_usage, usage)
            returned_models.add(returned)
            normalized = diagnosis["normalized_source"]

            first_candidate, usage, returned = translate_source(client, normalized)
            add_usage(total_usage, usage)
            returned_models.add(returned)
            first_review, usage, returned = judge_pair(
                client, normalized, current, first_candidate, seed=question.id + 20260720
            )
            add_usage(total_usage, usage)
            returned_models.add(returned)

            final_candidate = first_candidate
            final_review = first_review
            repair_applied = False
            if first_review["candidate_score"] < 5 or first_review["candidate_issues"]:
                repair_applied = True
                final_candidate, usage, returned = repair_candidate(
                    client, normalized, first_candidate, first_review
                )
                add_usage(total_usage, usage)
                returned_models.add(returned)
                final_review, usage, returned = judge_pair(
                    client, normalized, current, final_candidate, seed=question.id + 20260721
                )
                add_usage(total_usage, usage)
                returned_models.add(returned)

            current_failures, current_warnings = qa_result(normalized, current)
            candidate_failures, candidate_warnings = qa_result(normalized, final_candidate)
            released, blockers = release_gate(
                diagnosis, normalized, final_candidate, final_review, candidate_failures
            )
            row = {
                "question_id": question.id,
                "question_number": question.question_number,
                "source_diagnosis": diagnosis,
                "first_candidate_preview": first_candidate,
                "candidate_preview": final_candidate,
                "first_semantic_review": first_review,
                "semantic_review": final_review,
                "repair_applied": repair_applied,
                "release_gate_passed": released,
                "release_blockers": blockers,
                "current_failures": current_failures,
                "candidate_failures": candidate_failures,
                "current_warnings": current_warnings,
                "candidate_warnings": candidate_warnings,
                "error": "",
            }
            rows.append(row)
            db.add(
                QuestionTranslationSnapshot(
                    run_id=run.id,
                    question_id=question.id,
                    source_json=json.dumps({"original": original, "normalized": normalized}, ensure_ascii=False),
                    current_json=json.dumps(current, ensure_ascii=False),
                    candidate_json=json.dumps(final_candidate, ensure_ascii=False),
                    qa_status="rule_passed" if not candidate_failures else "rule_failed",
                    qa_reasons=json.dumps(candidate_failures, ensure_ascii=False),
                    semantic_review_json=json.dumps(final_review, ensure_ascii=False),
                )
            )
            db.commit()
            write_json_atomic(
                partial_path,
                {
                    "schema_version": 3,
                    "status": "running",
                    "bank_slug": args.bank,
                    "question_numbers": question_numbers,
                    "translator_model": TRANSLATOR_MODEL,
                    "judge_model": JUDGE_MODEL,
                    "usage": total_usage,
                    "rows": rows,
                },
            )
            print(
                f"[{index}/{len(questions)}] Q{question.question_number} source={diagnosis['status']} "
                f"score={first_review['candidate_score']}->{final_review['candidate_score']} release={released}",
                flush=True,
            )

        total_fields = sum(count_fields(row["source_diagnosis"]["normalized_source"]) for row in rows)
        current_failed_fields = sum(len(row["current_failures"]) for row in rows)
        candidate_failed_fields = sum(len(row["candidate_failures"]) for row in rows)
        semantic_counts = Counter(row["semantic_review"]["verdict"] for row in rows)
        report = {
            "schema_version": 3,
            "metric_label": "QA rule pass rate and AI semantic review; not human accuracy",
            "bank_slug": args.bank,
            "sample_size": len(rows),
            "question_numbers": question_numbers,
            "translator_model": TRANSLATOR_MODEL,
            "judge_model": JUDGE_MODEL,
            "returned_models": sorted(returned_models),
            "prompt_version": PROMPT_VERSION,
            "termbase_version": termbase_version(),
            "qa_validator_version": QA_VALIDATOR_VERSION,
            "question_pass": {
                "current": sum(not row["current_failures"] for row in rows),
                "candidate": sum(not row["candidate_failures"] for row in rows),
                "current_rate": round(sum(not row["current_failures"] for row in rows) / len(rows), 4),
                "candidate_rate": round(sum(not row["candidate_failures"] for row in rows) / len(rows), 4),
            },
            "field_pass": {
                "total_fields": total_fields,
                "current": total_fields - current_failed_fields,
                "candidate": total_fields - candidate_failed_fields,
                "current_rate": round((total_fields - current_failed_fields) / total_fields, 4),
                "candidate_rate": round((total_fields - candidate_failed_fields) / total_fields, 4),
            },
            "semantic_summary": dict(semantic_counts),
            "release_gate": {
                "passed": sum(row["release_gate_passed"] for row in rows),
                "blocked": sum(not row["release_gate_passed"] for row in rows),
            },
            "usage": total_usage,
            "issue_counts": {
                "current": dict(Counter(issue for row in rows for issues in row["current_failures"].values() for issue in issues)),
                "candidate": dict(Counter(issue for row in rows for issues in row["candidate_failures"].values() for issue in issues)),
            },
            "rows": rows,
        }
        write_json_atomic(report_path, report)
        partial_path.unlink(missing_ok=True)
        run.status = "completed"
        run.usage_json = json.dumps(total_usage)
        run.report_name = report_path.name
        run.completed_at = datetime.now(timezone.utc)
        db.commit()
        print(f"report={report_path}")
        print(f"semantic_summary={json.dumps(dict(semantic_counts), ensure_ascii=False)}")
        print(f"release_gate={json.dumps(report['release_gate'])}")
        print(f"usage={json.dumps(total_usage)}")
    except BaseException as exc:
        db.rollback()
        run.status = "failed"
        run.error_summary = f"{type(exc).__name__}: {exc}"[:2000]
        run.completed_at = datetime.now(timezone.utc)
        db.commit()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
