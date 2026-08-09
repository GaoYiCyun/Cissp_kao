from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta
from http import HTTPStatus
import json
from math import ceil
from pathlib import Path
from re import sub
from urllib.parse import urlsplit
from uuid import uuid4

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import selectinload
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_session
from .domain_map import DOMAINS, DOMAIN_NAME_BY_SLUG
from .models import (
    LearnerAccount,
    PracticeQuestion,
    QuestionBank,
    QuestionIssue,
    QuizAttempt,
    QuizAttemptItem,
    Source,
    Term,
    TranslationBenchmarkReview,
)
from .quiz import (
    ANSWER_MODE_OPTIONS,
    AUTO_DISABLE_ISSUE_TYPES,
    FOCUS_MODE_OPTIONS,
    HISTORY_WINDOW_OPTIONS,
    ISSUE_TYPE_OPTIONS,
    MISTAKE_SCOPE_OPTIONS,
    QUIZ_SOURCE_OPTIONS,
    STREAK_THRESHOLD_OPTIONS,
    VALID_ANSWER_KEYS,
    build_quiz_refs,
    build_pdf_quiz_refs,
    classify_practice_question_domain_slug,
    grade_quiz,
    hydrate_questions,
    practice_question_quiz_filters,
)
from .runtime import runtime_root
from .security import (
    admin_required,
    is_admin_configured,
    is_learner_authenticated,
    is_rate_limited,
    learner_required,
    rotate_csrf_token,
    verify_admin_password,
)
from .translation_benchmark_service import classify_row, list_reports, load_report, summarize_rows

main_blueprint = Blueprint("main", __name__)

VALID_HISTORY_WINDOW_VALUES = {item["value"] for item in HISTORY_WINDOW_OPTIONS}
VALID_MISTAKE_SCOPE_VALUES = {item["value"] for item in MISTAKE_SCOPE_OPTIONS}
VALID_STREAK_VALUES = {item["value"] for item in STREAK_THRESHOLD_OPTIONS}
VALID_ISSUE_TYPE_VALUES = {item["value"] for item in ISSUE_TYPE_OPTIONS}


def get_quiz_settings():
    source_mode = "pdf"
    answer_mode = request.args.get("answer_mode", "instant").strip() or "instant"
    focus_mode = request.args.get("focus", "random").strip() or "random"
    bank_slug = request.args.get("bank", "").strip() or None
    history_window_value = request.args.get("history_window", "all").strip() or "all"
    if history_window_value not in VALID_HISTORY_WINDOW_VALUES:
        history_window_value = "all"
    mistake_scope = request.args.get("mistake_scope", "strict").strip() or "strict"
    if mistake_scope not in VALID_MISTAKE_SCOPE_VALUES:
        mistake_scope = "strict"
    streak_value = request.args.get("streak", "0").strip() or "0"
    if streak_value not in VALID_STREAK_VALUES:
        streak_value = "0"
    try:
        quiz_size = int(request.args.get("count", current_app.config["QUIZ_SIZE"]))
    except (TypeError, ValueError):
        quiz_size = current_app.config["QUIZ_SIZE"]
    quiz_size = max(1, min(quiz_size, 30))
    return {
        "source_mode": source_mode,
        "source_label": "PDF 題庫",
        "answer_mode": answer_mode,
        "focus_mode": focus_mode,
        "bank_slug": bank_slug,
        "quiz_size": quiz_size,
        "history_window_value": history_window_value,
        "history_window_days": None if history_window_value == "all" else int(history_window_value),
        "mistake_scope": mistake_scope,
        "min_incorrect_streak": int(streak_value),
    }


def get_positive_int_arg(name: str, default: int) -> int:
    try:
        return max(int(request.args.get(name, default)), 1)
    except (TypeError, ValueError):
        return default


def get_positive_form_int(name: str) -> int:
    try:
        value = int(request.form.get(name, "0"))
    except (TypeError, ValueError):
        abort(HTTPStatus.BAD_REQUEST, description=f"Invalid {name}.")
    if value <= 0:
        abort(HTTPStatus.BAD_REQUEST, description=f"Invalid {name}.")
    return value


_QUIZ_BANKS_CACHE = None
_QUIZ_COUNT_CACHE = None
_QUIZ_CACHE_TIMESTAMP = 0.0
_QUIZ_CACHE_TTL = 300.0 # Cache database scan for 5 minutes

def get_quiz_option_data(db):
    global _QUIZ_BANKS_CACHE, _QUIZ_COUNT_CACHE, _QUIZ_CACHE_TIMESTAMP
    import time
    now = time.time()

    if _QUIZ_BANKS_CACHE is None or _QUIZ_COUNT_CACHE is None or (now - _QUIZ_CACHE_TIMESTAMP) > _QUIZ_CACHE_TTL:
        _QUIZ_BANKS_CACHE = db.scalars(
            select(QuestionBank)
            .join(PracticeQuestion, PracticeQuestion.bank_id == QuestionBank.id)
            .where(*practice_question_quiz_filters())
            .group_by(QuestionBank.id)
            .order_by(QuestionBank.name.asc())
        ).all()
        _QUIZ_COUNT_CACHE = (
            db.scalar(select(func.count()).select_from(PracticeQuestion).where(*practice_question_quiz_filters())) or 0
        )
        _QUIZ_CACHE_TIMESTAMP = now

    return {
        "domains": DOMAINS,
        "source_options": QUIZ_SOURCE_OPTIONS,
        "answer_mode_options": ANSWER_MODE_OPTIONS,
        "focus_mode_options": FOCUS_MODE_OPTIONS,
        "history_window_options": HISTORY_WINDOW_OPTIONS,
        "mistake_scope_options": MISTAKE_SCOPE_OPTIONS,
        "streak_threshold_options": STREAK_THRESHOLD_OPTIONS,
        "question_banks": _QUIZ_BANKS_CACHE,
        "quiz_ready_practice_questions": _QUIZ_COUNT_CACHE,
        "report_issue_options": ISSUE_TYPE_OPTIONS,
    }


def get_return_to(default_endpoint: str = "main.quiz") -> str:
    target = request.form.get("return_to", "").strip()
    if not target:
        return url_for(default_endpoint)

    return get_safe_redirect_target(target, default_endpoint)


def get_safe_redirect_target(target: str, default_endpoint: str) -> str:
    parsed = urlsplit(target)
    if parsed.scheme or parsed.netloc:
        return url_for(default_endpoint)

    return target


def describe_auth_next_target(target: str) -> dict | None:
    if not target:
        return None

    safe_target = get_safe_redirect_target(target, "main.index")
    analytics_path = url_for("main.analytics")
    batch_quiz_path = url_for("main.quiz")
    instant_quiz_path = url_for("main.quiz_instant")

    if safe_target.startswith(analytics_path):
        return {
            "label": "答題分析",
            "description": "登入後會直接帶你去個人分析頁，看弱點領域、常錯題與近期表現。",
        }
    if safe_target.startswith(instant_quiz_path):
        return {
            "label": "快速模式",
            "description": "登入完成後會回到快速模式，之後的新作答就能開始累積到個人歷程。",
        }
    if safe_target.startswith(batch_quiz_path):
        return {
            "label": "批次作答",
            "description": "登入完成後會回到完整作答模式，讓你做完一整輪再集中檢討。",
        }

    return {
        "label": "你原本要前往的頁面",
        "description": "登入完成後會自動帶你回到剛才的操作流程。",
    }


def build_auth_template_context(next_target: str, submitted_username: str = "") -> dict:
    return {
        "next_target": next_target,
        "submitted_username": submitted_username,
        "next_destination": describe_auth_next_target(next_target),
    }


def normalize_username(raw: str) -> str:
    value = sub(r"[^a-zA-Z0-9_-]+", "-", raw.strip().lower()).strip("-_")
    return value[:40]


def get_current_learner_id() -> int | None:
    learner_id = session.get("learner_account_id")
    try:
        return int(learner_id) if learner_id else None
    except (TypeError, ValueError):
        return None


def get_current_learner_username() -> str:
    return session.get("learner_key", "").strip()


def get_learner_key() -> str:
    return get_current_learner_username()


def learner_context() -> dict:
    return {
        "current_learner_key": get_current_learner_username(),
        "current_learner_id": get_current_learner_id(),
        "is_learner_authenticated": is_learner_authenticated(),
    }


def instant_quiz_personalization_enabled() -> bool:
    return is_learner_authenticated()


def normalize_instant_quiz_settings(settings: dict) -> dict:
    if instant_quiz_personalization_enabled():
        return settings

    normalized = dict(settings)
    normalized["focus_mode"] = "random"
    normalized["history_window_value"] = "all"
    normalized["history_window_days"] = None
    normalized["mistake_scope"] = "strict"
    normalized["min_incorrect_streak"] = 0
    return normalized


def clear_quiz_session_state() -> None:
    session.pop("batch_quiz_refs", None)
    session.pop("batch_quiz_settings", None)
    clear_instant_quiz_state()


def sign_in_learner(account: LearnerAccount) -> None:
    clear_quiz_session_state()
    session["learner_account_id"] = account.id
    session["learner_key"] = account.username
    session.permanent = True
    rotate_csrf_token()


def sign_out_learner() -> None:
    clear_quiz_session_state()
    session.pop("learner_account_id", None)
    session.pop("learner_key", None)
    rotate_csrf_token()


def instant_quiz_state_path(token: str):
    state_dir = runtime_root() / "instant_quiz_state"
    state_dir.mkdir(parents=True, exist_ok=True)
    return state_dir / f"{token}.json"


def load_instant_quiz_state() -> dict | None:
    token = session.get("instant_quiz_token", "").strip()
    if not token:
        return None

    path = instant_quiz_state_path(token)
    if not path.exists():
        session.pop("instant_quiz_token", None)
        return None

    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        session.pop("instant_quiz_token", None)
        return None


def save_instant_quiz_state(state: dict) -> None:
    token = session.get("instant_quiz_token", "").strip() or uuid4().hex
    session["instant_quiz_token"] = token
    instant_quiz_state_path(token).write_text(
        json.dumps(state, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )


def clear_instant_quiz_state() -> None:
    token = session.pop("instant_quiz_token", "").strip()
    if not token:
        return

    path = instant_quiz_state_path(token)
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass


@main_blueprint.app_context_processor
def inject_learner_context():
    return learner_context()


@main_blueprint.route("/login", methods=["GET", "POST"])
def user_login():
    if is_learner_authenticated():
        return redirect(url_for("main.index"))

    next_target = request.values.get("next", "").strip()
    submitted_username = ""
    if request.method == "POST":
        if is_rate_limited(
            "learner_auth",
            current_app.config["LEARNER_AUTH_RATE_LIMIT"],
            current_app.config["LEARNER_AUTH_RATE_WINDOW"],
        ):
            flash("登入嘗試次數過多，請稍後再試。", "error")
            return (
                render_template("user_login.html", **build_auth_template_context(next_target)),
                HTTPStatus.TOO_MANY_REQUESTS,
            )

        username = normalize_username(request.form.get("username", ""))
        submitted_username = username
        password = request.form.get("password", "")

        db = get_session()
        try:
            account = db.scalar(select(LearnerAccount).where(LearnerAccount.username == username))
            if account and check_password_hash(account.password_hash, password):
                account.last_login_at = datetime.utcnow()
                db.commit()
                sign_in_learner(account)
                flash(f"已登入帳號 {account.username}。", "success")
                return redirect(get_safe_redirect_target(next_target, "main.index") if next_target else url_for("main.index"))
        finally:
            db.close()

        flash("帳號或密碼錯誤。", "error")

    return render_template("user_login.html", **build_auth_template_context(next_target, submitted_username))


@main_blueprint.route("/register", methods=["GET", "POST"])
def user_register():
    if is_learner_authenticated():
        return redirect(url_for("main.index"))

    next_target = request.values.get("next", "").strip()
    submitted_username = ""
    if request.method == "POST":
        if is_rate_limited(
            "learner_auth",
            current_app.config["LEARNER_AUTH_RATE_LIMIT"],
            current_app.config["LEARNER_AUTH_RATE_WINDOW"],
        ):
            flash("註冊嘗試次數過多，請稍後再試。", "error")
            return (
                render_template("user_register.html", **build_auth_template_context(next_target)),
                HTTPStatus.TOO_MANY_REQUESTS,
            )

        username = normalize_username(request.form.get("username", ""))
        submitted_username = username
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if len(username) < 3:
            flash("帳號至少需要 3 個字元，只能使用英數、底線或連字號。", "error")
            return (
                render_template("user_register.html", **build_auth_template_context(next_target, submitted_username)),
                HTTPStatus.BAD_REQUEST,
            )
        if len(password) < 8:
            flash("密碼至少需要 8 個字元。", "error")
            return (
                render_template("user_register.html", **build_auth_template_context(next_target, submitted_username)),
                HTTPStatus.BAD_REQUEST,
            )
        if password != confirm_password:
            flash("兩次輸入的密碼不一致。", "error")
            return (
                render_template("user_register.html", **build_auth_template_context(next_target, submitted_username)),
                HTTPStatus.BAD_REQUEST,
            )

        db = get_session()
        try:
            existing = db.scalar(select(LearnerAccount.id).where(LearnerAccount.username == username))
            if existing:
                flash("這個帳號已經存在，請直接登入。", "error")
                return (
                    render_template("user_register.html", **build_auth_template_context(next_target, submitted_username)),
                    HTTPStatus.CONFLICT,
                )

            account = LearnerAccount(
                username=username,
                password_hash=generate_password_hash(password),
                last_login_at=datetime.utcnow(),
            )
            db.add(account)
            db.commit()
            db.refresh(account)
        finally:
            db.close()

        sign_in_learner(account)
        flash(f"帳號 {account.username} 已建立，之後系統會依這個帳號記錄你的答題結果。", "success")
        return redirect(get_safe_redirect_target(next_target, "main.index") if next_target else url_for("main.index"))

    return render_template("user_register.html", **build_auth_template_context(next_target, submitted_username))


@main_blueprint.route("/logout", methods=["POST"])
def user_logout():
    if is_learner_authenticated():
        sign_out_learner()
        flash("已登出學習帳號。", "success")
    return redirect(url_for("main.index"))


@main_blueprint.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if not is_admin_configured():
        abort(404)

    next_target = request.values.get("next", "").strip()
    if request.method == "POST":
        if is_rate_limited(
            "admin_login",
            current_app.config["ADMIN_LOGIN_RATE_LIMIT"],
            current_app.config["ADMIN_LOGIN_RATE_WINDOW"],
        ):
            flash("Too many login attempts. Try again later.", "error")
            return render_template("admin_login.html", next_target=next_target), HTTPStatus.TOO_MANY_REQUESTS

        password = request.form.get("password", "")
        if verify_admin_password(password):
            session.clear()
            session["is_admin_authenticated"] = True
            session.permanent = True
            rotate_csrf_token()
            flash("Admin access granted.", "success")
            if next_target:
                parsed = urlsplit(next_target)
                if not parsed.scheme and not parsed.netloc:
                    return redirect(next_target)
            return redirect(url_for("main.review_questions"))

        flash("Invalid admin password.", "error")

    return render_template("admin_login.html", next_target=next_target)


@main_blueprint.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.pop("is_admin_authenticated", None)
    rotate_csrf_token()
    flash("Admin session signed out.", "success")
    return redirect(url_for("main.index"))


def persist_quiz_attempt(db, settings: dict, graded_questions: list[dict]) -> QuizAttempt | None:
    if not graded_questions:
        return None

    attempt = QuizAttempt(
        learner_key=get_learner_key(),
        source_mode=settings.get("source_mode", "glossary"),
        answer_mode=settings.get("answer_mode", "batch"),
        focus_mode=settings.get("focus_mode", "random"),
        domain_slug=settings.get("domain_slug") or "",
        bank_slug=settings.get("bank_slug") or "",
        quiz_size=int(settings.get("quiz_size") or len(graded_questions)),
        total_questions=len(graded_questions),
        correct_answers=sum(1 for item in graded_questions if item.get("is_correct")),
    )
    db.add(attempt)
    db.flush()

    for question in graded_questions:
        db.add(
            QuizAttemptItem(
                attempt_id=attempt.id,
                question_kind=question.get("kind", "practice"),
                item_id=int(question.get("item_id") or 0),
                question_number=int(question.get("question_number") or 0),
                domain_slug=question.get("domain_slug", "") or "",
                bank_slug=question.get("bank_slug", "") or "",
                bank_label=question.get("bank_label", "") or "",
                selected_key=question.get("selected", "") or "",
                correct_key=question.get("correct_option_key", ""),
                is_correct=bool(question.get("is_correct")),
            )
        )

    db.commit()
    return attempt


def persist_instant_quiz_progress(
    db,
    settings: dict,
    graded_question: dict,
    *,
    attempt_id: int | None = None,
) -> QuizAttempt | None:
    if not graded_question:
        return None

    learner_key = get_learner_key()
    attempt = None
    if attempt_id:
        attempt = db.get(QuizAttempt, attempt_id)
        if attempt and attempt.learner_key != learner_key:
            attempt = None

    if attempt is None:
        attempt = QuizAttempt(
            learner_key=learner_key,
            source_mode=settings.get("source_mode", "pdf"),
            answer_mode="instant",
            focus_mode=settings.get("focus_mode", "random"),
            domain_slug=settings.get("domain_slug") or "",
            bank_slug=settings.get("bank_slug") or "",
            quiz_size=int(settings.get("quiz_size") or 1),
            total_questions=0,
            correct_answers=0,
        )
        db.add(attempt)
        db.flush()

    existing_item = db.scalar(
        select(QuizAttemptItem).where(
            QuizAttemptItem.attempt_id == attempt.id,
            QuizAttemptItem.question_kind == graded_question.get("kind", "practice"),
            QuizAttemptItem.item_id == int(graded_question.get("item_id") or 0),
        )
    )
    if existing_item:
        return attempt

    db.add(
        QuizAttemptItem(
            attempt_id=attempt.id,
            question_kind=graded_question.get("kind", "practice"),
            item_id=int(graded_question.get("item_id") or 0),
            question_number=int(graded_question.get("question_number") or 0),
            domain_slug=graded_question.get("domain_slug", "") or "",
            bank_slug=graded_question.get("bank_slug", "") or "",
            bank_label=graded_question.get("bank_label", "") or "",
            selected_key=graded_question.get("selected", "") or "",
            correct_key=graded_question.get("correct_option_key", ""),
            is_correct=bool(graded_question.get("is_correct")),
        )
    )
    attempt.total_questions += 1
    if graded_question.get("is_correct"):
        attempt.correct_answers += 1

    db.commit()
    return attempt


def build_feedback_question(question: dict, selected: str, *, is_uncertain: bool = False) -> dict:
    option_by_key = {item["key"]: item for item in question["options"]}
    selected_option = option_by_key.get(selected)
    options_with_state = []
    for option in question["options"]:
        options_with_state.append(
            {
                **option,
                "is_selected": option["key"] == selected,
                "is_correct_option": option["key"] == question["correct_option_key"],
            }
        )

    return {
        **question,
        "selected": selected,
        "selected_label_en": selected_option["label_en"] if selected_option else selected or "Unanswered",
        "selected_label_zh": selected_option["label_zh"] if selected_option else "",
        "options": options_with_state,
        "is_correct": selected == question["correct_option_key"],
        "is_uncertain": is_uncertain,
        "needs_review": (selected != question["correct_option_key"]) or is_uncertain,
    }


def answered_questions_from_refs(db, refs: list[dict], answers: dict[str, str]) -> list[dict]:
    if not refs or not answers:
        return []

    answered_tokens = set(answers.keys())
    questions = hydrate_questions(db, refs)
    return [question for question in questions if question["question_token"] in answered_tokens]


def apply_issue_report(item, issue_type: str, note: str) -> None:
    issue_tags = [part.strip() for part in (item.issue_summary or "").split(",") if part.strip()]
    if issue_type not in issue_tags:
        issue_tags.append(issue_type)
    item.issue_summary = ", ".join(issue_tags[:8])
    item.issue_count = int(item.issue_count or 0) + 1
    item.needs_review = True
    item.last_reported_at = datetime.utcnow()


def format_accuracy(correct: int, total: int) -> float:
    if total <= 0:
        return 0.0
    return round((correct / total) * 100, 1)


def build_result_counts(questions: list[dict]) -> dict[str, int]:
    incorrect_count = sum(1 for item in questions if not item.get("is_correct"))
    uncertain_count = sum(1 for item in questions if item.get("is_uncertain"))
    review_count = sum(1 for item in questions if item.get("needs_review"))
    return {
        "incorrect": incorrect_count,
        "uncertain": uncertain_count,
        "review": review_count,
    }


@main_blueprint.route("/")
def index():
    db = get_session()
    try:
        imported_practice_questions = db.scalar(select(func.count()).select_from(PracticeQuestion)) or 0
        quiz_ready_practice_questions = (
            db.scalar(select(func.count()).select_from(PracticeQuestion).where(*practice_question_quiz_filters())) or 0
        )
        question_bank_count = (
            db.scalar(
                select(func.count(func.distinct(QuestionBank.id)))
                .select_from(QuestionBank)
                .join(PracticeQuestion, PracticeQuestion.bank_id == QuestionBank.id)
                .where(*practice_question_quiz_filters())
            )
            or 0
        )
    finally:
        db.close()

    return render_template(
        "index.html",
        imported_practice_questions=imported_practice_questions,
        quiz_ready_practice_questions=quiz_ready_practice_questions,
        question_bank_count=question_bank_count,
        covered_domain_count=len(DOMAINS),
    )


@main_blueprint.route("/healthz")
def healthz():
    return {"status": "ok"}, HTTPStatus.OK


@main_blueprint.route("/learner/select", methods=["POST"])
def select_learner():
    flash("學習代號切換已停用，請改用帳號密碼登入。", "warning")
    return redirect(url_for("main.user_login"))


@main_blueprint.route("/study")
def study():
    search = request.args.get("q", "").strip()
    domain_slug = request.args.get("domain", "").strip()
    source_slug = request.args.get("source", "").strip()
    page = get_positive_int_arg("page", 1)
    per_page = 20

    db = get_session()
    try:
        stmt = select(Term, Source).join(Source, Term.source_id == Source.id).where(Term.is_disabled.is_(False))
        count_stmt = (
            select(func.count()).select_from(Term).join(Source, Term.source_id == Source.id).where(Term.is_disabled.is_(False))
        )

        filters = []
        if search:
            pattern = f"%{search}%"
            filters.append(
                or_(
                    Term.term.ilike(pattern),
                    Term.term_zh.ilike(pattern),
                    Term.definition.ilike(pattern),
                    Term.definition_zh.ilike(pattern),
                    Term.acronym_expansion.ilike(pattern),
                    Term.acronym_expansion_zh.ilike(pattern),
                    Term.synonyms_zh.ilike(pattern),
                    Term.related_terms_zh.ilike(pattern),
                    Term.authority.ilike(pattern),
                )
            )
        if domain_slug:
            filters.append(Term.domain_slug == domain_slug)
        if source_slug:
            filters.append(Source.slug == source_slug)

        for item in filters:
            stmt = stmt.where(item)
            count_stmt = count_stmt.where(item)

        total_count = db.scalar(count_stmt) or 0
        total_pages = max(ceil(total_count / per_page), 1)
        page = min(page, total_pages)
        rows = db.execute(stmt.order_by(Term.term.asc()).offset((page - 1) * per_page).limit(per_page)).all()
        sources = db.scalars(select(Source).order_by(Source.name.asc())).all()
    finally:
        db.close()

    return render_template(
        "study.html",
        rows=rows,
        domains=DOMAINS,
        domain_name_by_slug=DOMAIN_NAME_BY_SLUG,
        sources=sources,
        search=search,
        selected_domain=domain_slug,
        selected_source=source_slug,
        page=page,
        total_pages=total_pages,
        total_count=total_count,
    )


@main_blueprint.route("/quiz", methods=["GET", "POST"])
@learner_required
def quiz():
    db = get_session()
    try:
        option_data = get_quiz_option_data(db)

        if request.method == "POST":
            refs = session.get("batch_quiz_refs", [])
            if not refs:
                return redirect(url_for("main.quiz"))
            questions = hydrate_questions(db, refs)
            if not questions:
                flash("這一輪題目已失效或被標記待審核，已為你重新載入新的 PDF 題目。", "warning")
                session.pop("batch_quiz_refs", None)
                session.pop("batch_quiz_settings", None)
                return redirect(url_for("main.quiz", **request.args))
            submitted = {key.replace("q_", ""): value for key, value in request.form.items() if key.startswith("q_")}
            uncertain_tokens = {
                key.replace("uncertain_", "")
                for key, value in request.form.items()
                if key.startswith("uncertain_") and value == "1"
            }
            score, graded_questions = grade_quiz(questions, submitted, uncertain_tokens)
            persist_quiz_attempt(db, session.get("batch_quiz_settings", {}), graded_questions)
            return render_template(
                "quiz_result.html",
                score=score,
                total=len(graded_questions),
                questions=graded_questions,
                result_counts=build_result_counts(graded_questions),
                settings=session.get("batch_quiz_settings", {}),
                return_to=request.full_path,
                immersive_quiz=True,
                **option_data,
            )

        settings = get_quiz_settings()
        if settings["answer_mode"] == "instant":
            return redirect(url_for("main.quiz_instant", reset=1, **request.args))

        refs = build_quiz_refs(
            db,
            count=settings["quiz_size"],
            source_mode=settings["source_mode"],
            focus_mode=settings["focus_mode"],
            learner_key=get_learner_key(),
            bank_slug=settings["bank_slug"],
            history_window_days=settings["history_window_days"],
            min_incorrect_streak=settings["min_incorrect_streak"],
            mistake_scope=settings["mistake_scope"],
        )
        questions = hydrate_questions(db, refs)
        session["batch_quiz_refs"] = refs
        session["batch_quiz_settings"] = settings
        return render_template(
            "quiz.html",
            questions=questions,
            settings=settings,
            return_to=request.full_path,
            immersive_quiz=True,
            **option_data,
        )
    finally:
        db.close()


@main_blueprint.route("/quiz/instant", methods=["GET", "POST"])
def quiz_instant():
    db = get_session()
    try:
        option_data = get_quiz_option_data(db)
        state = load_instant_quiz_state()

        if request.method == "POST":
            if not state:
                return redirect(url_for("main.quiz_instant"))

            action = request.form.get("action", "answer")
            refs = state["refs"]
            if action == "finish":
                state["index"] = len(refs)
                save_instant_quiz_state(state)
                return redirect(url_for("main.quiz_instant"))
            if state["index"] >= len(refs):
                return redirect(url_for("main.quiz_instant"))

            current_question = hydrate_questions(db, [refs[state["index"]]])
            if not current_question:
                flash("目前這題已被標記或停用，系統已略過。", "warning")
                state["index"] += 1
                save_instant_quiz_state(state)
                return redirect(url_for("main.quiz_instant"))

            current_question = current_question[0]
            token = current_question["question_token"]

            if action == "answer":
                selected = request.form.get(f"q_{token}", "")
                is_uncertain = request.form.get(f"uncertain_{token}") == "1"
                answers = state.setdefault("answers", {})
                uncertain_tokens = set(state.get("uncertain_tokens", []))
                if token not in answers:
                    answers[token] = selected
                    if is_uncertain:
                        uncertain_tokens.add(token)
                    else:
                        uncertain_tokens.discard(token)
                    state["uncertain_tokens"] = sorted(uncertain_tokens)
                    if selected == current_question["correct_option_key"]:
                        state["score"] = state.get("score", 0) + 1
                    if instant_quiz_personalization_enabled():
                        _, graded_questions = grade_quiz(
                            [current_question],
                            {token: selected},
                            {token} if is_uncertain else set(),
                        )
                        attempt = persist_instant_quiz_progress(
                            db,
                            state["settings"],
                            graded_questions[0] if graded_questions else {},
                            attempt_id=state.get("recorded_attempt_id"),
                        )
                        if attempt:
                            state["recorded_attempt_id"] = attempt.id
                    save_instant_quiz_state(state)

                option_by_key = {item["key"]: item for item in current_question["options"]}
                selected_option = option_by_key.get(answers.get(token, ""))
                uncertain_tokens = set(state.get("uncertain_tokens", []))
                options_with_state = []
                for option in current_question["options"]:
                    options_with_state.append(
                        {
                            **option,
                            "is_selected": option["key"] == answers.get(token, ""),
                            "is_correct_option": option["key"] == current_question["correct_option_key"],
                        }
                    )

                show_question = {
                    **current_question,
                    "selected": answers.get(token, ""),
                    "selected_label_en": selected_option["label_en"] if selected_option else answers.get(token, "未作答"),
                    "selected_label_zh": selected_option["label_zh"] if selected_option else "",
                    "options": options_with_state,
                    "is_correct": answers.get(token, "") == current_question["correct_option_key"],
                    "is_uncertain": token in uncertain_tokens,
                    "needs_review": (answers.get(token, "") != current_question["correct_option_key"]) or token in uncertain_tokens,
                }
                return render_template(
                    "quiz_instant.html",
                    current_question=show_question,
                    question_index=state["index"] + 1,
                    total_questions=len(refs),
                    answered_count=len(answers),
                    current_score=state.get("score", 0),
                    show_feedback=True,
                    settings=state["settings"],
                    return_to=request.full_path,
                    immersive_quiz=True,
                    **option_data,
                )

            if action == "next":
                state["index"] += 1
                save_instant_quiz_state(state)
                return redirect(url_for("main.quiz_instant"))

        settings = get_quiz_settings()
        settings = normalize_instant_quiz_settings(settings)
        needs_reset = request.args.get("reset") == "1"
        if needs_reset or not state:
            clear_instant_quiz_state()
            refs = build_pdf_quiz_refs(
                db,
                count=settings["quiz_size"],
                focus_mode=settings["focus_mode"],
                learner_key=get_learner_key(),
                bank_slug=settings["bank_slug"],
                history_window_days=settings["history_window_days"],
                min_incorrect_streak=settings["min_incorrect_streak"],
                mistake_scope=settings["mistake_scope"],
            )
            state = {
                "refs": refs,
                "index": 0,
                "score": 0,
                "answers": {},
                "settings": settings,
            }
            save_instant_quiz_state(state)
        else:
            settings = state["settings"]

        refs = state["refs"]
        answers = state.get("answers", {})
        uncertain_tokens = set(state.get("uncertain_tokens", []))
        if not refs:
            return render_template(
                "quiz_instant.html",
                current_question=None,
                question_index=0,
                total_questions=0,
                answered_count=0,
                current_score=state.get("score", 0),
                show_feedback=False,
                settings=settings,
                return_to=request.full_path,
                immersive_quiz=True,
                **option_data,
            )

        if state["index"] >= len(refs):
            questions = answered_questions_from_refs(db, refs, answers)
            score, graded_questions = grade_quiz(questions, answers, uncertain_tokens)
            if instant_quiz_personalization_enabled() and not state.get("recorded_attempt_id"):
                attempt = persist_quiz_attempt(db, settings, graded_questions)
                state["recorded_attempt_id"] = attempt.id if attempt else 0
                save_instant_quiz_state(state)
            return render_template(
                "quiz_result.html",
                score=score,
                total=len(graded_questions),
                questions=graded_questions,
                result_counts=build_result_counts(graded_questions),
                settings=settings,
                return_to=request.full_path,
                immersive_quiz=True,
                **option_data,
            )

        current_question = hydrate_questions(db, [refs[state["index"]]])
        if not current_question:
            state["index"] += 1
            save_instant_quiz_state(state)
            return redirect(url_for("main.quiz_instant"))

        selected = answers.get(current_question[0]["question_token"], "")
        if selected:
            return render_template(
                "quiz_instant.html",
                current_question=build_feedback_question(
                    current_question[0],
                    selected,
                    is_uncertain=current_question[0]["question_token"] in uncertain_tokens,
                ),
                question_index=state["index"] + 1,
                total_questions=len(refs),
                answered_count=len(answers),
                current_score=state.get("score", 0),
                show_feedback=True,
                settings=settings,
                return_to=request.full_path,
                immersive_quiz=True,
                **option_data,
            )

        return render_template(
            "quiz_instant.html",
            current_question=current_question[0],
            question_index=state["index"] + 1,
            total_questions=len(refs),
            answered_count=len(answers),
            current_score=state.get("score", 0),
            show_feedback=False,
            settings=settings,
            return_to=request.full_path,
            immersive_quiz=True,
            **option_data,
        )
    finally:
        db.close()


@main_blueprint.route("/quiz/report", methods=["POST"])
def report_question():
    if is_rate_limited(
        "report_question",
        current_app.config["REPORT_RATE_LIMIT"],
        current_app.config["REPORT_RATE_WINDOW"],
    ):
        abort(HTTPStatus.TOO_MANY_REQUESTS, description="Too many reports from this client.")

    question_kind = request.form.get("question_kind", "").strip()
    issue_type = request.form.get("issue_type", "").strip()
    note = request.form.get("note", "").strip()[:1000]

    try:
        item_id = int(request.form.get("item_id", "0"))
    except ValueError:
        item_id = 0

    if question_kind not in {"practice", "glossary"} or item_id <= 0 or issue_type not in VALID_ISSUE_TYPE_VALUES:
        flash("回報資料不完整，請重新提交。", "error")
        return redirect(get_return_to())

    db = get_session()
    try:
        item = db.get(PracticeQuestion if question_kind == "practice" else Term, item_id)
        if item is None:
            flash("找不到要回報的題目。", "error")
            return redirect(get_return_to())

        db.add(
            QuestionIssue(
                question_kind=question_kind,
                item_id=item_id,
                issue_type=issue_type,
                note=note,
            )
        )
        apply_issue_report(item, issue_type, note)
        if question_kind == "practice" and issue_type in AUTO_DISABLE_ISSUE_TYPES:
            item.is_disabled = True
        db.commit()
    finally:
        db.close()

    flash("已收到回報。這題會先進入待審核流程，之後不會再被抽進測驗。", "success")
    return redirect(get_return_to())


@main_blueprint.route("/analytics")
@learner_required
def analytics():
    learner_key = get_learner_key()
    source_label_map = {item["value"]: item["label"] for item in QUIZ_SOURCE_OPTIONS}
    focus_label_map = {item["value"]: item["label"] for item in FOCUS_MODE_OPTIONS}
    recent_cutoff = datetime.utcnow() - timedelta(days=30)

    def build_domain_rows(buckets: dict[str, dict]) -> list[dict]:
        rows = [
            {
                "slug": slug,
                "label": DOMAIN_NAME_BY_SLUG.get(slug, slug),
                "total": bucket["total"],
                "correct": bucket["correct"],
                "accuracy": format_accuracy(bucket["correct"], bucket["total"]),
            }
            for slug, bucket in buckets.items()
            if bucket["total"] > 0
        ]
        rows.sort(key=lambda row: (row["accuracy"], -row["total"], row["label"]))
        return rows

    def add_bucket(buckets: dict[str, dict], slug: str, total: int, correct: int) -> None:
        if not slug:
            return
        bucket = buckets[slug]
        bucket["total"] += total
        bucket["correct"] += correct

    db = get_session()
    try:
        attempt_rows = db.execute(
            select(
                QuizAttempt.source_mode,
                QuizAttempt.focus_mode,
                func.count(QuizAttempt.id).label("attempts"),
                func.coalesce(func.sum(QuizAttempt.total_questions), 0).label("total"),
                func.coalesce(func.sum(QuizAttempt.correct_answers), 0).label("correct"),
            )
            .where(
                QuizAttempt.learner_key == learner_key,
                QuizAttempt.source_mode == "pdf",
            )
            .group_by(QuizAttempt.source_mode, QuizAttempt.focus_mode)
        ).all()

        recent_attempt_rows_raw = db.execute(
            select(QuizAttempt)
            .where(
                QuizAttempt.learner_key == learner_key,
                QuizAttempt.source_mode == "pdf",
            )
            .order_by(QuizAttempt.created_at.desc())
            .limit(12)
        ).scalars().all()

        summary_row = db.execute(
            select(
                func.count(QuizAttemptItem.id).label("total_questions_answered"),
                func.coalesce(
                    func.sum(case((QuizAttemptItem.is_correct.is_(True), 1), else_=0)),
                    0,
                ).label("total_correct"),
            )
            .select_from(QuizAttemptItem)
            .join(QuizAttempt, QuizAttemptItem.attempt_id == QuizAttempt.id)
            .where(
                QuizAttempt.learner_key == learner_key,
                QuizAttempt.source_mode == "pdf",
                QuizAttemptItem.question_kind == "practice",
            )
        ).one()

        recent_summary_row = db.execute(
            select(
                func.count(QuizAttemptItem.id).label("total_questions"),
                func.coalesce(
                    func.sum(case((QuizAttemptItem.is_correct.is_(True), 1), else_=0)),
                    0,
                ).label("correct_questions"),
            )
            .select_from(QuizAttemptItem)
            .join(QuizAttempt, QuizAttemptItem.attempt_id == QuizAttempt.id)
            .where(
                QuizAttempt.learner_key == learner_key,
                QuizAttempt.source_mode == "pdf",
                QuizAttemptItem.question_kind == "practice",
                QuizAttemptItem.created_at >= recent_cutoff,
            )
        ).one()

        domain_rows_raw = db.execute(
            select(
                QuizAttemptItem.domain_slug,
                QuizAttemptItem.question_kind,
                func.count(QuizAttemptItem.id).label("total"),
                func.coalesce(
                    func.sum(case((QuizAttemptItem.is_correct.is_(True), 1), else_=0)),
                    0,
                ).label("correct"),
            )
            .select_from(QuizAttemptItem)
            .join(QuizAttempt, QuizAttemptItem.attempt_id == QuizAttempt.id)
            .where(
                QuizAttempt.learner_key == learner_key,
                QuizAttempt.source_mode == "pdf",
                QuizAttemptItem.domain_slug != "",
            )
            .group_by(QuizAttemptItem.domain_slug, QuizAttemptItem.question_kind)
        ).all()

        recent_domain_rows_raw = db.execute(
            select(
                QuizAttemptItem.domain_slug,
                QuizAttemptItem.question_kind,
                func.count(QuizAttemptItem.id).label("total"),
                func.coalesce(
                    func.sum(case((QuizAttemptItem.is_correct.is_(True), 1), else_=0)),
                    0,
                ).label("correct"),
            )
            .select_from(QuizAttemptItem)
            .join(QuizAttempt, QuizAttemptItem.attempt_id == QuizAttempt.id)
            .where(
                QuizAttempt.learner_key == learner_key,
                QuizAttempt.source_mode == "pdf",
                QuizAttemptItem.domain_slug != "",
                QuizAttemptItem.created_at >= recent_cutoff,
            )
            .group_by(QuizAttemptItem.domain_slug, QuizAttemptItem.question_kind)
        ).all()

        missing_domain_rows = db.execute(
            select(
                QuizAttemptItem.item_id,
                func.count(QuizAttemptItem.id).label("total"),
                func.coalesce(
                    func.sum(case((QuizAttemptItem.is_correct.is_(True), 1), else_=0)),
                    0,
                ).label("correct"),
            )
            .select_from(QuizAttemptItem)
            .join(QuizAttempt, QuizAttemptItem.attempt_id == QuizAttempt.id)
            .where(
                QuizAttempt.learner_key == learner_key,
                QuizAttempt.source_mode == "pdf",
                QuizAttemptItem.question_kind == "practice",
                QuizAttemptItem.domain_slug == "",
            )
            .group_by(QuizAttemptItem.item_id)
        ).all()

        recent_missing_domain_rows = db.execute(
            select(
                QuizAttemptItem.item_id,
                func.count(QuizAttemptItem.id).label("total"),
                func.coalesce(
                    func.sum(case((QuizAttemptItem.is_correct.is_(True), 1), else_=0)),
                    0,
                ).label("correct"),
            )
            .select_from(QuizAttemptItem)
            .join(QuizAttempt, QuizAttemptItem.attempt_id == QuizAttempt.id)
            .where(
                QuizAttempt.learner_key == learner_key,
                QuizAttempt.source_mode == "pdf",
                QuizAttemptItem.question_kind == "practice",
                QuizAttemptItem.domain_slug == "",
                QuizAttemptItem.created_at >= recent_cutoff,
            )
            .group_by(QuizAttemptItem.item_id)
        ).all()

        bank_rows_raw = db.execute(
            select(
                QuizAttemptItem.bank_slug,
                func.max(QuizAttemptItem.bank_label).label("label"),
                func.count(QuizAttemptItem.id).label("total"),
                func.coalesce(
                    func.sum(case((QuizAttemptItem.is_correct.is_(True), 1), else_=0)),
                    0,
                ).label("correct"),
            )
            .select_from(QuizAttemptItem)
            .join(QuizAttempt, QuizAttemptItem.attempt_id == QuizAttempt.id)
            .where(
                QuizAttempt.learner_key == learner_key,
                QuizAttempt.source_mode == "pdf",
                QuizAttemptItem.question_kind == "practice",
                QuizAttemptItem.bank_slug != "",
            )
            .group_by(QuizAttemptItem.bank_slug)
        ).all()

        most_missed_raw = db.execute(
            select(
                QuizAttemptItem.question_kind,
                QuizAttemptItem.item_id,
                func.count(QuizAttemptItem.id).label("seen"),
                func.coalesce(
                    func.sum(case((QuizAttemptItem.is_correct.is_(True), 0), else_=1)),
                    0,
                ).label("incorrect"),
                func.max(QuizAttemptItem.question_number).label("question_number"),
                func.max(QuizAttemptItem.bank_label).label("bank_label"),
                func.max(QuizAttemptItem.created_at).label("last_seen"),
            )
            .select_from(QuizAttemptItem)
            .join(QuizAttempt, QuizAttemptItem.attempt_id == QuizAttempt.id)
            .where(
                QuizAttempt.learner_key == learner_key,
                QuizAttempt.source_mode == "pdf",
            )
            .group_by(QuizAttemptItem.question_kind, QuizAttemptItem.item_id)
            .having(func.coalesce(func.sum(case((QuizAttemptItem.is_correct.is_(True), 0), else_=1)), 0) > 0)
            .order_by(
                func.coalesce(func.sum(case((QuizAttemptItem.is_correct.is_(True), 0), else_=1)), 0).desc(),
                func.count(QuizAttemptItem.id).desc(),
                QuizAttemptItem.question_number.asc(),
            )
            .limit(12)
        ).all()

        missing_ids = {row.item_id for row in missing_domain_rows} | {row.item_id for row in recent_missing_domain_rows}
        practice_questions = {
            item.id: item
            for item in db.scalars(select(PracticeQuestion).where(PracticeQuestion.id.in_(missing_ids))).all()
        } if missing_ids else {}

        missed_practice_ids = {row.item_id for row in most_missed_raw if row.question_kind == "practice"}
        missed_glossary_ids = {row.item_id for row in most_missed_raw if row.question_kind == "glossary"}
        practice_missed_questions = {
            item.id: item
            for item in db.scalars(select(PracticeQuestion).where(PracticeQuestion.id.in_(missed_practice_ids))).all()
        } if missed_practice_ids else {}
        glossary_terms = {
            item.id: item
            for item in db.scalars(select(Term).where(Term.id.in_(missed_glossary_ids))).all()
        } if missed_glossary_ids else {}
    finally:
        db.close()

    source_buckets: dict[str, dict] = defaultdict(lambda: {"attempts": 0, "total": 0, "correct": 0})
    focus_buckets: dict[str, dict] = defaultdict(lambda: {"attempts": 0, "total": 0, "correct": 0})
    for row in attempt_rows:
        source_bucket = source_buckets[row.source_mode]
        source_bucket["attempts"] += int(row.attempts or 0)
        source_bucket["total"] += int(row.total or 0)
        source_bucket["correct"] += int(row.correct or 0)

        focus_bucket = focus_buckets[row.focus_mode]
        focus_bucket["attempts"] += int(row.attempts or 0)
        focus_bucket["total"] += int(row.total or 0)
        focus_bucket["correct"] += int(row.correct or 0)

    domain_buckets: dict[str, dict] = defaultdict(lambda: {"total": 0, "correct": 0})
    recent_domain_buckets: dict[str, dict] = defaultdict(lambda: {"total": 0, "correct": 0})
    glossary_domain_buckets: dict[str, dict] = defaultdict(lambda: {"total": 0, "correct": 0})
    practice_domain_buckets: dict[str, dict] = defaultdict(lambda: {"total": 0, "correct": 0})

    for row in domain_rows_raw:
        add_bucket(domain_buckets, row.domain_slug, int(row.total or 0), int(row.correct or 0))
        if row.question_kind == "glossary":
            add_bucket(glossary_domain_buckets, row.domain_slug, int(row.total or 0), int(row.correct or 0))
        else:
            add_bucket(practice_domain_buckets, row.domain_slug, int(row.total or 0), int(row.correct or 0))

    for row in recent_domain_rows_raw:
        add_bucket(recent_domain_buckets, row.domain_slug, int(row.total or 0), int(row.correct or 0))

    practice_domain_by_id = {
        item_id: classify_practice_question_domain_slug(question)
        for item_id, question in practice_questions.items()
    }

    for row in missing_domain_rows:
        slug = practice_domain_by_id.get(row.item_id, "")
        if not slug:
            continue
        add_bucket(domain_buckets, slug, int(row.total or 0), int(row.correct or 0))
        add_bucket(practice_domain_buckets, slug, int(row.total or 0), int(row.correct or 0))

    for row in recent_missing_domain_rows:
        slug = practice_domain_by_id.get(row.item_id, "")
        if not slug:
            continue
        add_bucket(recent_domain_buckets, slug, int(row.total or 0), int(row.correct or 0))

    bank_buckets: dict[str, dict] = defaultdict(lambda: {"label": "", "total": 0, "correct": 0})
    for row in bank_rows_raw:
        bucket = bank_buckets[row.bank_slug]
        bucket["label"] = row.label or row.bank_slug
        bucket["total"] += int(row.total or 0)
        bucket["correct"] += int(row.correct or 0)

    question_buckets: dict[tuple[str, int], dict] = defaultdict(lambda: {"seen": 0, "incorrect": 0, "question_number": 0, "bank_label": "", "last_seen": None})
    for row in most_missed_raw:
        question_buckets[(row.question_kind, row.item_id)] = {
            "seen": int(row.seen or 0),
            "incorrect": int(row.incorrect or 0),
            "question_number": int(row.question_number or 0),
            "bank_label": row.bank_label or "",
            "last_seen": row.last_seen,
        }

    domain_rows = build_domain_rows(domain_buckets)
    recent_domain_rows = build_domain_rows(recent_domain_buckets)
    glossary_domain_rows = build_domain_rows(glossary_domain_buckets)
    practice_domain_rows = build_domain_rows(practice_domain_buckets)

    bank_rows = [
        {
            "slug": slug,
            "label": bucket["label"] or slug,
            "total": bucket["total"],
            "correct": bucket["correct"],
            "accuracy": format_accuracy(bucket["correct"], bucket["total"]),
        }
        for slug, bucket in bank_buckets.items()
    ]
    bank_rows.sort(key=lambda item: (item["accuracy"], -item["total"], item["label"]))

    ranked_questions = sorted(
        [item for item in question_buckets.items() if item[1]["incorrect"] > 0],
        key=lambda item: (-item[1]["incorrect"], -item[1]["seen"], item[1]["question_number"]),
    )[:12]
    most_missed_rows = []
    for (question_kind, item_id), bucket in ranked_questions:
        if question_kind == "practice":
            question = practice_missed_questions.get(item_id)
            title = f"{bucket['bank_label']} / Q{bucket['question_number']}"
            prompt = (question.prompt if question else "")[:180]
        else:
            term = glossary_terms.get(item_id)
            title = term.term if term else f"術語 #{item_id}"
            prompt = ((term.definition if term else "") or "")[:180]
        most_missed_rows.append(
            {
                "title": title,
                "prompt": prompt,
                "incorrect": bucket["incorrect"],
                "seen": bucket["seen"],
                "accuracy": format_accuracy(bucket["seen"] - bucket["incorrect"], bucket["seen"]),
            }
        )

    recent_attempt_rows = [
        {
            "created_at": item.created_at,
            "source_label": source_label_map.get(item.source_mode, item.source_mode),
            "focus_label": focus_label_map.get(item.focus_mode, item.focus_mode),
            "score_text": f"{item.correct_answers} / {item.total_questions}",
            "accuracy": format_accuracy(item.correct_answers, item.total_questions),
        }
        for item in recent_attempt_rows_raw
    ]

    source_rows = [
        {
            "label": source_label_map.get(key, key),
            "attempts": value["attempts"],
            "accuracy": format_accuracy(value["correct"], value["total"]),
            "total": value["total"],
        }
        for key, value in source_buckets.items()
    ]
    source_rows.sort(key=lambda item: (-item["accuracy"], -item["attempts"], item["label"]))

    focus_rows = [
        {
            "label": focus_label_map.get(key, key),
            "attempts": value["attempts"],
            "accuracy": format_accuracy(value["correct"], value["total"]),
            "total": value["total"],
        }
        for key, value in focus_buckets.items()
    ]
    focus_rows.sort(key=lambda item: (-item["accuracy"], -item["attempts"], item["label"]))

    total_attempts = sum(item["attempts"] for item in source_rows)
    total_questions_answered = int(summary_row.total_questions_answered or 0)
    total_correct = int(summary_row.total_correct or 0)
    recent_questions_total = int(recent_summary_row.total_questions or 0)
    recent_questions_correct = int(recent_summary_row.correct_questions or 0)
    recent_30_accuracy = format_accuracy(recent_questions_correct, recent_questions_total)

    lifetime_accuracy = format_accuracy(total_correct, total_questions_answered)
    recent_accuracy = format_accuracy(recent_questions_correct, recent_questions_total)

    suggested_focus = []
    if domain_rows:
        suggested_focus.append(f"術語題庫目前最弱的領域是 {domain_rows[0]['label']}，正確率 {domain_rows[0]['accuracy']}%。")
    if bank_rows:
        suggested_focus.append(f"PDF 題庫目前最弱的題庫是 {bank_rows[0]['label']}，正確率 {bank_rows[0]['accuracy']}%。")
    if most_missed_rows:
        suggested_focus.append(f"最常錯的題目是 {most_missed_rows[0]['title']}，累計答錯 {most_missed_rows[0]['incorrect']} 次。")

    momentum = round(recent_30_accuracy - lifetime_accuracy, 1)
    if lifetime_accuracy >= 80:
        health_label = "穩定拉分"
        health_note = "整體正確率已經在穩定區間，現在要避免弱點反覆失分。"
    elif lifetime_accuracy >= 65:
        health_label = "正在成形"
        health_note = "基礎節奏已經建立，但弱項和常錯題還需要持續壓縮。"
    else:
        health_label = "需要集中補強"
        health_note = "先不要平均用力，優先把錯題密度最高的題目與領域補起來。"

    if momentum >= 5:
        momentum_label = "近期狀態升溫"
    elif momentum <= -5:
        momentum_label = "近期表現下滑"
    else:
        momentum_label = "近期表現持平"

    weakest_domain = practice_domain_rows[0] if practice_domain_rows else None
    strongest_domain = practice_domain_rows[-1] if practice_domain_rows else None
    weakest_bank = bank_rows[0] if bank_rows else None
    strongest_bank = bank_rows[-1] if bank_rows else None

    if most_missed_rows:
        next_action = {
            "title": "先拉回最近常錯題",
            "detail": f"優先重做 {most_missed_rows[0]['title']} 這類高失分題，修正速度最快。",
            "href": url_for("main.quiz", focus="frequent_mistakes", history_window="30"),
            "cta": "練最近常錯題",
        }
    elif weakest_domain:
        next_action = {
            "title": "先補最弱 Domain",
            "detail": f"目前最弱的是 {weakest_domain['label']}，先集中補這塊比隨機刷題更有效。",
            "href": url_for("main.quiz", focus="weak_areas"),
            "cta": "練弱項",
        }
    else:
        next_action = {
            "title": "先完成一輪基準測驗",
            "detail": "先累積足夠作答資料，儀表板之後才會開始提供更具體的建議。",
            "href": url_for("main.quiz"),
            "cta": "開始測驗",
        }

    return render_template(
        "analytics.html",
        summary={
            "total_attempts": total_attempts,
            "total_questions_answered": total_questions_answered,
            "lifetime_accuracy": lifetime_accuracy,
            "recent_accuracy": recent_accuracy,
            "recent_30_accuracy": recent_30_accuracy,
        },
        dashboard={
            "health_label": health_label,
            "health_note": health_note,
            "momentum": momentum,
            "momentum_label": momentum_label,
            "active_strategies": len(focus_rows),
            "tracked_domains": len(practice_domain_rows),
            "weakest_domain": weakest_domain,
            "strongest_domain": strongest_domain,
            "weakest_bank": weakest_bank,
            "strongest_bank": strongest_bank,
            "next_action": next_action,
        },
        source_rows=source_rows,
        focus_rows=focus_rows,
        domain_rows=domain_rows[:8],
        recent_domain_rows=recent_domain_rows[:8],
        glossary_domain_rows=glossary_domain_rows[:8],
        practice_domain_rows=practice_domain_rows[:8],
        bank_rows=bank_rows[:8],
        most_missed_rows=most_missed_rows,
        recent_attempt_rows=recent_attempt_rows,
        suggested_focus=suggested_focus,
    )


@main_blueprint.route("/review/questions")
@admin_required
def review_questions():
    search = request.args.get("q", "").strip()
    status = request.args.get("status", "open").strip() or "open"
    bank_slug = request.args.get("bank", "").strip()
    page = get_positive_int_arg("page", 1)
    per_page = 10

    db = get_session()
    try:
        stmt = select(PracticeQuestion).join(QuestionBank)
        count_stmt = select(func.count()).select_from(PracticeQuestion).join(QuestionBank)

        filters = []
        if status == "open":
            filters.append(or_(PracticeQuestion.needs_review.is_(True), PracticeQuestion.is_disabled.is_(True)))
        elif status == "disabled":
            filters.append(PracticeQuestion.is_disabled.is_(True))
        elif status == "reviewed":
            filters.extend(
                [
                    PracticeQuestion.issue_count > 0,
                    PracticeQuestion.needs_review.is_(False),
                    PracticeQuestion.is_disabled.is_(False),
                ]
            )

        if bank_slug:
            filters.append(QuestionBank.slug == bank_slug)
        if search:
            pattern = f"%{search}%"
            filters.append(
                or_(
                    PracticeQuestion.prompt.ilike(pattern),
                    PracticeQuestion.prompt_zh.ilike(pattern),
                    PracticeQuestion.explanation.ilike(pattern),
                    PracticeQuestion.explanation_zh.ilike(pattern),
                    PracticeQuestion.detailed_explanation.ilike(pattern),
                    PracticeQuestion.detailed_explanation_zh.ilike(pattern),
                    PracticeQuestion.option_a_explanation.ilike(pattern),
                    PracticeQuestion.option_b_explanation.ilike(pattern),
                    PracticeQuestion.option_c_explanation.ilike(pattern),
                    PracticeQuestion.option_d_explanation.ilike(pattern),
                    PracticeQuestion.option_a_explanation_zh.ilike(pattern),
                    PracticeQuestion.option_b_explanation_zh.ilike(pattern),
                    PracticeQuestion.option_c_explanation_zh.ilike(pattern),
                    PracticeQuestion.option_d_explanation_zh.ilike(pattern),
                    PracticeQuestion.source_reference.ilike(pattern),
                    QuestionBank.name.ilike(pattern),
                )
            )

        for item in filters:
            stmt = stmt.where(item)
            count_stmt = count_stmt.where(item)

        total_count = db.scalar(count_stmt) or 0
        total_pages = max(ceil(total_count / per_page), 1)
        page = min(page, total_pages)

        questions = db.scalars(
            stmt.options(selectinload(PracticeQuestion.bank)).order_by(
                PracticeQuestion.is_disabled.desc(),
                PracticeQuestion.needs_review.desc(),
                PracticeQuestion.issue_count.desc(),
                PracticeQuestion.last_reported_at.desc().nullslast(),
                PracticeQuestion.question_number.asc(),
            )
            .offset((page - 1) * per_page)
            .limit(per_page)
        ).all()
        banks = db.scalars(select(QuestionBank).order_by(QuestionBank.name.asc())).all()

        question_ids = [item.id for item in questions]
        issues = (
            db.scalars(
                select(QuestionIssue)
                .where(
                    QuestionIssue.question_kind == "practice",
                    QuestionIssue.item_id.in_(question_ids),
                )
                .order_by(QuestionIssue.created_at.desc())
            ).all()
            if question_ids
            else []
        )
    finally:
        db.close()

    issues_by_item_id: dict[int, list[QuestionIssue]] = defaultdict(list)
    for issue in issues:
        if len(issues_by_item_id[issue.item_id]) < 5:
            issues_by_item_id[issue.item_id].append(issue)

    return render_template(
        "review_questions.html",
        questions=questions,
        issues_by_item_id=issues_by_item_id,
        question_banks=banks,
        report_issue_options=ISSUE_TYPE_OPTIONS,
        search=search,
        status=status,
        selected_bank=bank_slug,
        page=page,
        total_pages=total_pages,
        total_count=total_count,
    )


def benchmark_reports_dir() -> Path:
    return runtime_root() / "data"


def list_translation_benchmark_reports() -> list[dict]:
    return list_reports(benchmark_reports_dir())


def load_translation_benchmark_report(report_name: str) -> dict | None:
    return load_report(benchmark_reports_dir(), report_name)


def classify_benchmark_row(row: dict) -> str:
    return classify_row(row)


def summarize_translation_benchmark_rows(rows: list[dict]) -> dict[str, int]:
    return summarize_rows(rows)


@main_blueprint.route("/review/translation-benchmarks")
@admin_required
def translation_benchmarks():
    available_reports = list_translation_benchmark_reports()
    if not available_reports:
        flash("找不到翻譯 benchmark 報告。請先執行 sample benchmark。", "warning")
        return render_template(
            "translation_benchmarks.html",
            available_reports=[],
            report=None,
            rows=[],
            status="all",
            search="",
            page=1,
            total_pages=1,
            total_count=0,
            status_counts={},
            selected_report="",
        )

    selected_report = request.args.get("report", "").strip() or available_reports[0]["name"]
    report = load_translation_benchmark_report(selected_report)
    if report is None:
        flash("指定的 benchmark 報告無法讀取，已切換到最新檔案。", "warning")
        selected_report = available_reports[0]["name"]
        report = load_translation_benchmark_report(selected_report)
    if report is None:
        abort(HTTPStatus.INTERNAL_SERVER_ERROR, description="Unable to load benchmark report.")

    search = request.args.get("q", "").strip()
    status = request.args.get("status", "all").strip() or "all"
    valid_statuses = {"all", "improved", "regressed", "perfect", "still_failing", "current_failed", "candidate_failed"}
    if status not in valid_statuses:
        status = "all"
    page = get_positive_int_arg("page", 1)
    per_page = 10

    all_rows = report.get("rows", [])
    status_counts = summarize_translation_benchmark_rows(all_rows)

    filtered_rows: list[dict] = []
    for row in all_rows:
        category = classify_benchmark_row(row)
        if status == "improved" and category != "improved":
            continue
        if status == "regressed" and category != "regressed":
            continue
        if status == "perfect" and category != "perfect":
            continue
        if status == "still_failing" and category != "still_failing":
            continue
        if status == "current_failed" and not row.get("current_failures"):
            continue
        if status == "candidate_failed" and not row.get("candidate_failures"):
            continue
        if search:
            haystacks = [
                str(row.get("question_number", "")),
                str(row.get("question_id", "")),
                json.dumps(row.get("current_failures", {}), ensure_ascii=False),
                json.dumps(row.get("candidate_failures", {}), ensure_ascii=False),
                json.dumps(row.get("candidate_preview", {}), ensure_ascii=False),
            ]
            if not any(search.casefold() in item.casefold() for item in haystacks):
                continue
        enriched = dict(row)
        enriched["category"] = category
        enriched["current_failure_count"] = sum(len(item) for item in row.get("current_failures", {}).values())
        enriched["candidate_failure_count"] = sum(len(item) for item in row.get("candidate_failures", {}).values())
        filtered_rows.append(enriched)

    total_count = len(filtered_rows)
    total_pages = max(ceil(total_count / per_page), 1)
    page = min(page, total_pages)
    paged_rows = filtered_rows[(page - 1) * per_page : page * per_page]

    question_ids = [int(item["question_id"]) for item in paged_rows]
    db = get_session()
    try:
        questions = (
            db.scalars(
                select(PracticeQuestion)
                .options(selectinload(PracticeQuestion.bank))
                .where(PracticeQuestion.id.in_(question_ids))
            ).all()
            if question_ids
            else []
        )
        reviews = (
            db.scalars(
                select(TranslationBenchmarkReview).where(
                    TranslationBenchmarkReview.report_name == selected_report,
                    TranslationBenchmarkReview.question_id.in_(question_ids),
                )
            ).all()
            if question_ids
            else []
        )
    finally:
        db.close()

    questions_by_id = {item.id: item for item in questions}
    reviews_by_question_id = {item.question_id: item for item in reviews}
    for row in paged_rows:
        question_id = int(row["question_id"])
        row["question"] = questions_by_id.get(question_id)
        row["human_review"] = reviews_by_question_id.get(question_id)

    return render_template(
        "translation_benchmarks.html",
        available_reports=available_reports,
        report=report,
        rows=paged_rows,
        status=status,
        search=search,
        page=page,
        total_pages=total_pages,
        total_count=total_count,
        status_counts=status_counts,
        selected_report=selected_report,
    )


@main_blueprint.route("/review/translation-benchmarks/verdict", methods=["POST"])
@admin_required
def save_translation_benchmark_verdict():
    report_name = request.form.get("report_name", "").strip()
    available_names = {item["name"] for item in list_translation_benchmark_reports()}
    if report_name not in available_names:
        abort(HTTPStatus.BAD_REQUEST, description="Unknown benchmark report.")

    question_id = get_positive_form_int("question_id")
    verdict = request.form.get("verdict", "").strip()
    valid_verdicts = {"current_better", "candidate_better", "equal", "both_wrong"}
    if verdict not in valid_verdicts:
        abort(HTTPStatus.BAD_REQUEST, description="Invalid benchmark verdict.")

    allowed_tags = {"semantics", "terminology", "answer_logic", "proper_noun", "naturalness", "missing_content"}
    reason_tags = sorted(set(request.form.getlist("reason_tags")) & allowed_tags)
    notes = request.form.get("notes", "").strip()[:2000]

    db = get_session()
    try:
        review = db.scalar(
            select(TranslationBenchmarkReview).where(
                TranslationBenchmarkReview.report_name == report_name,
                TranslationBenchmarkReview.question_id == question_id,
            )
        )
        if review is None:
            review = TranslationBenchmarkReview(report_name=report_name, question_id=question_id, verdict=verdict)
            db.add(review)
        review.verdict = verdict
        review.reason_tags = ",".join(reason_tags)
        review.notes = notes
        review.reviewed_by = "admin"
        db.commit()
    finally:
        db.close()

    flash("已儲存人工語意審核結果。", "success")
    return redirect(url_for("main.translation_benchmarks", report=report_name))


@main_blueprint.route("/review/questions/<int:question_id>", methods=["POST"])
@admin_required
def update_review_question(question_id: int):
    action = request.form.get("action", "save").strip()
    return_to = get_return_to("main.review_questions")

    if action not in {"save", "save_reviewed", "reopen"}:
        abort(HTTPStatus.BAD_REQUEST, description="Invalid review action.")

    db = get_session()
    try:
        question = db.get(PracticeQuestion, question_id)
        if question is None:
            flash("找不到指定題目。", "error")
            return redirect(return_to)

        answer_key = request.form.get("answer_key", question.answer_key).strip().upper()
        if answer_key not in VALID_ANSWER_KEYS:
            flash("答案必須是 A、B、C、D 其中之一。", "error")
            return redirect(return_to)

        question.prompt = request.form.get("prompt", "").strip()
        question.prompt_zh = request.form.get("prompt_zh", "").strip()
        question.option_a = request.form.get("option_a", "").strip()
        question.option_b = request.form.get("option_b", "").strip()
        question.option_c = request.form.get("option_c", "").strip()
        question.option_d = request.form.get("option_d", "").strip()
        question.option_a_zh = request.form.get("option_a_zh", "").strip()
        question.option_b_zh = request.form.get("option_b_zh", "").strip()
        question.option_c_zh = request.form.get("option_c_zh", "").strip()
        question.option_d_zh = request.form.get("option_d_zh", "").strip()
        question.explanation = request.form.get("explanation", "").strip()
        question.explanation_zh = request.form.get("explanation_zh", "").strip()
        question.detailed_explanation = request.form.get("detailed_explanation", "").strip()
        question.detailed_explanation_zh = request.form.get("detailed_explanation_zh", "").strip()
        question.option_a_explanation = request.form.get("option_a_explanation", "").strip()
        question.option_b_explanation = request.form.get("option_b_explanation", "").strip()
        question.option_c_explanation = request.form.get("option_c_explanation", "").strip()
        question.option_d_explanation = request.form.get("option_d_explanation", "").strip()
        question.option_a_explanation_zh = request.form.get("option_a_explanation_zh", "").strip()
        question.option_b_explanation_zh = request.form.get("option_b_explanation_zh", "").strip()
        question.option_c_explanation_zh = request.form.get("option_c_explanation_zh", "").strip()
        question.option_d_explanation_zh = request.form.get("option_d_explanation_zh", "").strip()
        question.answer_key = answer_key
        question.review_notes = request.form.get("review_notes", "").strip()
        question.is_disabled = request.form.get("is_disabled") == "1"

        if action == "save_reviewed":
            question.needs_review = False
            question.translation_status = "human_reviewed"
            question.qa_status = "human_reviewed"
            question.reviewed_by = "admin"
            question.reviewed_at = datetime.utcnow()
        elif action == "reopen":
            question.needs_review = True
            question.translation_status = "needs_review"
            question.qa_status = "needs_review"
            question.reviewed_by = ""
            question.reviewed_at = None

        db.commit()
    finally:
        db.close()

    if action == "save_reviewed":
        flash("題目內容已更新，並已標記為審核完成。", "success")
    elif action == "reopen":
        flash("題目已重新打開，會繼續留在待審核清單。", "success")
    else:
        flash("題目內容已更新。", "success")
    return redirect(return_to)
