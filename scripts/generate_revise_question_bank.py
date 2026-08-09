from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import get_session, init_db
from app.models import PracticeQuestion, QuestionBank, Source
from app.translation import extract_approved_terminology, normalize_zh_text

DATABASE_URL = f"sqlite:///{ROOT / 'data' / 'cissp.db'}"
DEFAULT_PDF_PATH = Path(r"c:\CISSP\鸿鹄论坛_Revise_CISSP.pdf")
DEFAULT_BANK_SLUG = "honghu-cissp-revise"
MODEL_DEFAULT = "gpt-5-mini"
DEFAULT_PROGRESS_PATH = ROOT / "data" / "revise_question_generation_progress.json"
DEFAULT_USAGE_LOG_PATH = ROOT / "data" / "revise_question_generation_usage.jsonl"
MODEL_PRICING_PER_MTOK = {
    "gpt-5.4": {"input_usd": 2.50, "output_usd": 15.00},
    "gpt-5.4-mini": {"input_usd": 0.75, "output_usd": 4.50},
    "gpt-5.4-nano": {"input_usd": 0.20, "output_usd": 1.25},
    "gpt-5": {"input_usd": 1.25, "output_usd": 10.00},
    "gpt-5-mini": {"input_usd": 0.25, "output_usd": 2.00},
}
CHAPTER_START_RE = re.compile(r"^\s*CHAPTER\s+(\d+)\s*[:.]?\s*(.*)$", re.I)


def normalize_text(value: str) -> str:
    return " ".join((value or "").replace("\r", " ").split())


def normalize_rich_text(value: str) -> str:
    paragraphs = [normalize_text(part) for part in (value or "").split("\n\n")]
    return "\n\n".join(part for part in paragraphs if part)


def extract_pages(pdf_path: Path) -> list[dict]:
    reader = PdfReader(str(pdf_path))
    pages: list[dict] = []
    for index, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").replace("\r", "")
        text = text.replace("\ufb00", "ff").replace("\ufb01", "fi").replace("\ufb02", "fl")
        text = text.replace("\ufb03", "ffi").replace("\ufb04", "ffl")
        pages.append({"page_number": index, "text": text})
    return pages


def parse_chapter_title(lines: list[str], chapter_number: int) -> str:
    title_parts: list[str] = []
    header_match = CHAPTER_START_RE.match(lines[0]) if lines else None
    if header_match and header_match.group(2).strip():
        title_parts.append(header_match.group(2).strip(" .:-"))

    for line in lines[1:8]:
        stripped = line.strip(" .:-")
        if not stripped:
            continue
        if re.search(r"[a-z]", stripped):
            break
        if len(stripped.split()) > 8:
            break
        title_parts.append(stripped)

    title = " ".join(part for part in title_parts if part)
    title = re.sub(r"\s+", " ", title).strip()
    return title or f"Chapter {chapter_number}"


def extract_chapters(pages: list[dict]) -> list[dict]:
    chapters: list[dict] = []
    current: dict | None = None

    for page in pages:
        lines = [line.strip() for line in page["text"].splitlines() if line.strip()]
        if not lines:
            continue

        header_match = CHAPTER_START_RE.match(lines[0])
        if header_match and page["page_number"] >= 6:
            if current:
                current["end_page"] = page["page_number"] - 1
                current["text"] = "\n\n".join(current["pages"]).strip()
                chapters.append(current)
            chapter_number = int(header_match.group(1))
            current = {
                "chapter_number": chapter_number,
                "title": parse_chapter_title(lines, chapter_number),
                "start_page": page["page_number"],
                "pages": [page["text"]],
            }
            continue

        if current:
            current["pages"].append(page["text"])

    if current:
        current["end_page"] = current["start_page"] + len(current["pages"]) - 1
        current["text"] = "\n\n".join(current["pages"]).strip()
        chapters.append(current)

    return chapters


def allocate_question_counts(chapters: list[dict], total_questions: int) -> list[int]:
    if total_questions <= 0:
        raise ValueError("total_questions must be positive")

    weights = [max(len(chapter["text"]), 1) for chapter in chapters]
    total_weight = sum(weights)
    raw_counts = [(weight / total_weight) * total_questions for weight in weights]
    minimum_per_chapter = 1 if total_questions >= len(chapters) else 0
    counts = [max(minimum_per_chapter, math.floor(value)) for value in raw_counts]
    assigned = sum(counts)

    if assigned > total_questions:
        overflow = assigned - total_questions
        ranked = sorted(range(len(counts)), key=lambda idx: (counts[idx], raw_counts[idx]), reverse=True)
        for idx in ranked:
            if overflow <= 0:
                break
            if counts[idx] > 1:
                counts[idx] -= 1
                overflow -= 1

    if assigned < total_questions:
        remainder = total_questions - assigned
        fractions = sorted(
            range(len(raw_counts)),
            key=lambda idx: (raw_counts[idx] - math.floor(raw_counts[idx]), weights[idx]),
            reverse=True,
        )
        pointer = 0
        while remainder > 0:
            idx = fractions[pointer % len(fractions)]
            counts[idx] += 1
            remainder -= 1
            pointer += 1

    return counts


def build_excerpt_segments(text: str, segments: int, *, window_chars: int = 4800) -> list[str]:
    cleaned = normalize_rich_text(text)
    if segments <= 1:
        return [cleaned]
    if len(cleaned) <= window_chars:
        return [cleaned for _ in range(segments)]

    max_start = max(len(cleaned) - window_chars, 0)
    starts = [round((max_start * index) / max(segments - 1, 1)) for index in range(segments)]
    excerpts = []
    for start in starts:
        excerpt = cleaned[start : start + window_chars]
        excerpts.append(excerpt.strip())
    return excerpts


def build_schema(batch_size: int) -> dict:
    question_schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "prompt": {"type": "string"},
            "prompt_zh": {"type": "string"},
            "option_a": {"type": "string"},
            "option_b": {"type": "string"},
            "option_c": {"type": "string"},
            "option_d": {"type": "string"},
            "option_a_zh": {"type": "string"},
            "option_b_zh": {"type": "string"},
            "option_c_zh": {"type": "string"},
            "option_d_zh": {"type": "string"},
            "answer_key": {"type": "string", "enum": ["A", "B", "C", "D"]},
            "explanation": {"type": "string"},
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
            "source_focus": {"type": "string"},
        },
        "required": [
            "prompt",
            "prompt_zh",
            "option_a",
            "option_b",
            "option_c",
            "option_d",
            "option_a_zh",
            "option_b_zh",
            "option_c_zh",
            "option_d_zh",
            "answer_key",
            "explanation",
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
            "source_focus",
        ],
    }
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "questions": {
                "type": "array",
                "minItems": batch_size,
                "maxItems": batch_size,
                "items": question_schema,
            }
        },
        "required": ["questions"],
    }


def load_progress(progress_path: Path) -> dict:
    if not progress_path.exists():
        return {"processed_batches": [], "failed": []}
    return json.loads(progress_path.read_text(encoding="utf-8"))


def save_progress(progress: dict, progress_path: Path) -> None:
    progress_path.write_text(json.dumps(progress, ensure_ascii=False, indent=2), encoding="utf-8")


def append_usage_log(entry: dict, usage_log_path: Path) -> None:
    with usage_log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


def build_usage_snapshot(*, usage_totals: dict, run_total_batches: int) -> dict:
    tracked_requests = max(int(usage_totals.get("tracked_requests", 0)), 0)
    input_tokens = int(usage_totals.get("input_tokens", 0))
    output_tokens = int(usage_totals.get("output_tokens", 0))
    remaining_batches = max(run_total_batches - tracked_requests, 0)

    avg_input_tokens = (input_tokens / tracked_requests) if tracked_requests else 0.0
    avg_output_tokens = (output_tokens / tracked_requests) if tracked_requests else 0.0
    projected_final_input_tokens = round(input_tokens + (avg_input_tokens * remaining_batches))
    projected_final_output_tokens = round(output_tokens + (avg_output_tokens * remaining_batches))
    return {
        "run_total_batches": run_total_batches,
        "tracked_requests": tracked_requests,
        "remaining_batches": remaining_batches,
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


def upsert_source(db, pdf_path: Path, *, source_slug: str, source_name: str) -> Source:
    source = db.query(Source).filter_by(slug=source_slug).one_or_none()
    if source is None:
        source = Source(
            slug=source_slug,
            name=source_name,
            base_url=str(pdf_path),
            license_note="使用者提供的本機 PDF，用於產生第二份練習題庫。",
            citation_note=pdf_path.name,
        )
        db.add(source)
        db.flush()
        return source

    source.name = source_name
    source.base_url = str(pdf_path)
    source.citation_note = pdf_path.name
    source.imported_at = datetime.now(timezone.utc).replace(tzinfo=None)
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
    bank.imported_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.flush()
    return bank


def build_batches(chapters: list[dict], counts: list[int], batch_size: int) -> list[dict]:
    batches: list[dict] = []
    next_question_number = 1
    for chapter, chapter_count in zip(chapters, counts):
        if chapter_count <= 0:
            continue
        batch_question_counts: list[int] = []
        remaining = chapter_count
        while remaining > 0:
            current = min(batch_size, remaining)
            batch_question_counts.append(current)
            remaining -= current

        excerpts = build_excerpt_segments(chapter["text"], len(batch_question_counts))
        for batch_index, (question_count, excerpt) in enumerate(zip(batch_question_counts, excerpts), start=1):
            question_numbers = list(range(next_question_number, next_question_number + question_count))
            next_question_number += question_count
            batches.append(
                {
                    "batch_key": f"chapter-{chapter['chapter_number']}-batch-{batch_index}",
                    "chapter_number": chapter["chapter_number"],
                    "chapter_title": chapter["title"],
                    "start_page": chapter["start_page"],
                    "end_page": chapter["end_page"],
                    "excerpt": excerpt,
                    "question_count": question_count,
                    "question_numbers": question_numbers,
                }
            )
    return batches


def call_model(
    client: OpenAI,
    *,
    model: str,
    batch: dict,
    recent_prompts: list[str],
) -> tuple[list[dict], dict]:
    approved_terminology = extract_approved_terminology([batch["excerpt"]])
    system_prompt = (
        "You are a CISSP instructor and assessment writer. "
        "Generate original, high-quality CISSP multiple-choice questions from the provided study-notes excerpt. "
        "Use approved terminology exactly when provided. "
        "For each question, provide full bilingual fields in English and Traditional Chinese used in Taiwan, "
        "plus detailed explanations and option-by-option explanations in both languages. "
        "Exactly one option must be the best answer. Wrong options should be plausible but clearly weaker or incorrect. "
        "Do not copy the source text verbatim into every field; convert it into exam-style wording. "
        "Stay anchored to the provided chapter content and standard CISSP reasoning. "
        "Return only valid JSON matching the schema."
    )
    user_payload = {
        "task": "Create a batch of original CISSP practice questions for the Revise CISSP PDF bank.",
        "chapter": {
            "number": batch["chapter_number"],
            "title": batch["chapter_title"],
            "page_range": f"{batch['start_page']}-{batch['end_page']}",
        },
        "batch": {
            "batch_key": batch["batch_key"],
            "question_count": batch["question_count"],
            "question_numbers": batch["question_numbers"],
        },
        "avoid_repeating_recent_prompts": recent_prompts[-8:],
        "approved_terminology": approved_terminology,
        "source_excerpt": batch["excerpt"],
        "instructions": [
            "Cover distinct concepts from the excerpt instead of asking the same fact repeatedly.",
            "Include a mix of direct knowledge, scenario-based, and best-choice questions when possible.",
            "Keep English prompt and options concise and exam-like.",
            "Use natural Traditional Chinese for prompt_zh, option_*_zh, and *_zh explanations.",
            "Keep standards names and acronyms in English when that is the dominant CISSP usage.",
            "detailed_explanation and detailed_explanation_zh must explain why the correct answer is right and why the others are weaker or wrong.",
            "Each option explanation must explicitly say why that option is correct or incorrect.",
            "Short explanation fields should still be specific enough to display in the app.",
            "Do not use 'all of the above' or 'none of the above'.",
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
                "name": "revise_question_batch",
                "schema": build_schema(batch["question_count"]),
                "strict": True,
            }
        },
    )
    usage = {
        "input_tokens": getattr(response.usage, "input_tokens", 0) if getattr(response, "usage", None) else 0,
        "output_tokens": getattr(response.usage, "output_tokens", 0) if getattr(response, "usage", None) else 0,
        "total_tokens": getattr(response.usage, "total_tokens", 0) if getattr(response, "usage", None) else 0,
    }
    payload = json.loads(response.output_text)
    return payload["questions"], usage


def save_generated_questions(
    db,
    *,
    bank: QuestionBank,
    pdf_name: str,
    batch: dict,
    questions: list[dict],
) -> None:
    existing = {
        item.question_number: item
        for item in db.query(PracticeQuestion).filter(
            PracticeQuestion.bank_id == bank.id,
            PracticeQuestion.question_number.in_(batch["question_numbers"]),
        )
    }

    for question_number, payload in zip(batch["question_numbers"], questions):
        row = existing.get(question_number)
        if row is None:
            row = PracticeQuestion(bank_id=bank.id, question_number=question_number)
            db.add(row)

        row.prompt = normalize_rich_text(payload["prompt"])
        row.prompt_zh = normalize_zh_text(normalize_rich_text(payload["prompt_zh"]), field_name="prompt_zh")
        row.option_a = normalize_text(payload["option_a"])
        row.option_b = normalize_text(payload["option_b"])
        row.option_c = normalize_text(payload["option_c"])
        row.option_d = normalize_text(payload["option_d"])
        row.option_a_zh = normalize_zh_text(normalize_text(payload["option_a_zh"]), field_name="option_a_zh")
        row.option_b_zh = normalize_zh_text(normalize_text(payload["option_b_zh"]), field_name="option_b_zh")
        row.option_c_zh = normalize_zh_text(normalize_text(payload["option_c_zh"]), field_name="option_c_zh")
        row.option_d_zh = normalize_zh_text(normalize_text(payload["option_d_zh"]), field_name="option_d_zh")
        row.answer_key = payload["answer_key"]
        row.explanation = normalize_rich_text(payload["explanation"])
        row.explanation_zh = normalize_zh_text(normalize_rich_text(payload["explanation_zh"]), field_name="explanation_zh")
        row.detailed_explanation = normalize_rich_text(payload["detailed_explanation"])
        row.detailed_explanation_zh = normalize_rich_text(payload["detailed_explanation_zh"])
        row.option_a_explanation = normalize_rich_text(payload["option_a_explanation"])
        row.option_b_explanation = normalize_rich_text(payload["option_b_explanation"])
        row.option_c_explanation = normalize_rich_text(payload["option_c_explanation"])
        row.option_d_explanation = normalize_rich_text(payload["option_d_explanation"])
        row.option_a_explanation_zh = normalize_rich_text(payload["option_a_explanation_zh"])
        row.option_b_explanation_zh = normalize_rich_text(payload["option_b_explanation_zh"])
        row.option_c_explanation_zh = normalize_rich_text(payload["option_c_explanation_zh"])
        row.option_d_explanation_zh = normalize_rich_text(payload["option_d_explanation_zh"])
        row.source_reference = f"{pdf_name} | Chapter {batch['chapter_number']} | {batch['chapter_title']}"
        row.source_page = int(batch["start_page"])
        row.review_notes = normalize_text(payload.get("source_focus", ""))
        row.ai_enriched_at = datetime.now(timezone.utc)
        row.needs_review = False
        row.is_disabled = False


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a second CISSP question bank from the Revise CISSP PDF.")
    parser.add_argument("--pdf", default=str(DEFAULT_PDF_PATH))
    parser.add_argument("--bank-slug", default=DEFAULT_BANK_SLUG)
    parser.add_argument("--bank-name", default="鸿鹄论坛 Revise CISSP")
    parser.add_argument("--source-slug", default="honghu-forum-revise-pdf")
    parser.add_argument("--source-name", default="Honghu Forum Revise CISSP PDF")
    parser.add_argument("--description", default="由 Revise CISSP study notes 生成的第二份練習題庫。")
    parser.add_argument("--total-questions", type=int, default=400)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--model", default=None)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--overwrite-bank", action="store_true")
    parser.add_argument("--progress-path", default=str(DEFAULT_PROGRESS_PATH))
    parser.add_argument("--usage-log-path", default=str(DEFAULT_USAGE_LOG_PATH))
    parser.add_argument("--sleep-seconds", type=float, default=0.25)
    args = parser.parse_args()

    load_dotenv()
    model = args.model or os.getenv("OPENAI_MODEL", MODEL_DEFAULT)
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("OPENAI_API_KEY is missing.")

    pdf_path = Path(args.pdf)
    if not pdf_path.exists():
        raise SystemExit(f"PDF not found: {pdf_path}")

    progress_path = Path(args.progress_path)
    usage_log_path = Path(args.usage_log_path)
    client = OpenAI(api_key=api_key)
    init_db(DATABASE_URL)
    db = get_session()
    progress = load_progress(progress_path)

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

        if args.overwrite_bank and not args.resume:
            db.query(PracticeQuestion).filter_by(bank_id=bank.id).delete()
            db.commit()

        pages = extract_pages(pdf_path)
        chapters = extract_chapters(pages)
        if not chapters:
            raise SystemExit("No chapter sections detected in the PDF.")

        counts = allocate_question_counts(chapters, args.total_questions)
        batches = build_batches(chapters, counts, args.batch_size)

        processed_batches = set(progress.get("processed_batches", []))
        failed = progress.get("failed", [])
        usage_totals = progress.get("usage", {})
        usage_totals.setdefault("tracked_requests", 0)
        usage_totals.setdefault("input_tokens", 0)
        usage_totals.setdefault("output_tokens", 0)
        usage_totals.setdefault("total_tokens", 0)
        usage_totals.setdefault("tracking_started_at", datetime.now(timezone.utc).isoformat())

        if args.resume:
            batches = [batch for batch in batches if batch["batch_key"] not in processed_batches]

        run_total_batches = len(batches)
        usage_totals["run_total_batches"] = run_total_batches
        usage_totals["current_run_model"] = model
        usage_totals["current_run_started_at"] = datetime.now(timezone.utc).isoformat()
        usage_totals["summary"] = build_usage_snapshot(usage_totals=usage_totals, run_total_batches=run_total_batches)
        usage_totals["cost_summary"] = build_cost_snapshot(model=model, usage_summary=usage_totals["summary"])
        progress["usage"] = usage_totals
        save_progress(progress, progress_path)

        print(f"model={model}", flush=True)
        print(f"pdf={pdf_path}", flush=True)
        print(f"bank={bank.slug}", flush=True)
        print(f"chapters={len(chapters)}", flush=True)
        print(f"target_questions={args.total_questions}", flush=True)
        print(f"batches_to_process={run_total_batches}", flush=True)
        print(f"progress_path={progress_path}", flush=True)
        print(f"usage_log_path={usage_log_path}", flush=True)

        recent_prompts: list[str] = []
        for index, batch in enumerate(batches, start=1):
            try:
                generated_questions, usage = call_model(
                    client,
                    model=model,
                    batch=batch,
                    recent_prompts=recent_prompts,
                )
                save_generated_questions(
                    db,
                    bank=bank,
                    pdf_name=pdf_path.name,
                    batch=batch,
                    questions=generated_questions,
                )
                db.commit()

                recent_prompts.extend(question["prompt"] for question in generated_questions)
                processed_batches.add(batch["batch_key"])
                progress["processed_batches"] = sorted(processed_batches)

                usage_totals["tracked_requests"] += 1
                usage_totals["input_tokens"] += usage["input_tokens"]
                usage_totals["output_tokens"] += usage["output_tokens"]
                usage_totals["total_tokens"] += usage["total_tokens"]
                usage_totals["summary"] = build_usage_snapshot(
                    usage_totals=usage_totals,
                    run_total_batches=run_total_batches,
                )
                usage_totals["cost_summary"] = build_cost_snapshot(
                    model=model,
                    usage_summary=usage_totals["summary"],
                )
                progress["usage"] = usage_totals

                append_usage_log(
                    {
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "batch_key": batch["batch_key"],
                        "chapter_number": batch["chapter_number"],
                        "question_numbers": batch["question_numbers"],
                        "model": model,
                        "usage": usage,
                        "summary": usage_totals["summary"],
                    },
                    usage_log_path,
                )
                save_progress(progress, progress_path)

                usd_fin_text = (
                    f"{usage_totals['cost_summary']['projected_final_total_cost_usd']:.4f}"
                    if usage_totals["cost_summary"]
                    else "n/a"
                )
                print(
                    f"[{index}/{len(batches)}] generated {batch['batch_key']} "
                    f"chapter={batch['chapter_number']} q={batch['question_numbers'][0]}-{batch['question_numbers'][-1]} "
                    f"tokens_in={usage['input_tokens']} tokens_out={usage['output_tokens']} "
                    f"tokens_total={usage['total_tokens']} tracked_total={usage_totals['total_tokens']} "
                    f"IN={usage_totals['summary']['avg_input_tokens']} "
                    f"OUT={usage_totals['summary']['avg_output_tokens']} "
                    f"IN_FIN={usage_totals['summary']['projected_final_input_tokens']} "
                    f"OUT_FIN={usage_totals['summary']['projected_final_output_tokens']} "
                    f"USD_FIN={usd_fin_text}",
                    flush=True,
                )
            except Exception as exc:
                db.rollback()
                failed.append({"batch_key": batch["batch_key"], "error": str(exc)})
                progress["failed"] = failed[-200:]
                save_progress(progress, progress_path)
                print(f"[{index}/{len(batches)}] failed {batch['batch_key']} error={exc}", flush=True)
            time.sleep(args.sleep_seconds)
    finally:
        db.close()


if __name__ == "__main__":
    main()
