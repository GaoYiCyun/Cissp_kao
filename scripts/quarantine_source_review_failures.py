from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.backup import backup_sqlite_database
from app.db import get_session, init_db
from app.models import PracticeQuestion, QuestionTranslationSnapshot, TranslationRun
from app.question_translation_service import quarantine_source_issue


def json_object(raw: str) -> dict:
    try:
        value = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return {}
    return value if isinstance(value, dict) else {}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Quarantine questions whose completed AI review found a suspect source."
    )
    parser.add_argument("--run-id", type=int, required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    load_dotenv(ROOT / ".env", override=True)
    database_url = f"sqlite:///{(ROOT / 'data' / 'cissp.db').as_posix()}"
    init_db(database_url)
    db = get_session()
    try:
        run = db.get(TranslationRun, args.run_id)
        if run is None:
            raise SystemExit(f"Translation run not found: {args.run_id}")
        rows = db.execute(
            select(QuestionTranslationSnapshot, PracticeQuestion)
            .join(PracticeQuestion, PracticeQuestion.id == QuestionTranslationSnapshot.question_id)
            .where(
                QuestionTranslationSnapshot.run_id == args.run_id,
                QuestionTranslationSnapshot.review_status == "agent_rejected",
            )
            .order_by(PracticeQuestion.question_number)
        ).all()

        candidates: list[tuple[PracticeQuestion, dict]] = []
        counts = {"suspect": 0, "unresolvable": 0}
        already_quarantined = 0
        verified_repairs = 0
        for snapshot, question in rows:
            data = json_object(snapshot.semantic_review_json)
            review = data.get("ai_review") or data.get("initial_ai_review") or {}
            source_status = review.get("source_status")
            if source_status not in counts:
                continue
            counts[source_status] += 1
            if question.translation_status.startswith("source_repaired"):
                verified_repairs += 1
                continue
            if (
                question.is_disabled
                and question.translation_status == "source_review_required"
                and question.qa_status == "source_blocked"
            ):
                already_quarantined += 1
                continue
            candidates.append((question, review))

        print(f"run_id={args.run_id}")
        print(f"reviewed_source_failures={sum(counts.values())}")
        print(f"suspect={counts['suspect']}")
        print(f"unresolvable={counts['unresolvable']}")
        print(f"verified_repairs_preserved={verified_repairs}")
        print(f"already_quarantined={already_quarantined}")
        print(f"pending_quarantine={len(candidates)}")
        print("question_numbers=" + ",".join(str(question.question_number) for question, _ in candidates))
        if not args.apply:
            print("dry_run=true; rerun with --apply to quarantine these questions")
            return

        backup_path = backup_sqlite_database(database_url, ROOT / "data" / "backups")
        for question, review in candidates:
            quarantine_source_issue(question, review)
        db.commit()
        print(f"applied={len(candidates)}")
        print(f"backup={backup_path}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
