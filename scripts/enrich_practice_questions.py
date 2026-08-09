from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.backup import backup_sqlite_database
from app.db import get_session, init_db
from app.models import PracticeQuestion, QuestionBank, QuestionTranslationSnapshot, TranslationRun
from app.translation import (
    QA_VALIDATOR_VERSION,
    clean_text,
    extract_approved_terminology,
    normalize_zh_text,
    termbase_version,
    validate_question_translation,
)

DATABASE_URL = f"sqlite:///{ROOT / 'data' / 'cissp.db'}"
DEFAULT_BANK_SLUG = "honghu-cissp-1400"
MODEL_DEFAULT = "gpt-5-mini"
PROMPT_VERSION = "question-enrichment-2026-07-20.1"
DEFAULT_PROGRESS_PATH = ROOT / "data" / "practice_question_enrichment_progress.json"
DEFAULT_USAGE_LOG_PATH = ROOT / "data" / "practice_question_enrichment_usage.jsonl"
MODEL_PRICING_PER_MTOK = {
    "gpt-5.4": {"input_usd": 2.50, "output_usd": 15.00},
    "gpt-5.4-mini": {"input_usd": 0.75, "output_usd": 4.50},
    "gpt-5.4-nano": {"input_usd": 0.20, "output_usd": 1.25},
    "gpt-5": {"input_usd": 1.25, "output_usd": 10.00},
    "gpt-5-mini": {"input_usd": 0.25, "output_usd": 2.00},
}
ENRICHMENT_FIELDS = (
    "prompt_zh",
    "option_a_zh",
    "option_b_zh",
    "option_c_zh",
    "option_d_zh",
    "explanation_zh",
    "detailed_explanation",
    "detailed_explanation_zh",
    "option_a_explanation",
    "option_b_explanation",
    "option_c_explanation",
    "option_d_explanation",
    "option_a_explanation_zh",
    "option_b_explanation_zh",
    "option_c_explanation_zh",
    "option_d_explanation_zh",
)


def has_complete_source(question: PracticeQuestion) -> bool:
    required_source_fields = [
        question.prompt,
        question.option_a,
        question.option_b,
        question.option_c,
        question.option_d,
    ]
    return all((value or "").strip() for value in required_source_fields)


def load_progress(progress_path: Path) -> dict:
    if not progress_path.exists():
        return {"processed_ids": [], "failed": []}
    return json.loads(progress_path.read_text(encoding="utf-8"))


def save_progress(progress: dict, progress_path: Path) -> None:
    progress_path.write_text(json.dumps(progress, ensure_ascii=False, indent=2), encoding="utf-8")


def ensure_usage_tracking(progress: dict, processed_ids: set[int]) -> dict:
    usage = progress.get("usage")
    if isinstance(usage, dict):
        usage.setdefault("tracked_question_ids", [])
        usage.setdefault("tracked_requests", 0)
        usage.setdefault("input_tokens", 0)
        usage.setdefault("output_tokens", 0)
        usage.setdefault("total_tokens", 0)
        usage.setdefault("tracking_started_at", datetime.now(timezone.utc).isoformat())
        usage.setdefault("tracking_started_after_processed_count", len(processed_ids))
        usage.setdefault("tracking_note", "Token tracking only includes requests made after tracking was enabled.")
    else:
        usage = {
            "tracked_question_ids": [],
            "tracked_requests": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "tracking_started_at": datetime.now(timezone.utc).isoformat(),
            "tracking_started_after_processed_count": len(processed_ids),
            "tracking_note": "Token tracking only includes requests made after tracking was enabled.",
        }
    progress["usage"] = usage
    return usage


def append_usage_log(entry: dict, usage_log_path: Path) -> None:
    with usage_log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


def build_usage_snapshot(*, usage_totals: dict, run_total_questions: int) -> dict:
    tracked_requests = max(int(usage_totals.get("tracked_requests", 0)), 0)
    input_tokens = int(usage_totals.get("input_tokens", 0))
    output_tokens = int(usage_totals.get("output_tokens", 0))
    remaining_questions = max(run_total_questions - tracked_requests, 0)

    avg_input_tokens = (input_tokens / tracked_requests) if tracked_requests else 0.0
    avg_output_tokens = (output_tokens / tracked_requests) if tracked_requests else 0.0
    projected_final_input_tokens = round(input_tokens + (avg_input_tokens * remaining_questions))
    projected_final_output_tokens = round(output_tokens + (avg_output_tokens * remaining_questions))

    return {
        "run_total_questions": run_total_questions,
        "tracked_requests": tracked_requests,
        "remaining_questions": remaining_questions,
        "avg_input_tokens": round(avg_input_tokens, 2),
        "avg_output_tokens": round(avg_output_tokens, 2),
        "projected_final_input_tokens": projected_final_input_tokens,
        "projected_final_output_tokens": projected_final_output_tokens,
    }


def build_cost_snapshot(*, model: str, usage_summary: dict) -> dict | None:
    pricing = MODEL_PRICING_PER_MTOK.get(model)
    if not pricing:
        return None

    projected_input_tokens = int(usage_summary["projected_final_input_tokens"])
    projected_output_tokens = int(usage_summary["projected_final_output_tokens"])
    input_cost_usd = (projected_input_tokens / 1_000_000) * pricing["input_usd"]
    output_cost_usd = (projected_output_tokens / 1_000_000) * pricing["output_usd"]

    return {
        "model": model,
        "input_usd_per_mtok": pricing["input_usd"],
        "output_usd_per_mtok": pricing["output_usd"],
        "projected_final_input_cost_usd": round(input_cost_usd, 4),
        "projected_final_output_cost_usd": round(output_cost_usd, 4),
        "projected_final_total_cost_usd": round(input_cost_usd + output_cost_usd, 4),
    }


def build_schema() -> dict:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "prompt_zh": {"type": "string"},
            "option_a_zh": {"type": "string"},
            "option_b_zh": {"type": "string"},
            "option_c_zh": {"type": "string"},
            "option_d_zh": {"type": "string"},
            "explanation_zh": {"type": "string"},
            "detailed_explanation": {"type": "string"},
            "detailed_explanation_zh": {"type": "string"},
            "option_a_explanation": {"type": "string"},
            "option_b_explanation": {"type": "string"},
            "option_c_explanation": {"type": "string"},
            "option_d_explanation": {"type": "string"},
            "option_a_explanation_zh": {"type": "string"},
            "option_b_explanation_zh": {"type": "string"},
            "option_c_explanation_zh": {"type": "string"},
            "option_d_explanation_zh": {"type": "string"},
            "notes": {"type": "string"},
        },
        "required": [
            "prompt_zh",
            "option_a_zh",
            "option_b_zh",
            "option_c_zh",
            "option_d_zh",
            "explanation_zh",
            "detailed_explanation",
            "detailed_explanation_zh",
            "option_a_explanation",
            "option_b_explanation",
            "option_c_explanation",
            "option_d_explanation",
            "option_a_explanation_zh",
            "option_b_explanation_zh",
            "option_c_explanation_zh",
            "option_d_explanation_zh",
            "notes",
        ],
    }


def should_process(question: PracticeQuestion, overwrite: bool) -> bool:
    if not has_complete_source(question):
        return False

    if overwrite:
        return True

    required_fields = [
        question.prompt_zh,
        question.option_a_zh,
        question.option_b_zh,
        question.option_c_zh,
        question.option_d_zh,
        question.explanation_zh,
        question.detailed_explanation,
        question.detailed_explanation_zh,
        question.option_a_explanation,
        question.option_b_explanation,
        question.option_c_explanation,
        question.option_d_explanation,
        question.option_a_explanation_zh,
        question.option_b_explanation_zh,
        question.option_c_explanation_zh,
        question.option_d_explanation_zh,
    ]
    return not all((value or "").strip() for value in required_fields)


def normalize_text(value: str) -> str:
    return " ".join((value or "").replace("\r", " ").split())


def call_model(client: OpenAI, *, model: str, question: PracticeQuestion) -> tuple[dict, dict]:
    source_texts = [
        question.prompt,
        question.option_a,
        question.option_b,
        question.option_c,
        question.option_d,
        question.explanation,
    ]
    approved_terminology = extract_approved_terminology(source_texts)
    system_prompt = (
        "You are a CISSP instructor and professional Traditional Chinese translator. "
        "Use approved terminology exactly when provided. "
        "For each multiple-choice cybersecurity question, do three jobs: "
        "1) translate the prompt and each option into natural Traditional Chinese used in Taiwan; "
        "2) polish or rewrite the short Chinese explanation if needed; "
        "3) write a detailed, student-friendly explanation in English and Traditional Chinese. "
        "The detailed explanation must explain why the correct answer is right and why the other options are weaker or wrong. "
        "4) write a concise, option-by-option explanation in English and Traditional Chinese for A, B, C, and D. "
        "Preserve technical meaning, acronyms, standard names, and key English terms when helpful. "
        "For prompt_zh and option_*_zh, avoid long English phrases and translate common terms directly into Chinese. "
        "For explanation_zh fields, do not include citations, book names, or long English quotes. "
        "Do not invent facts that are not supported by the question context and standard CISSP reasoning. "
        "Return only valid JSON matching the schema."
    )
    user_payload = {
        "task": "Translate and enrich this CISSP practice question for permanent database storage.",
        "question": {
            "question_number": question.question_number,
            "prompt": question.prompt,
            "options": {
                "A": question.option_a,
                "B": question.option_b,
                "C": question.option_c,
                "D": question.option_d,
            },
            "answer_key": question.answer_key,
            "existing_explanation": question.explanation,
            "approved_terminology": approved_terminology,
            "existing_translations": {
                "prompt_zh": question.prompt_zh,
                "option_a_zh": question.option_a_zh,
                "option_b_zh": question.option_b_zh,
                "option_c_zh": question.option_c_zh,
                "option_d_zh": question.option_d_zh,
                "explanation_zh": question.explanation_zh,
                "detailed_explanation": question.detailed_explanation,
                "detailed_explanation_zh": question.detailed_explanation_zh,
                "option_a_explanation": question.option_a_explanation,
                "option_b_explanation": question.option_b_explanation,
                "option_c_explanation": question.option_c_explanation,
                "option_d_explanation": question.option_d_explanation,
                "option_a_explanation_zh": question.option_a_explanation_zh,
                "option_b_explanation_zh": question.option_b_explanation_zh,
                "option_c_explanation_zh": question.option_c_explanation_zh,
                "option_d_explanation_zh": question.option_d_explanation_zh,
            },
        },
        "instructions": [
            "Use concise but natural Traditional Chinese.",
            "Keep the answer key unchanged.",
            "Keep option labels A, B, C, and D unchanged.",
            "Translate common English terms directly into Chinese instead of keeping them in parentheses.",
            "The detailed explanations should be educational and directly usable in the app.",
            "For each option explanation, explicitly state why that option is correct or incorrect.",
            "Keep each option explanation brief but specific; one short paragraph per option is enough.",
            "If the existing short explanation is weak, rewrite it in clearer language.",
            "If the question appears ambiguous, mention that concern briefly in notes.",
        ],
    }

    request_options = dict(
        model=model,
        input=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
        ],
        text={
            "format": {
                "type": "json_schema",
                "name": "practice_question_enrichment",
                "schema": build_schema(),
                "strict": True,
            }
        },
    )
    if model.startswith("gpt-5.6"):
        request_options["reasoning"] = {"effort": "none"}
    response = client.responses.create(**request_options)
    usage = {
        "input_tokens": getattr(response.usage, "input_tokens", 0) if getattr(response, "usage", None) else 0,
        "output_tokens": getattr(response.usage, "output_tokens", 0) if getattr(response, "usage", None) else 0,
        "total_tokens": getattr(response.usage, "total_tokens", 0) if getattr(response, "usage", None) else 0,
    }
    return json.loads(response.output_text), usage


def repair_failed_fields(client: OpenAI, *, model: str, question: PracticeQuestion, candidate: dict, failures: dict[str, list[str]]) -> dict:
    field_names = sorted(failures.keys())
    system_prompt = (
        "You are revising Traditional Chinese CISSP translations. "
        "Fix only the requested Chinese fields. "
        "Translate unnecessary English fragments, citations, and long parenthetical English without deleting meaning. "
        "Preserve approved acronyms and exact meaning. "
        "Never remove an unknown proper noun merely because it is not in the termbase. "
        "Return only valid JSON."
    )
    user_payload = {
        "task": "repair_failed_enrichment_translation_fields",
        "source": {
            "prompt": question.prompt,
            "option_a": question.option_a,
            "option_b": question.option_b,
            "option_c": question.option_c,
            "option_d": question.option_d,
            "explanation": question.explanation,
        },
        "current_translation": candidate,
        "fields_to_fix": field_names,
        "failure_reasons": failures,
        "approved_terminology": extract_approved_terminology(
            [question.prompt, question.option_a, question.option_b, question.option_c, question.option_d, question.explanation]
        ),
        "rules": [
            "For prompt_zh and option_*_zh, output almost entirely Traditional Chinese.",
            "For explanation_zh, do not keep book references or long English quotes.",
            "Preserve meaning exactly.",
        ],
    }
    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {field_name: {"type": "string"} for field_name in field_names},
        "required": field_names,
    }
    request_options = dict(
        model=model,
        input=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
        ],
        text={
            "format": {
                "type": "json_schema",
                "name": "practice_question_enrichment_translation_repair",
                "schema": schema,
                "strict": True,
            }
        },
    )
    if model.startswith("gpt-5.6"):
        request_options["reasoning"] = {"effort": "none"}
    response = client.responses.create(**request_options)
    repaired = json.loads(response.output_text)
    merged = dict(candidate)
    merged.update(repaired)
    return merged


def validate_result(question: PracticeQuestion, result: dict) -> dict[str, list[str]]:
    source_fields = {
        "prompt_zh": question.prompt,
        "option_a_zh": question.option_a,
        "option_b_zh": question.option_b,
        "option_c_zh": question.option_c,
        "option_d_zh": question.option_d,
        "explanation_zh": question.explanation,
    }
    translated_fields = {
        field_name: normalize_zh_text(result.get(field_name, ""), field_name=field_name)
        for field_name in source_fields
    }
    return validate_question_translation(source_fields, translated_fields)


def apply_result(question: PracticeQuestion, result: dict, overwrite: bool, model: str, run_id: int) -> None:
    for field_name in ENRICHMENT_FIELDS:
        if field_name.endswith("_zh"):
            new_value = normalize_zh_text(result.get(field_name, ""), field_name=field_name)
        else:
            new_value = normalize_text(result.get(field_name, ""))
        if not new_value:
            continue
        current_value = getattr(question, field_name, "")
        if overwrite or not normalize_text(current_value):
            setattr(question, field_name, new_value)

    notes = normalize_text(result.get("notes", ""))
    if notes:
        marker = f"AI enrichment: {notes}"
        if overwrite or marker not in (question.review_notes or ""):
            question.review_notes = marker if not question.review_notes else f"{question.review_notes}\n{marker}"

    question.ai_enriched_at = datetime.now(timezone.utc)
    question.translation_status = "candidate_applied"
    question.translation_model = model
    question.translation_prompt_version = PROMPT_VERSION
    question.termbase_version = termbase_version()
    question.qa_validator_version = QA_VALIDATOR_VERSION
    question.qa_status = "rule_passed"
    question.qa_reasons = "{}"
    question.translation_run_id = run_id


def main() -> None:
    parser = argparse.ArgumentParser(description="Translate and enrich practice questions with detailed explanations.")
    parser.add_argument("--bank", default=DEFAULT_BANK_SLUG)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--model")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--progress-path", default=str(DEFAULT_PROGRESS_PATH))
    parser.add_argument("--usage-log-path", default=str(DEFAULT_USAGE_LOG_PATH))
    parser.add_argument("--max-retries", type=int, default=3)
    parser.add_argument("--sleep-seconds", type=float, default=0.3)
    parser.add_argument("--no-backup", action="store_true")
    args = parser.parse_args()

    load_dotenv()
    if not args.model:
        args.model = os.getenv("OPENAI_MODEL", MODEL_DEFAULT)
    progress_path = Path(args.progress_path)
    usage_log_path = Path(args.usage_log_path)
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("OPENAI_API_KEY is missing. Set it in .env or the environment before running.")

    client = OpenAI(api_key=api_key)
    if not args.no_backup:
        backup_path = backup_sqlite_database(DATABASE_URL, ROOT / "data" / "backups")
        if backup_path:
            print(f"backup={backup_path}", flush=True)
    init_db(DATABASE_URL)
    db = get_session()
    run: TranslationRun | None = None
    run_failures = 0
    progress = load_progress(progress_path)
    processed_ids = set(progress.get("processed_ids", []))
    failed = progress.get("failed", [])
    usage_totals = ensure_usage_tracking(progress, processed_ids)
    tracked_question_ids = set(usage_totals.get("tracked_question_ids", []))

    try:
        bank = db.query(QuestionBank).filter_by(slug=args.bank).one_or_none()
        if bank is None:
            raise SystemExit(f"Question bank not found: {args.bank}")

        run = TranslationRun(
            run_type="enrichment_apply",
            model=args.model,
            prompt_version=PROMPT_VERSION,
            termbase_version=termbase_version(),
            qa_validator_version=QA_VALIDATOR_VERSION,
            sample_size=args.limit,
            status="running",
            report_name=progress_path.name,
        )
        db.add(run)
        db.commit()
        db.refresh(run)

        query = db.query(PracticeQuestion).filter_by(bank_id=bank.id).order_by(PracticeQuestion.question_number.asc())
        if args.limit > 0:
            query = query.limit(args.limit)
        questions = [item for item in query.all() if should_process(item, args.overwrite)]
        if args.resume:
            questions = [item for item in questions if item.id not in processed_ids]
        run_total_questions = len(questions)
        usage_totals["run_total_questions"] = run_total_questions
        usage_totals["current_run_model"] = args.model
        usage_totals["current_run_started_at"] = datetime.now(timezone.utc).isoformat()
        usage_totals["current_run_note"] = "IN and OUT are rolling averages per tracked request. IN_FIN and OUT_FIN are projected final input/output totals for this resumed run."
        usage_totals["summary"] = build_usage_snapshot(usage_totals=usage_totals, run_total_questions=run_total_questions)
        usage_totals["cost_summary"] = build_cost_snapshot(model=args.model, usage_summary=usage_totals["summary"])
        save_progress(progress, progress_path)

        print(f"model={args.model}", flush=True)
        print(f"bank={bank.slug}", flush=True)
        print(f"questions_to_process={run_total_questions}", flush=True)
        print(f"progress_path={progress_path}", flush=True)
        print(f"usage_log_path={usage_log_path}", flush=True)
        print(
            "tracked_usage_so_far="
            f"in:{usage_totals['input_tokens']} "
            f"out:{usage_totals['output_tokens']} "
            f"total:{usage_totals['total_tokens']} "
            f"requests:{usage_totals['tracked_requests']}",
            flush=True,
        )
        print(
            "usage_projection="
            f"IN={usage_totals['summary']['avg_input_tokens']} "
            f"OUT={usage_totals['summary']['avg_output_tokens']} "
            f"IN_FIN={usage_totals['summary']['projected_final_input_tokens']} "
            f"OUT_FIN={usage_totals['summary']['projected_final_output_tokens']}",
            flush=True,
        )
        if usage_totals["cost_summary"]:
            print(
                "usd_projection="
                f"USD_IN_FIN={usage_totals['cost_summary']['projected_final_input_cost_usd']:.4f} "
                f"USD_OUT_FIN={usage_totals['cost_summary']['projected_final_output_cost_usd']:.4f} "
                f"USD_FIN={usage_totals['cost_summary']['projected_final_total_cost_usd']:.4f}",
                flush=True,
            )

        for index, question in enumerate(questions, start=1):
            try:
                result = None
                usage = {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}
                last_failures: dict[str, list[str]] = {}
                for attempt in range(1, args.max_retries + 1):
                    candidate, candidate_usage = call_model(client, model=args.model, question=question)
                    failures = validate_result(question, candidate)
                    if failures:
                        candidate = repair_failed_fields(
                            client,
                            model=args.model,
                            question=question,
                            candidate=candidate,
                            failures=failures,
                        )
                        failures = validate_result(question, candidate)
                    if not failures:
                        result = candidate
                        usage = candidate_usage
                        break
                    last_failures = failures
                    time.sleep(args.sleep_seconds * attempt)
                if result is None:
                    raise ValueError(f"qa_failed: {json.dumps(last_failures, ensure_ascii=False)}")
                source_snapshot = {
                    "prompt": question.prompt,
                    "option_a": question.option_a,
                    "option_b": question.option_b,
                    "option_c": question.option_c,
                    "option_d": question.option_d,
                    "answer_key": question.answer_key,
                    "explanation": question.explanation,
                }
                current_snapshot = {field: getattr(question, field, "") for field in ENRICHMENT_FIELDS}
                candidate_snapshot = {field: result.get(field, "") for field in ENRICHMENT_FIELDS}
                db.add(
                    QuestionTranslationSnapshot(
                        run_id=run.id,
                        question_id=question.id,
                        source_json=json.dumps(source_snapshot, ensure_ascii=False),
                        current_json=json.dumps(current_snapshot, ensure_ascii=False),
                        candidate_json=json.dumps(candidate_snapshot, ensure_ascii=False),
                        qa_status="rule_passed",
                        qa_reasons="{}",
                    )
                )
                apply_result(
                    question,
                    result,
                    overwrite=args.overwrite,
                    model=args.model,
                    run_id=run.id,
                )
                db.commit()
                processed_ids.add(question.id)
                progress["processed_ids"] = sorted(processed_ids)
                if question.id not in tracked_question_ids:
                    tracked_question_ids.add(question.id)
                    usage_totals["tracked_question_ids"] = sorted(tracked_question_ids)
                    usage_totals["tracked_requests"] += 1
                    usage_totals["input_tokens"] += usage["input_tokens"]
                    usage_totals["output_tokens"] += usage["output_tokens"]
                    usage_totals["total_tokens"] += usage["total_tokens"]
                    append_usage_log(
                        {
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                            "question_id": question.id,
                            "question_number": question.question_number,
                            "model": args.model,
                            "usage": usage,
                            "summary": build_usage_snapshot(
                                usage_totals=usage_totals,
                                run_total_questions=run_total_questions,
                            ),
                        },
                        usage_log_path,
                    )
                usage_totals["summary"] = build_usage_snapshot(
                    usage_totals=usage_totals,
                    run_total_questions=run_total_questions,
                )
                usage_totals["cost_summary"] = build_cost_snapshot(
                    model=args.model,
                    usage_summary=usage_totals["summary"],
                )
                save_progress(progress, progress_path)
                usd_fin_text = (
                    f"{usage_totals['cost_summary']['projected_final_total_cost_usd']:.4f}"
                    if usage_totals["cost_summary"]
                    else "n/a"
                )
                print(
                    f"[{index}/{len(questions)}] enriched id={question.id} q={question.question_number} "
                    f"tokens_in={usage['input_tokens']} tokens_out={usage['output_tokens']} "
                    f"tokens_total={usage['total_tokens']} "
                    f"tracked_total={usage_totals['total_tokens']} "
                    f"IN={usage_totals['summary']['avg_input_tokens']} "
                    f"OUT={usage_totals['summary']['avg_output_tokens']} "
                    f"IN_FIN={usage_totals['summary']['projected_final_input_tokens']} "
                    f"OUT_FIN={usage_totals['summary']['projected_final_output_tokens']} "
                    f"USD_FIN={usd_fin_text}",
                    flush=True,
                )
            except Exception as exc:
                db.rollback()
                run_failures += 1
                failed.append({"id": question.id, "question_number": question.question_number, "error": str(exc)})
                progress["failed"] = failed[-200:]
                save_progress(progress, progress_path)
                print(
                    f"[{index}/{len(questions)}] failed id={question.id} q={question.question_number} error={exc}",
                    flush=True,
                )
            time.sleep(args.sleep_seconds)
        run.status = "completed_with_errors" if run_failures else "completed"
        run.sample_size = len(questions)
        run.usage_json = json.dumps(usage_totals, ensure_ascii=False)
        run.completed_at = datetime.now(timezone.utc)
        db.commit()
    except BaseException as exc:
        db.rollback()
        if run is not None:
            run.status = "failed"
            run.error_summary = f"{type(exc).__name__}: {exc}"[:2000]
            run.completed_at = datetime.now(timezone.utc)
            db.commit()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
