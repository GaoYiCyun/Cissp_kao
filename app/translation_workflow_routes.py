from __future__ import annotations

import json
import os
import threading
from datetime import datetime
from http import HTTPStatus

from flask import Blueprint, abort, current_app, flash, jsonify, redirect, render_template, request, url_for
from openai import OpenAI
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from .backup import backup_sqlite_database
from .db import get_session
from .models import (
    PracticeQuestion,
    QuestionBank,
    QuestionTranslationSnapshot,
    TranslationBatch,
    TranslationRun,
)
from .question_translation_service import (
    BATCH_SIZE,
    MODEL_DEFAULT,
    MODEL_PRICING,
    PROMPT_VERSION,
    REVIEW_MODEL,
    add_usage,
    apply_candidate,
    build_run_metadata,
    calculate_cost_usd,
    current_translation,
    generate_candidate,
    has_missing_required_translation,
    model_options,
    parse_metadata,
    question_source,
    quarantine_source_issue,
    record_phase_usage,
    repair_candidate_from_review,
    review_candidates,
    refresh_cost_forecast,
    validate_candidate,
)
from .runtime import runtime_root
from .security import admin_required
from .translation import QA_VALIDATOR_VERSION, termbase_version

translation_workflow_blueprint = Blueprint("translation_workflow", __name__)
_GENERATE_LOCK = threading.Lock()
ACTIVE_STATUSES = {"ready", "generating", "awaiting_review"}
VALID_MODES = {"missing", "overwrite"}


def load_workflow_run(db, run_id: int) -> TranslationRun:
    run = db.scalar(
        select(TranslationRun)
        .options(selectinload(TranslationRun.batches))
        .where(TranslationRun.id == run_id, TranslationRun.run_type == "web_translation_review")
    )
    if run is None:
        abort(HTTPStatus.NOT_FOUND)
    return run


def json_object(raw: str) -> dict:
    try:
        value = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return {}
    return value if isinstance(value, dict) else {}


def run_status_payload(run: TranslationRun, metadata: dict, batch: TranslationBatch | None = None) -> dict:
    forecast = metadata.get("forecast") or {}
    return {
        "run_id": run.id,
        "status": run.status,
        "generated_count": int(metadata.get("generated_count", 0)),
        "reviewed_count": int(metadata.get("reviewed_count", 0)),
        "total_items": int(metadata.get("total_items", run.sample_size)),
        "usage": metadata.get("usage", {}),
        "usage_by_model": metadata.get("usage_by_model", {}),
        "usage_by_phase": metadata.get("usage_by_phase", {}),
        "cost_by_model": metadata.get("cost_by_model", {}),
        "cost_by_phase": metadata.get("cost_by_phase", {}),
        "cost_by_phase_twd": metadata.get("cost_by_phase_twd", {}),
        "actual_cost_usd": metadata.get("actual_cost_usd", 0),
        "actual_cost_twd": metadata.get("actual_cost_twd", 0),
        "currency": metadata.get("currency", {}),
        "projected_total_cost_usd": forecast.get("projected_total_cost_usd"),
        "projected_remaining_cost_usd": forecast.get("projected_remaining_cost_usd"),
        "projected_total_cost_twd": forecast.get("projected_total_cost_twd"),
        "projected_remaining_cost_twd": forecast.get("projected_remaining_cost_twd"),
        "projected_cost_by_phase": forecast.get("projected_cost_by_phase", {}),
        "projected_cost_by_phase_twd": forecast.get("projected_cost_by_phase_twd", {}),
        "forecast_missing_basis_phases": forecast.get("missing_basis_phases", []),
        "batch_number": batch.batch_number if batch else None,
        "batch_item_count": batch.item_count if batch else 0,
        "batch_size": int(metadata.get("batch_size", BATCH_SIZE)),
        "review_url": url_for("translation_workflow.translation_workflow_run", run_id=run.id),
    }


def record_batch_usage(
    batch: TranslationBatch,
    metadata: dict,
    phase: str,
    model: str,
    usage: dict[str, int],
) -> None:
    data = json_object(batch.usage_json)
    if not data.get("usage_by_model"):
        translator_model = metadata["pricing"]["model"]
        data["usage_by_model"] = {
            translator_model: dict(data.get("usage") or {}),
        }
    add_usage(data.setdefault("usage", {}), usage)
    add_usage(data.setdefault("usage_by_model", {}).setdefault(model, {}), usage)
    add_usage(data.setdefault("usage_by_phase", {}).setdefault(phase, {}), usage)
    batch.usage_json = json.dumps(data, ensure_ascii=False)
    batch.cost_usd = round(
        sum(
            calculate_cost_usd(model_usage, metadata["pricing_by_model"][model_name])
            for model_name, model_usage in data["usage_by_model"].items()
            if model_name in metadata["pricing_by_model"]
        ),
        8,
    )


def load_batch_rows(db, batch: TranslationBatch | None) -> list[dict]:
    if batch is None:
        return []
    snapshots = db.scalars(
        select(QuestionTranslationSnapshot)
        .where(QuestionTranslationSnapshot.batch_id == batch.id)
        .order_by(QuestionTranslationSnapshot.id)
    ).all()
    question_ids = [item.question_id for item in snapshots]
    questions = {
        item.id: item
        for item in db.scalars(select(PracticeQuestion).where(PracticeQuestion.id.in_(question_ids))).all()
    }
    rows = []
    for snapshot in snapshots:
        review_data = json_object(snapshot.semantic_review_json)
        rows.append(
            {
                "snapshot": snapshot,
                "question": questions.get(snapshot.question_id),
                "source": json_object(snapshot.source_json),
                "current": json_object(snapshot.current_json),
                "candidate": json_object(snapshot.candidate_json),
                "failures": json_object(snapshot.qa_reasons),
                "warnings": review_data.get("warnings", {}),
                "usage": review_data.get("usage", {}),
                "cost_usd": review_data.get("cost_usd", 0),
            }
        )
    return rows


@translation_workflow_blueprint.get("/admin/translations")
@admin_required
def translation_workflow_home():
    db = get_session()
    try:
        banks = db.scalars(select(QuestionBank).order_by(QuestionBank.name)).all()
        bank_rows = []
        for bank in banks:
            questions = db.scalars(
                select(PracticeQuestion).where(PracticeQuestion.bank_id == bank.id)
            ).all()
            bank_rows.append(
                {
                    "bank": bank,
                    "total": len(questions),
                    "missing": sum(has_missing_required_translation(item) for item in questions),
                }
            )
        runs = db.scalars(
            select(TranslationRun)
            .where(TranslationRun.run_type == "web_translation_review")
            .order_by(TranslationRun.created_at.desc())
            .limit(20)
        ).all()
        run_rows = [
            {"run": item, "metadata": refresh_cost_forecast(parse_metadata(item.usage_json))}
            for item in runs
        ]
        active_run = next((item for item in runs if item.status in ACTIVE_STATUSES), None)
    finally:
        db.close()
    if active_run is not None:
        return redirect(
            url_for("translation_workflow.translation_workflow_run", run_id=active_run.id)
        )
    return render_template(
        "translation_workflow.html",
        page_mode="home",
        bank_rows=bank_rows,
        model_options=model_options(),
        default_model=MODEL_DEFAULT,
        run_rows=run_rows,
        active_run=active_run,
        default_mode="missing" if any(item["missing"] for item in bank_rows) else "overwrite",
    )


@translation_workflow_blueprint.post("/admin/translations/start")
@admin_required
def start_translation_workflow():
    bank_slug = request.form.get("bank", "").strip()
    mode = request.form.get("mode", "missing").strip()
    model = request.form.get("model", MODEL_DEFAULT).strip()
    if mode not in VALID_MODES or model not in MODEL_PRICING:
        abort(HTTPStatus.BAD_REQUEST, description="Invalid translation workflow settings.")

    db = get_session()
    try:
        active = db.scalar(
            select(TranslationRun).where(
                TranslationRun.run_type == "web_translation_review",
                TranslationRun.status.in_(ACTIVE_STATUSES),
            )
        )
        if active:
            flash("已有尚未完成的翻譯任務，請先完成或取消。", "warning")
            return redirect(url_for("translation_workflow.translation_workflow_run", run_id=active.id))
        bank = db.scalar(select(QuestionBank).where(QuestionBank.slug == bank_slug))
        if bank is None:
            abort(HTTPStatus.BAD_REQUEST, description="Unknown question bank.")
        questions = db.scalars(
            select(PracticeQuestion)
            .where(PracticeQuestion.bank_id == bank.id)
            .order_by(PracticeQuestion.question_number)
        ).all()
        if mode == "missing":
            questions = [item for item in questions if has_missing_required_translation(item)]
        if not questions:
            flash("這個範圍沒有需要翻譯的題目。", "warning")
            return redirect(url_for("translation_workflow.translation_workflow_home"))

        backup_path = backup_sqlite_database(
            current_app.config["DATABASE_URL"], runtime_root() / "data" / "backups"
        )
        metadata = build_run_metadata(
            bank_slug=bank.slug,
            mode=mode,
            model=model,
            question_ids=[item.id for item in questions],
        )
        metadata["backup_path"] = str(backup_path) if backup_path else ""
        run = TranslationRun(
            run_type="web_translation_review",
            model=model,
            prompt_version=PROMPT_VERSION,
            termbase_version=termbase_version(),
            qa_validator_version=QA_VALIDATOR_VERSION,
            sample_size=len(questions),
            status="ready",
            usage_json=json.dumps(metadata, ensure_ascii=False),
        )
        db.add(run)
        db.commit()
        db.refresh(run)
    finally:
        db.close()
    return redirect(url_for("translation_workflow.translation_workflow_run", run_id=run.id))


@translation_workflow_blueprint.get("/admin/translations/<int:run_id>")
@admin_required
def translation_workflow_run(run_id: int):
    db = get_session()
    try:
        run = load_workflow_run(db, run_id)
        metadata = refresh_cost_forecast(parse_metadata(run.usage_json))
        latest_batch = run.batches[-1] if run.batches else None
        rows = load_batch_rows(db, latest_batch)
        batch_rows = [
            {"batch": item, "usage": json_object(item.usage_json)} for item in reversed(run.batches)
        ]
    finally:
        db.close()
    return render_template(
        "translation_workflow.html",
        page_mode="run",
        run=run,
        metadata=metadata,
        latest_batch=latest_batch,
        rows=rows,
        batch_rows=batch_rows,
    )


@translation_workflow_blueprint.get("/admin/translations/<int:run_id>/status")
@admin_required
def translation_workflow_status(run_id: int):
    db = get_session()
    try:
        run = load_workflow_run(db, run_id)
        metadata = refresh_cost_forecast(parse_metadata(run.usage_json))
        latest_batch = run.batches[-1] if run.batches else None
        return jsonify(run_status_payload(run, metadata, latest_batch))
    finally:
        db.close()


@translation_workflow_blueprint.post("/admin/translations/<int:run_id>/generate-next")
@admin_required
def generate_next_translation(run_id: int):
    if not _GENERATE_LOCK.acquire(blocking=False):
        return jsonify({"error": "另一題仍在生成，請稍候。"}), HTTPStatus.CONFLICT
    db = get_session()
    try:
        run = load_workflow_run(db, run_id)
        if run.status == "awaiting_review":
            return jsonify(run_status_payload(run, parse_metadata(run.usage_json), run.batches[-1])), HTTPStatus.CONFLICT
        if run.status not in {"ready", "generating"}:
            return jsonify({"error": f"任務狀態不可生成：{run.status}"}), HTTPStatus.CONFLICT

        metadata = parse_metadata(run.usage_json)
        question_ids = [int(item) for item in metadata.get("question_ids", [])]
        generated_ids = set(
            db.scalars(
                select(QuestionTranslationSnapshot.question_id).where(
                    QuestionTranslationSnapshot.run_id == run.id
                )
            ).all()
        )
        next_id = next((item for item in question_ids if item not in generated_ids), None)
        if next_id is None:
            run.status = "completed"
            run.completed_at = datetime.utcnow()
            db.commit()
            return jsonify(run_status_payload(run, metadata, run.batches[-1] if run.batches else None))

        batch = run.batches[-1] if run.batches and run.batches[-1].status == "generating" else None
        if batch is None:
            batch = TranslationBatch(
                run_id=run.id,
                batch_number=len(run.batches) + 1,
                status="generating",
                usage_json=json.dumps({"usage": {}, "usage_by_model": {}}),
            )
            db.add(batch)
            db.commit()
            db.refresh(batch)
        run.status = "generating"
        db.commit()

        question = db.get(PracticeQuestion, next_id)
        if question is None:
            raise RuntimeError(f"Question no longer exists: {next_id}")
        api_key = os.getenv("OPENAI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is missing.")
        client = OpenAI(api_key=api_key, timeout=180.0, max_retries=2)
        candidate, usage, failures, warnings = generate_candidate(
            client, model=run.model, question=question
        )
        pricing = metadata["pricing"]
        item_cost = calculate_cost_usd(usage, pricing)
        snapshot = QuestionTranslationSnapshot(
            run_id=run.id,
            batch_id=batch.id,
            question_id=question.id,
            source_json=json.dumps(question_source(question), ensure_ascii=False),
            current_json=json.dumps(current_translation(question), ensure_ascii=False),
            candidate_json=json.dumps(candidate, ensure_ascii=False),
            qa_status="rule_passed" if not failures else "rule_failed",
            qa_reasons=json.dumps(failures, ensure_ascii=False),
            semantic_review_json=json.dumps(
                {"warnings": warnings, "usage": usage, "cost_usd": item_cost}, ensure_ascii=False
            ),
            review_status="pending",
        )
        db.add(snapshot)

        record_phase_usage(metadata, "translation", run.model, usage)
        metadata["generated_count"] = int(metadata.get("generated_count", 0)) + 1
        refresh_cost_forecast(metadata)
        run.usage_json = json.dumps(metadata, ensure_ascii=False)

        record_batch_usage(batch, metadata, "translation", run.model, usage)
        batch.item_count += 1
        if batch.item_count >= BATCH_SIZE or metadata["generated_count"] >= metadata["total_items"]:
            batch.status = "awaiting_review"
            batch.completed_at = datetime.utcnow()
            run.status = "awaiting_review"
        else:
            run.status = "ready"
        db.commit()
        return jsonify(run_status_payload(run, metadata, batch))
    except Exception as exc:
        db.rollback()
        run = db.get(TranslationRun, run_id)
        if run is not None and run.status in {"ready", "generating"}:
            run.status = "ready"
            run.error_summary = f"{type(exc).__name__}: {exc}"[:2000]
            db.commit()
        return jsonify({"error": str(exc)}), HTTPStatus.BAD_GATEWAY
    finally:
        db.close()
        _GENERATE_LOCK.release()


@translation_workflow_blueprint.post("/admin/translations/<int:run_id>/auto-review")
@admin_required
def auto_review_translation_batch(run_id: int):
    if not _GENERATE_LOCK.acquire(blocking=False):
        return jsonify({"error": "另一個生成或審核工作仍在執行。"}), HTTPStatus.CONFLICT
    db = get_session()
    try:
        run = load_workflow_run(db, run_id)
        if run.status != "awaiting_review" or not run.batches:
            return jsonify({"error": f"目前沒有待審核批次：{run.status}"}), HTTPStatus.CONFLICT
        batch = run.batches[-1]
        rows = load_batch_rows(db, batch)
        if not rows:
            raise RuntimeError("Review batch has no candidates.")
        metadata = parse_metadata(run.usage_json)
        api_key = os.getenv("OPENAI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is missing.")
        client = OpenAI(api_key=api_key, timeout=240.0, max_retries=2)

        first_reviews, review_usage = review_candidates(client, rows=rows, model=REVIEW_MODEL)
        record_phase_usage(metadata, "initial_review", REVIEW_MODEL, review_usage)
        record_batch_usage(batch, metadata, "initial_review", REVIEW_MODEL, review_usage)

        repaired_rows: list[dict] = []
        for row in rows:
            question = row["question"]
            review = first_reviews[question.id]
            if review["decision"] != "repair" or review["source_status"] != "valid":
                continue
            candidate, repair_usage, failures, warnings = repair_candidate_from_review(
                client,
                model=run.model,
                question=question,
                candidate=row["candidate"],
                review=review,
            )
            record_phase_usage(metadata, "repair", run.model, repair_usage)
            record_batch_usage(batch, metadata, "repair", run.model, repair_usage)
            row["candidate"] = candidate
            row["failures"] = failures
            row["warnings"] = warnings
            row["snapshot"].candidate_json = json.dumps(candidate, ensure_ascii=False)
            row["snapshot"].qa_status = "rule_passed" if not failures else "rule_failed"
            row["snapshot"].qa_reasons = json.dumps(failures, ensure_ascii=False)
            repaired_rows.append(row)

        final_reviews = dict(first_reviews)
        if repaired_rows:
            second_reviews, second_usage = review_candidates(
                client, rows=repaired_rows, model=REVIEW_MODEL
            )
            record_phase_usage(metadata, "re_review", REVIEW_MODEL, second_usage)
            record_batch_usage(batch, metadata, "re_review", REVIEW_MODEL, second_usage)
            final_reviews.update(second_reviews)

        approved = 0
        rejected = 0
        for row in rows:
            question = row["question"]
            snapshot = row["snapshot"]
            review = final_reviews[question.id]
            failures, warnings = validate_candidate(question, row["candidate"])
            can_apply = (
                review["decision"] == "approve"
                and review["score"] == 5
                and review["source_status"] == "valid"
                and not review["issues"]
                and not failures
            )
            prior_data = json_object(snapshot.semantic_review_json)
            prior_data.update(
                {
                    "warnings": warnings,
                    "ai_review": review,
                    "initial_ai_review": first_reviews[question.id],
                    "repair_applied": row in repaired_rows,
                }
            )
            snapshot.semantic_review_json = json.dumps(prior_data, ensure_ascii=False)
            snapshot.review_notes = review["reason"][:2000]
            snapshot.reviewed_at = datetime.utcnow()
            if can_apply:
                apply_candidate(
                    question,
                    row["candidate"],
                    overwrite=metadata.get("mode") == "overwrite",
                    model=run.model,
                    run_id=run.id,
                )
                snapshot.review_status = "agent_approved"
                approved += 1
            else:
                quarantine_source_issue(question, review)
                snapshot.review_status = "agent_rejected"
                rejected += 1

        metadata["reviewed_count"] = int(metadata.get("reviewed_count", 0)) + len(rows)
        metadata["approved_count"] = int(metadata.get("approved_count", 0)) + approved
        metadata["rejected_count"] = int(metadata.get("rejected_count", 0)) + rejected
        refresh_cost_forecast(metadata)
        run.usage_json = json.dumps(metadata, ensure_ascii=False)
        batch.status = "agent_reviewed"
        batch.reviewed_at = datetime.utcnow()
        if metadata["generated_count"] >= metadata["total_items"]:
            run.status = "completed"
            run.completed_at = datetime.utcnow()
        else:
            run.status = "ready"
        run.error_summary = ""
        db.commit()
        payload = run_status_payload(run, metadata, batch)
        payload.update({"batch_approved": approved, "batch_rejected": rejected})
        return jsonify(payload)
    except Exception as exc:
        db.rollback()
        run = db.get(TranslationRun, run_id)
        if run is not None:
            run.status = "awaiting_review"
            run.error_summary = f"{type(exc).__name__}: {exc}"[:2000]
            db.commit()
        return jsonify({"error": str(exc)}), HTTPStatus.BAD_GATEWAY
    finally:
        db.close()
        _GENERATE_LOCK.release()


@translation_workflow_blueprint.post("/admin/translations/<int:run_id>/review")
@admin_required
def review_translation_batch(run_id: int):
    db = get_session()
    try:
        run = load_workflow_run(db, run_id)
        if run.status != "awaiting_review" or not run.batches:
            abort(HTTPStatus.CONFLICT, description="No batch is awaiting review.")
        batch = run.batches[-1]
        snapshots = db.scalars(
            select(QuestionTranslationSnapshot).where(
                QuestionTranslationSnapshot.batch_id == batch.id,
                QuestionTranslationSnapshot.review_status == "pending",
            )
        ).all()
        decisions: dict[int, str] = {}
        for snapshot in snapshots:
            decision = request.form.get(f"decision_{snapshot.id}", "").strip()
            if decision not in {"approved", "rejected"}:
                flash("每一題都必須選擇核准或退回。", "error")
                return redirect(url_for("translation_workflow.translation_workflow_run", run_id=run.id))
            if decision == "approved" and snapshot.qa_status != "rule_passed":
                flash("QA 未通過的題目不能核准，請先退回。", "error")
                return redirect(url_for("translation_workflow.translation_workflow_run", run_id=run.id))
            decisions[snapshot.id] = decision

        metadata = parse_metadata(run.usage_json)
        overwrite = metadata.get("mode") == "overwrite"
        approved = 0
        rejected = 0
        for snapshot in snapshots:
            decision = decisions[snapshot.id]
            snapshot.review_status = decision
            snapshot.review_notes = request.form.get(f"notes_{snapshot.id}", "").strip()[:2000]
            snapshot.reviewed_at = datetime.utcnow()
            if decision == "approved":
                question = db.get(PracticeQuestion, snapshot.question_id)
                if question is None:
                    raise RuntimeError(f"Question no longer exists: {snapshot.question_id}")
                apply_candidate(
                    question,
                    json_object(snapshot.candidate_json),
                    overwrite=overwrite,
                    model=run.model,
                    run_id=run.id,
                )
                approved += 1
            else:
                rejected += 1

        metadata["reviewed_count"] = int(metadata.get("reviewed_count", 0)) + len(snapshots)
        metadata["approved_count"] = int(metadata.get("approved_count", 0)) + approved
        metadata["rejected_count"] = int(metadata.get("rejected_count", 0)) + rejected
        run.usage_json = json.dumps(metadata, ensure_ascii=False)
        batch.status = "reviewed"
        batch.reviewed_at = datetime.utcnow()
        if metadata["generated_count"] >= metadata["total_items"]:
            run.status = "completed"
            run.completed_at = datetime.utcnow()
        else:
            run.status = "ready"
        run.error_summary = ""
        db.commit()
        flash(f"第 {batch.batch_number} 批已審核：核准 {approved} 題、退回 {rejected} 題。", "success")
    finally:
        db.close()
    return redirect(url_for("translation_workflow.translation_workflow_run", run_id=run_id))


@translation_workflow_blueprint.post("/admin/translations/<int:run_id>/cancel")
@admin_required
def cancel_translation_workflow(run_id: int):
    db = get_session()
    try:
        run = load_workflow_run(db, run_id)
        if run.status in ACTIVE_STATUSES:
            run.status = "cancelled"
            run.completed_at = datetime.utcnow()
            db.commit()
            flash("翻譯任務已取消；已核准寫回的批次不會被回復。", "warning")
    finally:
        db.close()
    return redirect(url_for("translation_workflow.translation_workflow_home"))
