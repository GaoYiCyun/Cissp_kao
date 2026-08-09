from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import get_session, init_db
from app.models import Term
from app.translation import (
    clean_text,
    extract_approved_terminology,
    is_translatable,
    load_json_cache,
    normalize_zh_text,
    lookup_approved_term,
    normalize_translation,
    save_json_cache,
    validate_translation,
)

DATABASE_URL = f"sqlite:///{ROOT / 'data' / 'cissp.db'}"
CACHE_PATH = ROOT / "data" / "translation_cache_zh_tw_ai.json"
PROGRESS_PATH = ROOT / "data" / "term_translation_progress_ai.json"
MODEL_DEFAULT = "gpt-5.6-luna"
FIELDS = [
    ("term", "term_zh"),
    ("acronym_expansion", "acronym_expansion_zh"),
    ("definition", "definition_zh"),
    ("extended_definition", "extended_definition_zh"),
    ("synonyms", "synonyms_zh"),
    ("related_terms", "related_terms_zh"),
]


def build_schema() -> dict:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "term_zh": {"type": "string"},
            "acronym_expansion_zh": {"type": "string"},
            "definition_zh": {"type": "string"},
            "extended_definition_zh": {"type": "string"},
            "synonyms_zh": {"type": "string"},
            "related_terms_zh": {"type": "string"},
            "notes": {"type": "string"},
        },
        "required": [
            "term_zh",
            "acronym_expansion_zh",
            "definition_zh",
            "extended_definition_zh",
            "synonyms_zh",
            "related_terms_zh",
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


def get_pending_fields(record: Term, overwrite: bool) -> list[tuple[str, str]]:
    pending: list[tuple[str, str]] = []
    for source_field, target_field in FIELDS:
        source_value = clean_text(getattr(record, source_field))
        target_value = clean_text(getattr(record, target_field))
        if not is_translatable(source_value):
            continue
        if not overwrite and target_value:
            continue
        pending.append((source_field, target_field))
    return pending


def apply_exact_and_cached_translations(
    record: Term,
    *,
    overwrite: bool,
    cache: dict[str, str],
) -> bool:
    changed = False
    for source_field, target_field in FIELDS:
        source_value = clean_text(getattr(record, source_field))
        target_value = clean_text(getattr(record, target_field))
        if not is_translatable(source_value):
            continue
        if not overwrite and target_value:
            continue

        approved = lookup_approved_term(source_value)
        translated = approved["zh_tw"] if approved else cache.get(source_value, "")
        translated = normalize_translation(translated, source_value)
        if not translated or translated == target_value:
            continue
        setattr(record, target_field, translated)
        changed = True
    return changed


def call_model(client: OpenAI, *, model: str, record: Term) -> dict:
    source_texts = [clean_text(getattr(record, source_field)) for source_field, _ in FIELDS if clean_text(getattr(record, source_field))]
    terminology = extract_approved_terminology(source_texts)
    system_prompt = (
        "You are a strict Traditional Chinese (zh-TW, Taiwan standard) translator for CISSP and cybersecurity glossary content. "
        "Your ONLY job is to faithfully translate — not paraphrase, not expand, not interpret. "
        "Follow ALL rules below without exception:\n"
        "1. TRANSLATE ONLY WHAT IS WRITTEN. Do NOT add facts, definitions, or context not in the source.\n"
        "2. Use approved_terminology zh_tw values EXACTLY when a term matches — no synonyms.\n"
        "3. Translate into natural Traditional Chinese used in Taiwan; avoid Simplified Chinese wording or characters.\n"
        "4. Preserve acronyms, standards names, symbols, and equations exactly.\n"
        "5. Do NOT use slash-notation (A/B) for uncertain terms — pick one correct translation.\n"
        "6. If a source field is empty, return an empty string for the translated field.\n"
        "7. 'authentication' → 身分驗證. 'authorization' → 授權. 'executive' → 高階主管.\n"
        "8. 'revert' → 還原. 'rollback' → 回滾. Do NOT swap these.\n"
        "Return only valid JSON matching the schema."
    )
    user_payload = {
        "task": "translate_glossary_record",
        "source": {
            "term": record.term,
            "acronym_expansion": record.acronym_expansion,
            "definition": record.definition,
            "extended_definition": record.extended_definition,
            "synonyms": record.synonyms,
            "related_terms": record.related_terms,
        },
        "existing_translation": {
            "term_zh": record.term_zh,
            "acronym_expansion_zh": record.acronym_expansion_zh,
            "definition_zh": record.definition_zh,
            "extended_definition_zh": record.extended_definition_zh,
            "synonyms_zh": record.synonyms_zh,
            "related_terms_zh": record.related_terms_zh,
        },
        "approved_terminology": terminology,
    }

    response = client.responses.create(
        model=model,
        input=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
        ],
        text={
            "format": {
                "type": "json_schema",
                "name": "glossary_translation",
                "schema": build_schema(),
                "strict": True,
            }
        },
    )
    return json.loads(response.output_text)


def validate_result(record: Term, result: dict, pending_fields: list[tuple[str, str]]) -> dict[str, list[str]]:
    failures: dict[str, list[str]] = {}
    for source_field, target_field in pending_fields:
        source_value = clean_text(getattr(record, source_field))
        translated = normalize_zh_text(normalize_translation(result.get(target_field, ""), source_value), field_name=target_field)
        issues = validate_translation(
            source_text=source_value,
            translated_text=translated,
            field_name=target_field,
            allow_same_as_source=(source_value.isupper() and len(source_value) <= 10 and " " not in source_value),
            max_english_words=8 if target_field == "term_zh" else 10,
            max_long_ascii_fragments=2,
        )
        if issues:
            failures[target_field] = issues
    return failures


def apply_result(record: Term, result: dict, *, overwrite: bool, cache: dict[str, str]) -> None:
    for source_field, target_field in FIELDS:
        source_value = clean_text(getattr(record, source_field))
        if not source_value:
            continue
        translated = normalize_zh_text(normalize_translation(result.get(target_field, ""), source_value), field_name=target_field)
        if not translated:
            continue
        current = clean_text(getattr(record, target_field))
        if overwrite or not current:
            setattr(record, target_field, translated)
        cache[source_value] = translated

    notes = clean_text(result.get("notes", ""))
    if notes:
        marker = f"AI translation: {notes}"
        existing_notes = clean_text(record.review_notes)
        if marker not in existing_notes:
            record.review_notes = marker if not existing_notes else f"{record.review_notes}\n{marker}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Translate imported CISSP glossary content with AI and QA validation.")
    parser.add_argument("--limit", type=int, default=0, help="Only translate the first N terms for testing.")
    parser.add_argument("--overwrite", action="store_true", help="Re-translate rows that already have Chinese text.")
    parser.add_argument("--apply-cache-only", action="store_true", help="Only apply approved cached translations.")
    parser.add_argument("--resume", action="store_true", help="Skip records already listed in the progress file.")
    parser.add_argument("--model")
    parser.add_argument("--progress-path", default=str(PROGRESS_PATH))
    parser.add_argument("--cache-path", default=str(CACHE_PATH))
    parser.add_argument("--max-retries", type=int, default=3)
    parser.add_argument("--sleep-seconds", type=float, default=0.2)
    args = parser.parse_args()

    load_dotenv()
    if not args.model:
        args.model = os.getenv("OPENAI_MODEL", MODEL_DEFAULT)
    init_db(DATABASE_URL)
    db = get_session()
    progress_path = Path(args.progress_path)
    cache_path = Path(args.cache_path)
    progress = load_progress(progress_path)
    processed_ids = set(progress.get("processed_ids", []))
    failed = progress.get("failed", [])
    cache = load_json_cache(cache_path)

    client = None
    if not args.apply_cache_only:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise SystemExit("OPENAI_API_KEY is missing. Set it in the environment or .env before running.")
        client = OpenAI(api_key=api_key)

    try:
        query = db.query(Term).order_by(Term.id.asc())
        if args.limit > 0:
            query = query.limit(args.limit)
        records = query.all()
        if args.resume:
            records = [record for record in records if record.id not in processed_ids]

        print(f"model={args.model}")
        print(f"records={len(records)}")
        print(f"cache_entries={len(cache)}")

        for index, record in enumerate(records, start=1):
            try:
                changed_from_cache = apply_exact_and_cached_translations(record, overwrite=args.overwrite, cache=cache)
                pending_fields = get_pending_fields(record, args.overwrite)
                if changed_from_cache:
                    db.commit()
                    save_json_cache(cache_path, cache)
                if not pending_fields:
                    processed_ids.add(record.id)
                    progress["processed_ids"] = sorted(processed_ids)
                    save_progress(progress_path, progress)
                    print(f"[{index}/{len(records)}] cached id={record.id} term={record.term}")
                    continue

                if args.apply_cache_only:
                    print(f"[{index}/{len(records)}] pending_without_cache id={record.id} term={record.term}")
                    continue

                last_failures: dict[str, list[str]] = {}
                result = None
                for attempt in range(1, args.max_retries + 1):
                    candidate = call_model(client, model=args.model, record=record)
                    failures = validate_result(record, candidate, pending_fields)
                    if not failures:
                        result = candidate
                        break
                    last_failures = failures
                    time.sleep(args.sleep_seconds * attempt)

                if result is None:
                    raise ValueError(f"qa_failed: {json.dumps(last_failures, ensure_ascii=False)}")

                apply_result(record, result, overwrite=args.overwrite, cache=cache)
                db.commit()
                save_json_cache(cache_path, cache)
                processed_ids.add(record.id)
                progress["processed_ids"] = sorted(processed_ids)
                save_progress(progress_path, progress)
                print(f"[{index}/{len(records)}] translated id={record.id} term={record.term}")
            except Exception as exc:
                db.rollback()
                failed.append({"id": record.id, "term": record.term, "error": str(exc)})
                progress["failed"] = failed[-200:]
                save_progress(progress_path, progress)
                print(f"[{index}/{len(records)}] failed id={record.id} term={record.term} error={exc}")
            time.sleep(args.sleep_seconds)
    finally:
        db.close()


if __name__ == "__main__":
    main()
