from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv
from pypdf import PdfReader
from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.backup import backup_sqlite_database
from app.db import get_session, init_db
from app.models import PracticeQuestion, QuestionBank

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

QUESTION_MARKER = re.compile(r"\bQUESTION\s+(\d+):")
OPTION_MARKER = re.compile(r"(?m)^\s*([A-H])\s*(?:\.\)|\)|\.)\s*(.+)")
ANSWER_MARKER = re.compile(r"\bAnswer:\s*([A-H])\b")


def locate_questions(pdf_path: Path) -> tuple[dict[int, int], dict[int, dict]]:
    pages: dict[int, int] = {}
    page_texts = []
    for page_number, page in enumerate(PdfReader(str(pdf_path)).pages, start=1):
        text = (page.extract_text() or "").replace("\r", "")
        page_texts.append(text)
        for match in QUESTION_MARKER.finditer(text):
            pages.setdefault(int(match.group(1)), page_number)

    full_text = "\n".join(page_texts)
    structures = {}
    blocks = re.split(r"(?=QUESTION\s+\d+:)", full_text)
    for block in blocks:
        question_match = re.match(r"QUESTION\s+(\d+):\s*(.*)", block, re.S)
        if not question_match:
            continue
        question_number = int(question_match.group(1))
        answer_match = ANSWER_MARKER.search(question_match.group(2))
        if not answer_match:
            continue
        pre_answer = question_match.group(2)[: answer_match.start()]
        option_keys = [item.group(1) for item in OPTION_MARKER.finditer(pre_answer)]
        structures[question_number] = {
            "option_keys": option_keys,
            "answer_key": answer_match.group(1),
        }
    return pages, structures


def main() -> None:
    parser = argparse.ArgumentParser(description="Backfill source PDF pages for imported questions.")
    parser.add_argument("--pdf", default="")
    parser.add_argument("--bank", default="honghu-cissp-1400")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    load_dotenv(ROOT / ".env", override=True)
    database_url = f"sqlite:///{(ROOT / 'data' / 'cissp.db').as_posix()}"
    init_db(database_url)
    db = get_session()
    try:
        bank = db.scalar(select(QuestionBank).where(QuestionBank.slug == args.bank))
        if bank is None:
            raise SystemExit(f"Question bank not found: {args.bank}")
        pdf_path = Path(args.pdf or bank.source_path).resolve()
        if not pdf_path.exists():
            raise SystemExit(f"Question PDF not found: {pdf_path}")
        page_map, structures = locate_questions(pdf_path)
        questions = db.scalars(
            select(PracticeQuestion)
            .where(PracticeQuestion.bank_id == bank.id)
            .order_by(PracticeQuestion.question_number)
        ).all()
        updates = [item for item in questions if page_map.get(item.question_number, 0) != item.source_page]
        structural = {
            item.question_number: structures[item.question_number]
            for item in questions
            if item.question_number in structures
            and (
                len(structures[item.question_number]["option_keys"]) != 4
                or structures[item.question_number]["answer_key"] not in {"A", "B", "C", "D"}
            )
        }
        option_counts = Counter(len(item["option_keys"]) for item in structures.values())
        print(f"bank={bank.slug}")
        print(f"pdf={pdf_path}")
        print(f"located_questions={len(page_map)}")
        print(f"database_questions={len(questions)}")
        print(f"pending_page_updates={len(updates)}")
        print("source_option_counts=" + ",".join(f"{key}:{value}" for key, value in sorted(option_counts.items())))
        print(f"database_structural_anomalies={len(structural)}")
        print(f"structural_anomalies_enabled={sum(not next(q for q in questions if q.question_number == number).is_disabled for number in structural)}")
        if not args.apply:
            print("dry_run=true; rerun with --apply to update source_page")
            return

        backup_path = backup_sqlite_database(database_url, ROOT / "data" / "backups")
        for question in updates:
            question.source_page = page_map.get(question.question_number, 0)
        db.commit()
        print(f"applied={len(updates)}")
        print(f"backup={backup_path}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
