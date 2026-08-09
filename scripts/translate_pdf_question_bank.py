from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime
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
    clean_text,
    extract_approved_terminology,
    normalize_zh_text,
    QA_VALIDATOR_VERSION,
    termbase_version,
    validate_question_translation,
)

DATABASE_URL = f"sqlite:///{ROOT / 'data' / 'cissp.db'}"
DEFAULT_BANK_SLUG = "honghu-cissp-1400"
PROGRESS_PATH = ROOT / "data" / "practice_question_translation_progress.json"
MODEL_DEFAULT = "gpt-5.6-luna"
PROMPT_VERSION = "question-translation-2026-07-26.1"
FIELDS = [
    ("prompt", "prompt_zh"),
    ("option_a", "option_a_zh"),
    ("option_b", "option_b_zh"),
    ("option_c", "option_c_zh"),
    ("option_d", "option_d_zh"),
    ("explanation", "explanation_zh"),
]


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
            "notes": {"type": "string"},
        },
        "required": [
            "prompt_zh",
            "option_a_zh",
            "option_b_zh",
            "option_c_zh",
            "option_d_zh",
            "explanation_zh",
            "notes",
        ],
    }


def load_progress(path: Path) -> dict:
    if not path.exists():
        return {"processed_ids": [], "failed": []}
    return json.loads(path.read_text(encoding="utf-8"))


def save_progress(path: Path, progress: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(progress, ensure_ascii=False, indent=2), encoding="utf-8")


def should_translate(question: PracticeQuestion, overwrite: bool) -> bool:
    for source_field, target_field in FIELDS:
        source_value = clean_text(getattr(question, source_field))
        target_value = clean_text(getattr(question, target_field))
        if not source_value:
            continue
        if overwrite or not target_value:
            return True
    return False


# Two few-shot contrast examples injected into every translation request.
# They show the model the exact standard expected for both prompt and explanation fields.
_FEW_SHOT_EXAMPLES = [
    {
        "description": "Correct prompt translation — question phrasing",
        "source_prompt": "Which of the following BEST describes the primary purpose of a business continuity plan?",
        "CORRECT_prompt_zh": "下列何者最能說明營運持續計畫（BCP）的主要目的？",
        "WRONG_prompt_zh": "下列哪個最能描述業務連續性計劃的目的？",
        "reason": "使用核准術語「營運持續計畫」；「何者」比「哪個」更正式；避免簡體用字「業務連续性」。",
    },
    {
        "description": "Correct explanation translation — no expansion",
        "source_explanation": "A UPS is a protective device used to maintain power quality, so it does not threaten power systems.",
        "CORRECT_explanation_zh": "不斷電系統（UPS）是用來維護供電品質的防護設備，因此它本身不會對電力系統造成威脅。",
        "WRONG_explanation_zh": "不斷電系統（UPS）是用來維護供電品質的防護設備，因此它不會對電力系統造成威脅。噪音、濕度和電壓驟降則可能劣化電力品質，對設備造成風險。（這段額外說明原文沒有，不可加入）",
        "reason": "翻譯必須嚴格對齊原文句意，不可補充原文沒有的解說或列舉。",
    },
]


def call_model(client: OpenAI, *, model: str, question: PracticeQuestion) -> dict:
    source_texts = [clean_text(getattr(question, source_field)) for source_field, _ in FIELDS if clean_text(getattr(question, source_field))]
    terminology = extract_approved_terminology(source_texts)
    system_prompt = (
        "You are a strict Traditional Chinese (zh-TW, Taiwan standard) translator for CISSP multiple-choice exam questions. "
        "Your ONLY job is to faithfully translate — not interpret, not teach, not expand. "
        "Follow ALL of the rules below without exception:\n"
        "1. TRANSLATE ONLY WHAT IS WRITTEN. Do NOT add facts, explanations, analogies, or context not present in the source.\n"
        "2. Use approved_terminology zh_tw values EXACTLY when a term matches — no synonyms, no paraphrasing.\n"
        "3. For explanation_zh: translate the sentence meaning only. Never expand on the concept or append extra reasoning.\n"
        "4. Do NOT use slash-notation (A/B) to express uncertainty. Choose ONE best translation per term.\n"
        "5. 'noise' in electrical/power context → 電力雜訊. In general signal context → 雜訊.\n"
        "6. 'revert' → 還原. 'rollback' → 回滾. These are different and must not be used interchangeably.\n"
        "7. 'authentication certificate' → 身分驗證憑證. Never '身份別機制' or any slash variant.\n"
        "8. 'executive' in CISSP governance/org context → 高階主管. Never '執行'.\n"
        "9. 'audit' → 稽核. 'audit/revert' → 稽核與還原 (translate the slash as 'and', pick correct term per side).\n"
        "10. Preserve approved acronyms (MitM, DoS, IaC, BCP, SDLC, UPS, etc.) exactly as shown in approved_terminology.\n"
        "11. For prompt_zh and option_*_zh: output must be almost entirely Traditional Chinese. Only keep English if the term is an approved acronym or official proper noun.\n"
        "12. Remove book citations, page references, and author names from explanation_zh.\n"
        "13. If any option translation looks identical to the English source (not translated), you MUST translate it into Traditional Chinese. Only exception: single acronyms (AES, RSA, KDC) or proper nouns that have no Chinese equivalent.\n"
        "14. For options containing mathematical formulas (e.g. SLE x ARO, AV x EF), keep the formula as-is and add a brief Chinese label in parentheses explaining each variable — do NOT leave the option in English only.\n"
        "Return only valid JSON matching the schema."
    )
    user_payload = {
        "task": "translate_question_fields_only",
        "few_shot_examples": _FEW_SHOT_EXAMPLES,
        "source": {
            "prompt": question.prompt,
            "option_a": question.option_a,
            "option_b": question.option_b,
            "option_c": question.option_c,
            "option_d": question.option_d,
            "explanation": question.explanation,
        },
        "existing_translation": {
            "prompt_zh": question.prompt_zh,
            "option_a_zh": question.option_a_zh,
            "option_b_zh": question.option_b_zh,
            "option_c_zh": question.option_c_zh,
            "option_d_zh": question.option_d_zh,
            "explanation_zh": question.explanation_zh,
        },
        "approved_terminology": terminology,
    }

    request_options = {
        "model": model,
        "input": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
        ],
        "text": {
            "format": {
                "type": "json_schema",
                "name": "practice_question_translation",
                "schema": build_schema(),
                "strict": True,
            }
        },
    }
    if model.startswith("gpt-5.6") or model.startswith("gpt-5.6-luna"):
        request_options["reasoning"] = {"effort": "none"}
    response = client.responses.create(**request_options)
    return json.loads(response.output_text)


def repair_failed_fields(client: OpenAI, *, model: str, question: PracticeQuestion, candidate: dict, failures: dict[str, list[str]]) -> dict:
    field_names = sorted(failures.keys())
    system_prompt = (
        "You are revising Traditional Chinese (zh-TW) CISSP question translations. "
        "Fix ONLY the requested fields. Apply the same strict rules:\n"
        "1. Remove all unnecessary English phrases, parenthetical English, and citations.\n"
        "2. Keep only approved acronyms (MitM, DoS, IaC, BCP, SDLC, UPS, etc.) and official proper nouns.\n"
        "3. Do NOT add new facts or expand on the source meaning.\n"
        "4. Do NOT use slash-notation (A/B) for uncertain terms — pick one correct translation.\n"
        "5. 'authentication certificate' → 身分驗證憑證. 'revert' → 還原. 'rollback' → 回滾.\n"
        "Return only valid JSON."
    )
    user_payload = {
        "task": "repair_failed_question_translation_fields",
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
            [
                question.prompt,
                question.option_a,
                question.option_b,
                question.option_c,
                question.option_d,
                question.explanation,
            ]
        ),
    }
    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {field_name: {"type": "string"} for field_name in field_names},
        "required": field_names,
    }
    request_options = {
        "model": model,
        "input": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
        ],
        "text": {
            "format": {
                "type": "json_schema",
                "name": "practice_question_translation_repair",
                "schema": schema,
                "strict": True,
            }
        },
    }
    if model.startswith("gpt-5.6") or model.startswith("gpt-5.6-luna"):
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


def apply_result(question: PracticeQuestion, result: dict, *, overwrite: bool, model: str, run_id: int) -> None:
    for source_field, target_field in FIELDS:
        new_value = normalize_zh_text(result.get(target_field, ""), field_name=target_field)
        if not new_value:
            continue
        current_value = clean_text(getattr(question, target_field))
        if overwrite or not current_value:
            setattr(question, target_field, new_value)

    notes = clean_text(result.get("notes", ""))
    if notes:
        marker = f"AI translation: {notes}"
        existing_notes = clean_text(question.review_notes)
        if marker not in existing_notes:
            question.review_notes = marker if not existing_notes else f"{question.review_notes}\n{marker}"
    question.translation_status = "candidate_applied"
    question.translation_model = model
    question.translation_prompt_version = PROMPT_VERSION
    question.termbase_version = termbase_version()
    question.qa_validator_version = QA_VALIDATOR_VERSION
    question.qa_status = "rule_passed"
    question.qa_reasons = "{}"
    question.translation_run_id = run_id
    question.ai_enriched_at = datetime.utcnow()


def main() -> None:
    parser = argparse.ArgumentParser(description="Translate PDF practice question fields with AI and QA validation.")
    parser.add_argument("--bank", default=DEFAULT_BANK_SLUG)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--needs-review", action="store_true",
                        help="Only translate questions with needs_review=1 (167 flagged questions).")
    parser.add_argument("--model")
    parser.add_argument("--progress-path", default=str(PROGRESS_PATH))
    parser.add_argument("--max-retries", type=int, default=3)
    parser.add_argument("--sleep-seconds", type=float, default=0.2)
    parser.add_argument("--no-backup", action="store_true")
    args = parser.parse_args()

    load_dotenv()
    if not args.model:
        args.model = os.getenv("OPENAI_MODEL", MODEL_DEFAULT)
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("OPENAI_API_KEY is missing. Set it in the environment or .env before running.")

    progress_path = Path(args.progress_path)
    progress = load_progress(progress_path)
    processed_ids = set(progress.get("processed_ids", []))
    failed = progress.get("failed", [])

    client = OpenAI(api_key=api_key)
    if not args.no_backup:
        backup_path = backup_sqlite_database(DATABASE_URL, ROOT / "data" / "backups")
        if backup_path:
            print(f"backup={backup_path}")
    init_db(DATABASE_URL)
    db = get_session()
    run: TranslationRun | None = None
    run_failures = 0
    try:
        bank = db.query(QuestionBank).filter_by(slug=args.bank).one_or_none()
        if bank is None:
            raise SystemExit(f"Question bank not found: {args.bank}")

        run = TranslationRun(
            run_type="translation_apply",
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
        if getattr(args, 'needs_review', False):
            query = query.filter(PracticeQuestion.needs_review == 1)
            print("mode=needs_review_only")
        if args.limit > 0:
            query = query.limit(args.limit)
        questions = [item for item in query.all() if should_translate(item, args.overwrite)]
        if args.resume:
            questions = [item for item in questions if item.id not in processed_ids]

        print(f"model={args.model}")
        print(f"bank={bank.slug}")
        print(f"questions_to_translate={len(questions)}")

        for index, question in enumerate(questions, start=1):
            try:
                result = None
                last_failures: dict[str, list[str]] = {}
                for attempt in range(1, args.max_retries + 1):
                    candidate = call_model(client, model=args.model, question=question)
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
                current_snapshot = {target: getattr(question, target) for _, target in FIELDS}
                candidate_snapshot = {
                    target: normalize_zh_text(result.get(target, ""), field_name=target) for _, target in FIELDS
                }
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
                save_progress(progress_path, progress)
                print(f"[{index}/{len(questions)}] translated id={question.id} q={question.question_number}")
            except Exception as exc:
                db.rollback()
                run_failures += 1
                failed.append({"id": question.id, "question_number": question.question_number, "error": str(exc)})
                progress["failed"] = failed[-200:]
                save_progress(progress_path, progress)
                print(f"[{index}/{len(questions)}] failed id={question.id} q={question.question_number} error={exc}")
            time.sleep(args.sleep_seconds)
        run.status = "completed_with_errors" if run_failures else "completed"
        run.sample_size = len(questions)
        run.completed_at = datetime.utcnow()
        db.commit()
    except BaseException as exc:
        db.rollback()
        if run is not None:
            run.status = "failed"
            run.error_summary = f"{type(exc).__name__}: {exc}"[:2000]
            run.completed_at = datetime.utcnow()
            db.commit()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
