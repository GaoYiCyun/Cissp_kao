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

DATABASE_URL = f"sqlite:///{ROOT / 'data' / 'cissp.db'}"
CANDIDATES_PATH = ROOT / "data" / "ai_review_candidates.json"
PROGRESS_PATH = ROOT / "data" / "ai_refine_progress.json"
MODEL_DEFAULT = "gpt-5-mini"


def load_candidates(priority: str, limit: int) -> list[dict]:
    items = json.loads(CANDIDATES_PATH.read_text(encoding="utf-8"))
    if priority != "all":
        items = [item for item in items if item["priority"] == priority]
    if limit > 0:
        items = items[:limit]
    return items


def load_progress() -> dict:
    if not PROGRESS_PATH.exists():
        return {"processed_ids": [], "failed": []}
    return json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))


def save_progress(progress: dict) -> None:
    PROGRESS_PATH.write_text(json.dumps(progress, ensure_ascii=False, indent=2), encoding="utf-8")


def build_schema() -> dict:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "term_zh": {"type": "string"},
            "definition_zh": {"type": "string"},
            "extended_definition_zh": {"type": "string"},
            "notes": {"type": "string"},
        },
        "required": ["term_zh", "definition_zh", "extended_definition_zh", "notes"],
    }


def call_model(client: OpenAI, *, model: str, candidate: dict, record: Term) -> dict:
    flagged_fields = ", ".join(field["field"] for field in candidate["fields"])
    reasons = sorted({reason for field in candidate["fields"] for reason in field["reasons"]})
    system_prompt = (
        "You are a professional Traditional Chinese cybersecurity translator. "
        "Rewrite machine-translated CISSP and security glossary content into precise, natural Traditional Chinese used in Taiwan. "
        "Preserve standards names, acronyms, equations, symbols, and technical meaning. "
        "Prefer terms like 存取控制, 身分驗證, 金鑰, 雜湊函式, 安全核心, 單一登入. "
        "Avoid Simplified Chinese wording. "
        "If a source string is mainly a symbol or mathematical notation, keep it unchanged or add only the minimal helpful Chinese label. "
        "Return only valid JSON matching the schema."
    )
    user_payload = {
        "task": "Refine the Chinese fields for this glossary record and keep them database-ready.",
        "candidate_priority": candidate["priority"],
        "flagged_fields": flagged_fields,
        "review_reasons": reasons,
        "source": {
            "term": record.term,
            "definition": record.definition,
            "extended_definition": record.extended_definition,
        },
        "current_translation": {
            "term_zh": record.term_zh,
            "definition_zh": record.definition_zh,
            "extended_definition_zh": record.extended_definition_zh,
        },
        "instructions": [
            "Return polished Traditional Chinese suitable for direct database storage.",
            "Keep English acronyms in parentheses when helpful.",
            "Do not add explanations beyond the translated fields.",
            "If extended_definition is empty, return an empty string for extended_definition_zh.",
        ],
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
                "name": "glossary_refinement",
                "schema": build_schema(),
                "strict": True,
            }
        },
    )
    return json.loads(response.output_text)


def normalize_result(record: Term, result: dict) -> dict[str, str]:
    term_zh = (result.get("term_zh") or "").strip() or record.term_zh
    definition_zh = (result.get("definition_zh") or "").strip() or record.definition_zh
    extended_definition_zh = (result.get("extended_definition_zh") or "").strip()
    if not record.extended_definition:
        extended_definition_zh = ""
    elif not extended_definition_zh:
        extended_definition_zh = record.extended_definition_zh

    return {
        "term_zh": term_zh,
        "definition_zh": definition_zh,
        "extended_definition_zh": extended_definition_zh,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Refine flagged Chinese glossary translations with OpenAI and write back to SQLite.")
    parser.add_argument("--priority", choices=["all", "high", "medium"], default="high")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--model", default=os.getenv("OPENAI_MODEL", MODEL_DEFAULT))
    parser.add_argument("--resume", action="store_true", help="Skip records already listed in the progress file.")
    parser.add_argument("--sleep-seconds", type=float, default=0.3)
    args = parser.parse_args()

    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("OPENAI_API_KEY is missing. Set it in the environment or .env before running.")
    if not CANDIDATES_PATH.exists():
        raise SystemExit(f"Candidate file not found: {CANDIDATES_PATH}")

    client = OpenAI(api_key=api_key)
    init_db(DATABASE_URL)
    db = get_session()
    progress = load_progress()
    processed_ids = set(progress.get("processed_ids", []))
    failed = progress.get("failed", [])

    try:
        candidates = load_candidates(args.priority, args.limit)
        if args.resume:
            candidates = [item for item in candidates if item["id"] not in processed_ids]

        print(f"model={args.model}")
        print(f"priority={args.priority}")
        print(f"candidates={len(candidates)}")

        for index, candidate in enumerate(candidates, start=1):
            record = db.query(Term).filter_by(id=candidate["id"]).one_or_none()
            if record is None:
                continue

            try:
                result = call_model(client, model=args.model, candidate=candidate, record=record)
                normalized = normalize_result(record, result)
                record.term_zh = normalized["term_zh"]
                record.definition_zh = normalized["definition_zh"]
                record.extended_definition_zh = normalized["extended_definition_zh"]
                db.commit()
                processed_ids.add(record.id)
                progress["processed_ids"] = sorted(processed_ids)
                save_progress(progress)
                print(f"[{index}/{len(candidates)}] updated id={record.id} term={record.term}")
            except Exception as exc:
                db.rollback()
                failed.append({"id": candidate["id"], "term": candidate["term"], "error": str(exc)})
                progress["failed"] = failed[-200:]
                save_progress(progress)
                print(f"[{index}/{len(candidates)}] failed id={candidate['id']} term={candidate['term']} error={exc}")
            time.sleep(args.sleep_seconds)
    finally:
        db.close()


if __name__ == "__main__":
    main()
