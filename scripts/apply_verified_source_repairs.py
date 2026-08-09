from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.backup import backup_sqlite_database
from app.db import get_session, init_db
from app.models import PracticeQuestion, QuestionBank
from app.question_translation_service import FIELDS
from app.translation import validate_question_translation

MANIFEST_PATH = ROOT / "app" / "verified_source_repairs.json"
ALLOWED_FIELDS = {
    "prompt",
    "option_a",
    "option_b",
    "option_c",
    "option_d",
    "answer_key",
    "explanation",
    "prompt_zh",
    "option_a_zh",
    "option_b_zh",
    "option_c_zh",
    "option_d_zh",
    "explanation_zh",
}


def load_manifest() -> dict:
    data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or not isinstance(data.get("items"), list):
        raise ValueError("Unsupported source repair manifest.")
    return data


def validate_expected(question: PracticeQuestion, expected: dict, changes: dict) -> None:
    for field, expected_value in expected.items():
        if field not in ALLOWED_FIELDS:
            raise ValueError(f"Unsupported expected field: {field}")
        actual = getattr(question, field)
        if actual != expected_value and actual != changes.get(field):
            raise ValueError(
                f"Q{question.question_number} changed before repair: {field}={actual!r}"
            )


def translation_failures(question: PracticeQuestion) -> dict:
    source = {target: getattr(question, source_name) for source_name, target in FIELDS}
    translation = {target: getattr(question, target) for _, target in FIELDS}
    return validate_question_translation(source, translation)


def item_is_applied(question: PracticeQuestion, item: dict) -> bool:
    if item["action"] == "repair":
        return question.translation_status == "source_repaired" and all(
            getattr(question, field) == value for field, value in item.get("changes", {}).items()
        )
    if item["action"] == "hold":
        return (
            question.is_disabled
            and question.translation_status == "source_review_required"
            and question.qa_status == "source_blocked"
        )
    return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply manually verified source repairs.")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    load_dotenv(ROOT / ".env", override=True)
    database_url = f"sqlite:///{(ROOT / 'data' / 'cissp.db').as_posix()}"
    init_db(database_url)
    manifest = load_manifest()
    db = get_session()
    try:
        bank = db.scalar(select(QuestionBank).where(QuestionBank.slug == manifest["bank_slug"]))
        if bank is None:
            raise SystemExit(f"Question bank not found: {manifest['bank_slug']}")
        numbers = [int(item["question_number"]) for item in manifest["items"]]
        questions = {
            item.question_number: item
            for item in db.scalars(
                select(PracticeQuestion).where(
                    PracticeQuestion.bank_id == bank.id,
                    PracticeQuestion.question_number.in_(numbers),
                )
            ).all()
        }
        missing = sorted(set(numbers) - set(questions))
        if missing:
            raise SystemExit(f"Questions not found: {missing}")

        pending_items = []
        for item in manifest["items"]:
            question = questions[int(item["question_number"])]
            unknown = set(item.get("changes", {})) - ALLOWED_FIELDS
            if unknown:
                raise ValueError(f"Q{question.question_number} unsupported fields: {sorted(unknown)}")
            if item_is_applied(question, item):
                continue
            validate_expected(question, item.get("expected", {}), item.get("changes", {}))
            pending_items.append(item)

        print(f"manifest={MANIFEST_PATH}")
        print(f"bank={manifest['bank_slug']}")
        print(f"items={len(manifest['items'])}")
        print(f"already_applied={len(manifest['items']) - len(pending_items)}")
        print(f"pending={len(pending_items)}")
        print(
            "repairs="
            + ",".join(
                str(item["question_number"])
                for item in manifest["items"]
                if item["action"] == "repair"
            )
        )
        print(
            "holds="
            + ",".join(
                str(item["question_number"])
                for item in manifest["items"]
                if item["action"] == "hold"
            )
        )
        if not args.apply:
            print("dry_run=true; rerun with --apply to write changes")
            return

        if not pending_items:
            print("applied=0")
            print("backup=not_created")
            return

        backup_path = backup_sqlite_database(database_url, ROOT / "data" / "backups")
        now = datetime.now(UTC).replace(tzinfo=None)
        for item in pending_items:
            question = questions[int(item["question_number"])]
            audit = {
                "manifest_version": manifest["schema_version"],
                "reviewed_on": manifest["reviewed_on"],
                "action": item["action"],
                "evidence": item.get("evidence", []),
                "reason": item.get("reason", ""),
                "changes": item.get("changes", {}),
            }
            if item["action"] == "hold":
                question.is_disabled = True
                question.needs_review = True
                question.issue_count = max(question.issue_count or 0, 1)
                question.issue_summary = item["reason"]
                question.translation_status = "source_review_required"
                question.qa_status = "source_blocked"
                question.qa_reasons = json.dumps(
                    {"source_review": [item["reason"]]}, ensure_ascii=False
                )
            elif item["action"] == "repair":
                for field, value in item.get("changes", {}).items():
                    setattr(question, field, value)
                failures = translation_failures(question)
                question.is_disabled = bool(failures)
                question.needs_review = bool(failures)
                question.issue_count = sum(len(values) for values in failures.values())
                question.issue_summary = (
                    json.dumps(failures, ensure_ascii=False) if failures else ""
                )
                question.translation_status = (
                    "source_repaired_needs_translation" if failures else "source_repaired"
                )
                question.qa_status = "rule_failed" if failures else "rule_passed"
                question.qa_reasons = json.dumps(failures, ensure_ascii=False)
            else:
                raise ValueError(f"Unsupported action: {item['action']}")
            question.review_notes = json.dumps(audit, ensure_ascii=False)
            question.reviewed_by = "verified-source-repair"
            question.reviewed_at = now

        db.commit()
        print(f"applied={len(pending_items)}")
        print(f"backup={backup_path}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
