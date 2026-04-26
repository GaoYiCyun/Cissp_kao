from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import get_session, init_db
from app.models import PracticeQuestion, QuestionBank
from scripts.translate_content import batch_texts, is_translatable, load_cache, normalize_translation, save_cache, translate_batch

DATABASE_URL = f"sqlite:///{ROOT / 'data' / 'cissp.db'}"
DEFAULT_BANK_SLUG = "honghu-cissp-1400"
REVIEW_CACHE_PATH = ROOT / "data" / "translation_cache_pdf_zh_tw.json"
FIELDS = [
    ("prompt", "prompt_zh"),
    ("option_a", "option_a_zh"),
    ("option_b", "option_b_zh"),
    ("option_c", "option_c_zh"),
    ("option_d", "option_d_zh"),
    ("explanation", "explanation_zh"),
]


def load_pdf_cache() -> dict[str, str]:
    if not REVIEW_CACHE_PATH.exists():
        return {}
    raw_cache = json.loads(REVIEW_CACHE_PATH.read_text(encoding="utf-8"))
    return {key: normalize_translation(value, key) for key, value in raw_cache.items()}


def save_pdf_cache(cache: dict[str, str]) -> None:
    REVIEW_CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    return " ".join(value.replace("\r", " ").split())


def collect_pending_texts(records: list[PracticeQuestion], overwrite: bool) -> list[str]:
    pending: set[str] = set()
    for record in records:
        for source_field, target_field in FIELDS:
            source_value = clean_text(getattr(record, source_field))
            target_value = clean_text(getattr(record, target_field))
            if not is_translatable(source_value):
                continue
            if not overwrite and target_value:
                continue
            pending.add(source_value)
    return sorted(pending)


def apply_translations(records: list[PracticeQuestion], cache: dict[str, str], overwrite: bool) -> int:
    updates = 0
    for record in records:
        changed = False
        for source_field, target_field in FIELDS:
            source_value = clean_text(getattr(record, source_field))
            target_value = clean_text(getattr(record, target_field))
            if not is_translatable(source_value):
                continue
            if not overwrite and target_value:
                continue
            translated = cache.get(source_value, "")
            if translated and translated != target_value:
                setattr(record, target_field, translated)
                changed = True
        if changed:
            updates += 1
    return updates


def main() -> None:
    parser = argparse.ArgumentParser(description="Translate imported PDF practice questions to Traditional Chinese.")
    parser.add_argument("--bank", default=DEFAULT_BANK_SLUG)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--apply-cache-only", action="store_true")
    parser.add_argument("--target-lang", default="zh-TW")
    parser.add_argument("--max-batch-chars", type=int, default=3600)
    parser.add_argument("--max-batch-items", type=int, default=12)
    args = parser.parse_args()

    init_db(DATABASE_URL)
    db = get_session()
    try:
        bank = db.query(QuestionBank).filter_by(slug=args.bank).one_or_none()
        if bank is None:
            raise SystemExit(f"Question bank not found: {args.bank}")

        query = db.query(PracticeQuestion).filter_by(bank_id=bank.id).order_by(PracticeQuestion.question_number.asc())
        if args.limit > 0:
            query = query.limit(args.limit)
        records = query.all()
        if not records:
            print("No practice questions found.")
            return

        cache = load_pdf_cache()
        cache.update(load_cache())
        pending_texts = [text for text in collect_pending_texts(records, args.overwrite) if text not in cache]
        print(f"Questions loaded: {len(records)}")
        print(f"Unique texts pending translation: {len(pending_texts)}")

        if pending_texts and not args.apply_cache_only:
            batches = batch_texts(pending_texts, max_chars=args.max_batch_chars, max_items=args.max_batch_items)
            print(f"Batches to translate: {len(batches)}")
            for index, batch in enumerate(batches, start=1):
                translated_items = translate_batch(batch, target_lang=args.target_lang)
                for source, translated in zip(batch, translated_items):
                    cache[source] = translated

                if index == 1 or index % 10 == 0 or index == len(batches):
                    save_pdf_cache(cache)
                    updates = apply_translations(records, cache, args.overwrite)
                    db.commit()
                    print(f"Translated batch {index}/{len(batches)} | rows updated so far: {updates}")
                time.sleep(0.25)

            save_pdf_cache(cache)

        updates = apply_translations(records, cache, args.overwrite)
        db.commit()
        print(f"Rows updated: {updates}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
