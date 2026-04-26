from __future__ import annotations

import argparse
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import get_session, init_db
from app.models import PracticeQuestion, QuestionBank, Source

DATABASE_URL = f"sqlite:///{ROOT / 'data' / 'cissp.db'}"
DEFAULT_PDF_PATH = Path(r"c:\CISSP\鸿鹄论坛_1400道CISSP考试模拟题(有答案-有解释).pdf")
QUESTION_SPLIT_RE = re.compile(r"(?=QUESTION\s+\d+:)")
QUESTION_RE = re.compile(r"QUESTION\s+(\d+):\s*(.*)", re.S)
ANSWER_RE = re.compile(r"\bAnswer:\s*([A-D])\b")
OPTION_RE = re.compile(r"(?m)^\s*([A-D])\s*(?:\.\)|\)|\.)\s*(.+)")


def clean_line_text(value: str) -> str:
    return " ".join(value.replace("\r", " ").replace("\n", " ").split())


def clean_rich_text(value: str) -> str:
    value = value.replace("\r", "")
    paragraphs = [" ".join(line.split()) for line in value.split("\n\n")]
    paragraphs = [item.strip() for item in paragraphs if item.strip()]
    return "\n\n".join(paragraphs)


def extract_document_text(pdf_path: Path) -> str:
    reader = PdfReader(str(pdf_path))
    pages = []
    for page in reader.pages:
        text = page.extract_text() or ""
        text = text.replace("\r", "")
        text = re.sub(r"CISSP\s+Actualtests\.com - The Power of Knowing\s+", "", text)
        pages.append(text)

    full_text = "\n".join(pages)
    return re.sub(r"\n{3,}", "\n\n", full_text)


def parse_questions(full_text: str) -> list[dict]:
    questions: list[dict] = []
    for block in QUESTION_SPLIT_RE.split(full_text):
        match = QUESTION_RE.match(block)
        if not match:
            continue

        question_number = int(match.group(1))
        body = match.group(2).strip()
        answer_match = ANSWER_RE.search(body)
        if not answer_match:
            continue

        pre_answer = body[:answer_match.start()].strip()
        explanation = clean_rich_text(body[answer_match.end():].strip())

        option_matches = list(OPTION_RE.finditer(pre_answer))
        if len(option_matches) < 3:
            continue

        stem = clean_rich_text(pre_answer[:option_matches[0].start()].strip())
        option_slots = ["A", "B", "C", "D"]
        options = {"A": "", "B": "", "C": "", "D": ""}
        for index, option_match in enumerate(option_matches):
            if index >= 4:
                break
            start = option_match.end()
            end = option_matches[index + 1].start() if index + 1 < len(option_matches) else len(pre_answer)
            option_text = f"{option_match.group(2)} {pre_answer[start:end]}"
            options[option_slots[index]] = clean_line_text(option_text)

        questions.append(
            {
                "question_number": question_number,
                "prompt": stem,
                "option_a": options["A"],
                "option_b": options["B"],
                "option_c": options["C"],
                "option_d": options["D"],
                "answer_key": answer_match.group(1),
                "explanation": explanation,
            }
        )

    return questions


def upsert_source(db, pdf_path: Path, *, source_slug: str, source_name: str) -> Source:
    source = db.query(Source).filter_by(slug=source_slug).one_or_none()
    if source is None:
        source = Source(
            slug=source_slug,
            name=source_name,
            base_url=str(pdf_path),
            license_note="使用者提供的本機 PDF 題庫，用於私人練習站匯入。",
            citation_note=pdf_path.name,
        )
        db.add(source)
        db.flush()
        return source

    source.name = source_name
    source.base_url = str(pdf_path)
    source.citation_note = pdf_path.name
    source.imported_at = datetime.now(UTC).replace(tzinfo=None)
    db.flush()
    return source


def upsert_bank(
    db,
    source: Source,
    pdf_path: Path,
    *,
    bank_slug: str,
    bank_name: str,
    description: str,
) -> QuestionBank:
    bank = db.query(QuestionBank).filter_by(slug=bank_slug).one_or_none()
    if bank is None:
        bank = QuestionBank(
            source_id=source.id,
            slug=bank_slug,
            name=bank_name,
            description=description,
            language="en",
            source_path=str(pdf_path),
        )
        db.add(bank)
        db.flush()
        return bank

    bank.source_id = source.id
    bank.name = bank_name
    bank.description = description
    bank.source_path = str(pdf_path)
    bank.imported_at = datetime.now(UTC).replace(tzinfo=None)
    db.flush()
    return bank


def main() -> None:
    parser = argparse.ArgumentParser(description="Import a CISSP PDF as a practice-question bank.")
    parser.add_argument("--pdf", default=str(DEFAULT_PDF_PATH))
    parser.add_argument("--source-slug", default="honghu-forum-pdf")
    parser.add_argument("--source-name", default="Honghu Forum CISSP PDF")
    parser.add_argument("--bank-slug", default="honghu-cissp-1400")
    parser.add_argument("--bank-name", default="鸿鹄论坛 1400 题")
    parser.add_argument(
        "--description",
        default="由使用者提供的 CISSP 模擬題 PDF 解析而成，含答案與原始詳解。",
    )
    args = parser.parse_args()

    pdf_path = Path(args.pdf)
    if not pdf_path.exists():
        raise SystemExit(f"PDF not found: {pdf_path}")

    init_db(DATABASE_URL)
    db = get_session()
    try:
        source = upsert_source(
            db,
            pdf_path,
            source_slug=args.source_slug,
            source_name=args.source_name,
        )
        bank = upsert_bank(
            db,
            source,
            pdf_path,
            bank_slug=args.bank_slug,
            bank_name=args.bank_name,
            description=args.description,
        )

        full_text = extract_document_text(pdf_path)
        parsed_questions = parse_questions(full_text)
        existing = {
            item.question_number: item for item in db.query(PracticeQuestion).filter_by(bank_id=bank.id).all()
        }

        imported = 0
        for item in parsed_questions:
            question = existing.get(item["question_number"])
            if question is None:
                question = PracticeQuestion(
                    bank_id=bank.id,
                    question_number=item["question_number"],
                    source_reference=pdf_path.name,
                )
                db.add(question)
                imported += 1

            question.prompt = item["prompt"]
            question.option_a = item["option_a"]
            question.option_b = item["option_b"]
            question.option_c = item["option_c"]
            question.option_d = item["option_d"]
            question.answer_key = item["answer_key"]
            question.explanation = item["explanation"]
            question.source_reference = pdf_path.name

        db.commit()
    finally:
        db.close()

    print(f"Imported or updated questions: {len(parsed_questions)}")
    print(f"New question rows inserted: {imported}")
    print(f"Bank slug: {args.bank_slug}")


if __name__ == "__main__":
    main()
