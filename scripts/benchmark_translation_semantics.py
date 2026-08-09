from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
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
DEFAULT_MODEL = "gpt-5.6-terra"
DEFAULT_SAMPLE_SIZE = 20
DEFAULT_SEED = 20260720
PROMPT_VERSION = "semantic-translation-benchmark-2026-07-20.2"
FIELDS = ("prompt_zh", "option_a_zh", "option_b_zh", "option_c_zh", "option_d_zh", "explanation_zh")


def translation_schema() -> dict:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {field: {"type": "string"} for field in FIELDS},
        "required": list(FIELDS),
    }


def judge_schema() -> dict:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "winner": {"type": "string", "enum": ["version_a", "version_b", "tie", "both_problematic"]},
            "version_a_score": {"type": "integer", "minimum": 1, "maximum": 5},
            "version_b_score": {"type": "integer", "minimum": 1, "maximum": 5},
            "reason": {"type": "string"},
            "risks": {"type": "array", "items": {"type": "string"}, "maxItems": 6},
            "source_problem": {"type": "boolean"},
            "source_problem_reason": {"type": "string"},
        },
        "required": [
            "winner",
            "version_a_score",
            "version_b_score",
            "reason",
            "risks",
            "source_problem",
            "source_problem_reason",
        ],
    }


def source_payload(question: PracticeQuestion) -> dict[str, str]:
    return {
        "prompt": question.prompt,
        "option_a": question.option_a,
        "option_b": question.option_b,
        "option_c": question.option_c,
        "option_d": question.option_d,
        "answer_key": question.answer_key,
        "explanation": question.explanation,
    }


def current_payload(question: PracticeQuestion) -> dict[str, str]:
    return {field: clean_text(getattr(question, field, "")) for field in FIELDS}


def qa_failures(question: PracticeQuestion, translation: dict[str, str]) -> dict[str, list[str]]:
    source = source_payload(question)
    source_fields = {
        "prompt_zh": source["prompt"],
        "option_a_zh": source["option_a"],
        "option_b_zh": source["option_b"],
        "option_c_zh": source["option_c"],
        "option_d_zh": source["option_d"],
        "explanation_zh": source["explanation"],
    }
    return validate_question_translation(source_fields, translation)


def qa_warnings(translation: dict[str, str]) -> dict[str, list[str]]:
    return validate_question_translation_warnings(translation)


def response_usage(response) -> dict[str, int]:
    usage = getattr(response, "usage", None)
    return {
        "input_tokens": int(getattr(usage, "input_tokens", 0) or 0),
        "output_tokens": int(getattr(usage, "output_tokens", 0) or 0),
        "total_tokens": int(getattr(usage, "total_tokens", 0) or 0),
    }


def call_json(client: OpenAI, *, model: str, name: str, schema: dict, system: str, payload: dict, max_output_tokens: int):
    response = client.responses.create(
        model=model,
        reasoning={"effort": "none"},
        store=False,
        max_output_tokens=max_output_tokens,
        input=[
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ],
        text={
            "verbosity": "low",
            "format": {"type": "json_schema", "name": name, "schema": schema, "strict": True},
        },
    )
    return json.loads(response.output_text), response_usage(response), response.model


def translate_question(client: OpenAI, model: str, question: PracticeQuestion):
    source = source_payload(question)
    terminology = extract_approved_terminology(list(source.values()))
    system = (
        "You translate CISSP multiple-choice questions into natural Traditional Chinese used in Taiwan. "
        "Preserve every condition, negation, comparison, answer distinction, command, law, standard, acronym, "
        "brand, and proper noun. Use the supplied termbase modes exactly: preserve keeps English; command keeps "
        "the literal command; bilingual uses English plus Chinese; translate uses Chinese. Never delete unfamiliar "
        "English content. Never translate individual words inside an official English name. Do not add facts, "
        "teaching content, citations, or change the answer logic."
    )
    payload = {
        "task": "translate_semantically_without_explaining",
        "source": source,
        "approved_terminology": terminology,
        "requirements": [
            "Translate prompt and A-D options completely.",
            "Translate explanation only when the source explanation is non-empty.",
            "Use zh-TW wording and preserve database, network, legal, and product terminology.",
            "Omit source attributions, author names, page numbers, book titles, and Wikipedia labels from explanation_zh.",
            "Return an empty explanation_zh only when the source explanation is empty.",
        ],
    }
    result, usage, returned_model = call_json(
        client,
        model=model,
        name="cissp_translation_candidate",
        schema=translation_schema(),
        system=system,
        payload=payload,
        max_output_tokens=1800,
    )
    normalized = {field: normalize_zh_text(result.get(field, ""), field_name=field) for field in FIELDS}
    return normalized, usage, returned_model


def judge_translations(client: OpenAI, model: str, question: PracticeQuestion, current: dict, candidate: dict, seed: int):
    candidate_is_a = random.Random(seed + question.id).choice([True, False])
    version_a = candidate if candidate_is_a else current
    version_b = current if candidate_is_a else candidate
    system = (
        "You are a strict bilingual CISSP translation evaluator. Compare two anonymized zh-TW translations "
        "against the English source. Judge semantic fidelity first, then answer-logic preservation, CISSP and "
        "technical terminology, proper nouns, missing content, and natural Taiwan usage. Do not prefer a version "
        "because it is longer. Treat English commands, standards, laws, acronyms, and brands as valid when context "
        "requires them. Separately identify malformed source options, missing multi-select answer keys, OCR damage, "
        "or factually questionable source explanations."
    )
    payload = {
        "source": source_payload(question),
        "version_a": version_a,
        "version_b": version_b,
        "scoring": "1=meaning damaged, 3=usable with issues, 5=faithful and precise",
    }
    result, usage, returned_model = call_json(
        client,
        model=model,
        name="cissp_translation_blind_judge",
        schema=judge_schema(),
        system=system,
        payload=payload,
        max_output_tokens=700,
    )
    winner = result["winner"]
    if result["version_a_score"] == result["version_b_score"] and winner != "both_problematic":
        verdict = "equal"
    elif winner == "version_a":
        verdict = "candidate_better" if candidate_is_a else "current_better"
    elif winner == "version_b":
        verdict = "current_better" if candidate_is_a else "candidate_better"
    else:
        verdict = "equal" if winner == "tie" else "both_wrong"
    current_score = result["version_b_score"] if candidate_is_a else result["version_a_score"]
    candidate_score = result["version_a_score"] if candidate_is_a else result["version_b_score"]
    return {
        "verdict": verdict,
        "current_score": current_score,
        "candidate_score": candidate_score,
        "reason": result["reason"],
        "risks": result["risks"],
        "blind_order": "candidate_is_a" if candidate_is_a else "candidate_is_b",
        "source_problem": result["source_problem"],
        "source_problem_reason": result["source_problem_reason"],
    }, usage, returned_model


def add_usage(total: dict[str, int], item: dict[str, int]) -> None:
    for key in total:
        total[key] += item.get(key, 0)


def count_fields(question: PracticeQuestion) -> int:
    source = source_payload(question)
    return sum(bool(clean_text(source[key])) for key in ("prompt", "option_a", "option_b", "option_c", "option_d", "explanation"))


def issue_counter(rows: list[dict], key: str) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for row in rows:
        for issues in row.get(key, {}).values():
            counts.update(issues)
    return dict(counts.most_common())


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a 20-question GPT-5.6 translation and blind semantic benchmark.")
    parser.add_argument("--bank", default=DEFAULT_BANK_SLUG)
    parser.add_argument("--sample-size", type=int, default=DEFAULT_SAMPLE_SIZE)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--max-retries", type=int, default=2)
    parser.add_argument("--sleep-seconds", type=float, default=0.2)
    parser.add_argument("--report-path", default="")
    args = parser.parse_args()

    load_dotenv(ROOT / ".env")
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("OPENAI_API_KEY is missing.")
    if args.sample_size <= 0:
        raise SystemExit("sample-size must be positive")

    client = OpenAI(api_key=api_key)
    available_models = {item.id for item in client.models.list().data}
    if args.model not in available_models:
        raise SystemExit(f"Model is not available to this API key: {args.model}")

    init_db(DATABASE_URL)
    db = get_session()
    run = TranslationRun(
        run_type="semantic_benchmark",
        model=args.model,
        prompt_version=PROMPT_VERSION,
        termbase_version=termbase_version(),
        qa_validator_version=QA_VALIDATOR_VERSION,
        sample_seed=args.seed,
        sample_size=args.sample_size,
        status="running",
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    usage_total = {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}
    rows: list[dict] = []
    returned_models: set[str] = set()
    try:
        bank = db.query(QuestionBank).filter_by(slug=args.bank).one_or_none()
        if bank is None:
            raise RuntimeError(f"Question bank not found: {args.bank}")
        eligible = (
            db.query(PracticeQuestion)
            .filter(PracticeQuestion.bank_id == bank.id)
            .order_by(PracticeQuestion.question_number.asc())
            .all()
        )
        eligible = [item for item in eligible if all(clean_text(getattr(item, key)) for key in ("prompt", "option_a", "option_b", "option_c", "option_d"))]
        if len(eligible) < args.sample_size:
            raise RuntimeError(f"Only {len(eligible)} eligible questions are available")
        questions = random.Random(args.seed).sample(eligible, args.sample_size)
        questions.sort(key=lambda item: item.question_number)

        for index, question in enumerate(questions, 1):
            current = current_payload(question)
            current_failures = qa_failures(question, current)
            row = {
                "question_id": question.id,
                "question_number": question.question_number,
                "current_failures": current_failures,
                "current_warnings": qa_warnings(current),
                "candidate_failures": {},
                "candidate_warnings": {},
                "candidate_preview": {},
                "semantic_review": None,
                "error": "",
            }
            try:
                last_error: Exception | None = None
                for attempt in range(1, args.max_retries + 1):
                    try:
                        candidate, translation_usage, returned_model = translate_question(client, args.model, question)
                        add_usage(usage_total, translation_usage)
                        returned_models.add(returned_model)
                        candidate_failures = qa_failures(question, candidate)
                        semantic_review, judge_usage, returned_model = judge_translations(
                            client, args.model, question, current, candidate, args.seed
                        )
                        add_usage(usage_total, judge_usage)
                        returned_models.add(returned_model)
                        row.update(
                            candidate_failures=candidate_failures,
                            candidate_warnings=qa_warnings(candidate),
                            candidate_preview=candidate,
                            semantic_review=semantic_review,
                        )
                        snapshot = QuestionTranslationSnapshot(
                            run_id=run.id,
                            question_id=question.id,
                            source_json=json.dumps(source_payload(question), ensure_ascii=False),
                            current_json=json.dumps(current, ensure_ascii=False),
                            candidate_json=json.dumps(candidate, ensure_ascii=False),
                            qa_status="rule_passed" if not candidate_failures else "rule_failed",
                            qa_reasons=json.dumps(candidate_failures, ensure_ascii=False),
                            semantic_review_json=json.dumps(semantic_review, ensure_ascii=False),
                        )
                        db.add(snapshot)
                        db.commit()
                        break
                    except Exception as exc:
                        db.rollback()
                        last_error = exc
                        if attempt < args.max_retries:
                            time.sleep(args.sleep_seconds * attempt)
                else:
                    raise last_error or RuntimeError("Unknown API failure")
            except Exception as exc:
                row["error"] = f"{type(exc).__name__}: {exc}"
            rows.append(row)
            verdict = (row.get("semantic_review") or {}).get("verdict", "error")
            print(f"[{index}/{len(questions)}] Q{question.question_number} semantic={verdict}", flush=True)
            time.sleep(args.sleep_seconds)

        successful = [row for row in rows if not row["error"]]
        total_fields = sum(count_fields(question) for question in questions)
        current_failed_fields = sum(len(row["current_failures"]) for row in rows)
        candidate_failed_fields = sum(len(row["candidate_failures"]) for row in successful)
        candidate_failed_fields += sum(
            count_fields(question) for question, row in zip(questions, rows, strict=True) if row["error"]
        )
        semantic_counts = Counter((row.get("semantic_review") or {}).get("verdict", "error") for row in rows)
        report = {
            "schema_version": 2,
            "metric_label": "QA rule pass rate; not semantic accuracy",
            "bank_slug": args.bank,
            "sample_size": len(rows),
            "sample_seed": args.seed,
            "model": args.model,
            "returned_models": sorted(returned_models),
            "reasoning_effort": "none",
            "prompt_version": PROMPT_VERSION,
            "termbase_version": termbase_version(),
            "qa_validator_version": QA_VALIDATOR_VERSION,
            "question_pass": {
                "current": sum(not row["current_failures"] for row in rows),
                "candidate": sum(not row["candidate_failures"] for row in successful),
                "current_rate": round(sum(not row["current_failures"] for row in rows) / len(rows), 4),
                "candidate_rate": round(sum(not row["candidate_failures"] for row in successful) / len(rows), 4),
            },
            "field_pass": {
                "total_fields": total_fields,
                "current": total_fields - current_failed_fields,
                "candidate": total_fields - candidate_failed_fields,
                "current_rate": round((total_fields - current_failed_fields) / total_fields, 4),
                "candidate_rate": round((total_fields - candidate_failed_fields) / total_fields, 4),
            },
            "semantic_summary": dict(semantic_counts),
            "usage": usage_total,
            "issue_counts": {
                "current": issue_counter(rows, "current_failures"),
                "candidate": issue_counter(rows, "candidate_failures"),
            },
            "rows": rows,
        }
        report_path = Path(args.report_path) if args.report_path else ROOT / "data" / "sample_translation_eval_20_gpt56_terra_semantic_v2.json"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = report_path.with_suffix(report_path.suffix + ".tmp")
        temp_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        temp_path.replace(report_path)

        run.status = "completed" if len(successful) == len(rows) else "completed_with_errors"
        run.usage_json = json.dumps(usage_total)
        run.report_name = report_path.name
        run.completed_at = datetime.now(timezone.utc)
        db.commit()
        print(f"report={report_path}")
        print(f"semantic_summary={json.dumps(dict(semantic_counts), ensure_ascii=False)}")
        print(f"usage={json.dumps(usage_total)}")
    except Exception as exc:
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
