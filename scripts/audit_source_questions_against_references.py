from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import get_session, init_db
from app.models import PracticeQuestion, QuestionBank, QuestionTranslationSnapshot
from app.reference_materials import ReferenceSearcher

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def json_object(raw: str) -> dict:
    try:
        value = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return {}
    return value if isinstance(value, dict) else {}


def question_query(question: PracticeQuestion, review: dict) -> str:
    return " ".join(
        [
            question.prompt,
            question.option_a,
            question.option_b,
            question.option_c,
            question.option_d,
            " ".join(review.get("issues") or []),
            review.get("reason", ""),
        ]
    )


def compact_hit(hit: dict) -> dict:
    return {
        "chunk_id": hit["chunk_id"],
        "source_id": hit["source_id"],
        "source_name": hit["source_name"],
        "locator": hit["locator"],
        "authority": hit["authority"],
        "supports_repairs": hit["supports_repairs"],
        "score": hit["score"],
        "matched_terms": hit["matched_terms"],
        "excerpt": hit["text"][:1600],
    }


def evidence_band(hits: list[dict]) -> str:
    if not hits:
        return "none"
    top = hits[0]
    distinct_terms = len(top.get("matched_terms") or [])
    if top["score"] >= 18 and distinct_terms >= 4:
        return "strong_retrieval"
    if top["score"] >= 9 and distinct_terms >= 3:
        return "possible_retrieval"
    return "weak_retrieval"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Retrieve page-level textbook evidence for source-blocked questions."
    )
    parser.add_argument("--run-id", type=int, default=7)
    parser.add_argument("--bank", default="honghu-cissp-1400")
    parser.add_argument("--index", default=str(ROOT / "data" / "cissp_reference_index.json"))
    parser.add_argument(
        "--output", default=str(ROOT / "data" / "source_reference_audit_run7.json")
    )
    args = parser.parse_args()

    index_path = Path(args.index).resolve()
    index = json.loads(index_path.read_text(encoding="utf-8"))
    authoritative_searcher = ReferenceSearcher(index, repair_sources_only=True)
    all_materials_searcher = ReferenceSearcher(index, repair_sources_only=False)

    database_url = f"sqlite:///{(ROOT / 'data' / 'cissp.db').as_posix()}"
    init_db(database_url)
    db = get_session()
    try:
        bank = db.scalar(select(QuestionBank).where(QuestionBank.slug == args.bank))
        if bank is None:
            raise SystemExit(f"Question bank not found: {args.bank}")
        rows = db.execute(
            select(PracticeQuestion, QuestionTranslationSnapshot)
            .join(
                QuestionTranslationSnapshot,
                QuestionTranslationSnapshot.question_id == PracticeQuestion.id,
            )
            .where(
                PracticeQuestion.bank_id == bank.id,
                PracticeQuestion.translation_status == "source_review_required",
                QuestionTranslationSnapshot.run_id == args.run_id,
            )
            .order_by(PracticeQuestion.question_number)
        ).all()

        items = []
        bands = Counter()
        for question, snapshot in rows:
            semantic_review = json_object(snapshot.semantic_review_json)
            review = semantic_review.get("ai_review") or semantic_review.get("initial_ai_review") or {}
            query = question_query(question, review)
            authoritative_hits = authoritative_searcher.search(query, limit=6)
            all_hits = all_materials_searcher.search(query, limit=8)
            band = evidence_band(authoritative_hits)
            bands[band] += 1
            items.append(
                {
                    "question_id": question.id,
                    "question_number": question.question_number,
                    "source_page": question.source_page,
                    "source_status": review.get("source_status"),
                    "source_issues": review.get("issues") or [],
                    "source_reason": review.get("reason", ""),
                    "evidence_band": band,
                    "question": {
                        "prompt": question.prompt,
                        "option_a": question.option_a,
                        "option_b": question.option_b,
                        "option_c": question.option_c,
                        "option_d": question.option_d,
                        "answer_key": question.answer_key,
                        "explanation": question.explanation,
                    },
                    "authoritative_hits": [compact_hit(item) for item in authoritative_hits],
                    "all_material_hits": [compact_hit(item) for item in all_hits],
                }
            )
    finally:
        db.close()

    report = {
        "schema_version": 1,
        "generated_at": datetime.now(UTC).isoformat(),
        "run_id": args.run_id,
        "bank_slug": args.bank,
        "reference_index": str(index_path),
        "important_note": (
            "Retrieval strength only measures term overlap. It is not proof that a question or answer is correct. "
            "Only cited, manually or independently verified evidence may be applied."
        ),
        "summary": {"questions": len(items), "evidence_bands": dict(bands)},
        "items": items,
    }
    output_path = Path(args.output).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = output_path.with_suffix(output_path.suffix + ".tmp")
    temporary_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary_path.replace(output_path)
    print(f"output={output_path}")
    print(f"questions={len(items)}")
    print("evidence_bands=" + ",".join(f"{key}:{value}" for key, value in sorted(bands.items())))


if __name__ == "__main__":
    main()
