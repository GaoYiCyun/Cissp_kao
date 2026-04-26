from __future__ import annotations

import os
import sys
import json
from pathlib import Path
from uuid import uuid4

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app
from app.db import get_session
from app.models import PracticeQuestion, QuizAttempt, QuizAttemptItem
from app.routes import instant_quiz_state_path
from sqlalchemy import func, select


def csrf_token_from_session(client) -> str:
    with client.session_transaction() as session_state:
        token = session_state.get("_csrf_token", "")
    assert token, "Missing CSRF token in session"
    return token


def instant_quiz_refs_from_state_file(client) -> list[dict]:
    with client.session_transaction() as session_state:
        token = session_state.get("instant_quiz_token", "")
    assert token, "Missing instant quiz token in session"

    state_path = instant_quiz_state_path(token)
    assert state_path.exists(), f"Instant quiz state file was not created: {state_path}"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    refs = state.get("refs", [])
    assert refs, "Instant quiz refs were not created"
    return refs


def main() -> None:
    os.environ["ADMIN_PASSWORD"] = "smoke-admin-password"
    os.environ.pop("ADMIN_PASSWORD_HASH", None)

    app = create_app()
    client = app.test_client()

    for path in ["/", "/study", "/admin/login", "/login", "/register", "/healthz", "/quiz/instant?reset=1&count=3"]:
        response = client.get(path)
        assert response.status_code == 200, f"{path} returned {response.status_code}"

    anonymous_quick_html = client.get("/quiz/instant?reset=1&count=3").get_data(as_text=True)
    assert "快速模式" in anonymous_quick_html

    for path in ["/quiz", "/analytics"]:
        response = client.get(path)
        assert response.status_code == 302, f"{path} should redirect to learner login when unauthenticated"

    username = f"smoke-{uuid4().hex[:10]}"
    password = "smoke-password-123"
    response = client.get("/register")
    assert response.status_code == 200
    response = client.post(
        "/register",
        data={
            "username": username,
            "password": password,
            "confirm_password": password,
            "csrf_token": csrf_token_from_session(client),
        },
        follow_redirects=False,
    )
    assert response.status_code == 302, "/register should redirect after successful signup"

    response = client.post(
        "/logout",
        data={"csrf_token": csrf_token_from_session(client)},
        follow_redirects=False,
    )
    assert response.status_code == 302

    response = client.get("/login")
    assert response.status_code == 200
    response = client.post(
        "/login",
        data={
            "username": username,
            "password": password,
            "csrf_token": csrf_token_from_session(client),
        },
        follow_redirects=False,
    )
    assert response.status_code == 302, "/login should redirect after successful signin"
    response = client.get("/analytics")
    assert response.status_code == 200, "/analytics should succeed after learner login"

    response = client.get("/review/questions")
    assert response.status_code == 302, "/review/questions should redirect to admin login when unauthenticated"

    response = client.get("/admin/login")
    assert response.status_code == 200
    response = client.post(
        "/admin/login",
        data={
            "password": "smoke-admin-password",
            "next": "/review/questions",
            "csrf_token": csrf_token_from_session(client),
        },
        follow_redirects=False,
    )
    assert response.status_code == 302

    response = client.get("/review/questions")
    assert response.status_code == 200, "/review/questions should succeed after admin login"

    with app.app_context():
        db = get_session()
        try:
            ready_count = db.scalar(
                select(func.count()).select_from(PracticeQuestion).where(
                    PracticeQuestion.is_disabled.is_(False),
                    PracticeQuestion.needs_review.is_(False),
                    PracticeQuestion.prompt_zh != "",
                    PracticeQuestion.option_a_zh != "",
                    PracticeQuestion.option_b_zh != "",
                    PracticeQuestion.option_c_zh != "",
                    PracticeQuestion.option_d_zh != "",
                    PracticeQuestion.detailed_explanation_zh != "",
                    PracticeQuestion.option_a_explanation_zh != "",
                    PracticeQuestion.option_b_explanation_zh != "",
                    PracticeQuestion.option_c_explanation_zh != "",
                    PracticeQuestion.option_d_explanation_zh != "",
                )
            ) or 0
            assert ready_count > 0, "No quiz-ready AI-enriched practice questions found"

            before_attempts = db.scalar(select(func.count()).select_from(QuizAttempt)) or 0
            before_items = db.scalar(select(func.count()).select_from(QuizAttemptItem)) or 0
        finally:
            db.close()

    response = client.get("/quiz?count=1", follow_redirects=False)
    assert response.status_code == 302
    assert "/quiz/instant" in response.headers.get("Location", ""), "/quiz should default to quick mode"

    response = client.get("/quiz?count=1&answer_mode=batch")
    assert response.status_code == 200
    with client.session_transaction() as session_state:
        refs = session_state.get("batch_quiz_refs", [])
    assert refs, "Batch quiz refs were not created"

    batch_question_id = refs[0]["item_id"]
    response = client.post(
        "/quiz",
        data={
            f"q_p-{batch_question_id}": "A",
            "csrf_token": csrf_token_from_session(client),
        },
    )
    batch_html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "option-explanation" in batch_html, "Batch quiz result did not show per-option rationale"

    response = client.get("/quiz/instant?reset=1&count=3")
    assert response.status_code == 200
    refs = instant_quiz_refs_from_state_file(client)
    assert len(refs) == 3, "Quick mode should honor the configured quiz size"

    instant_question_id = refs[0]["item_id"]
    response = client.post(
        "/quiz/instant",
        data={
            "action": "answer",
            f"q_p-{instant_question_id}": "A",
            "csrf_token": csrf_token_from_session(client),
        },
    )
    instant_html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "option-explanation" in instant_html, "Instant quiz result did not show per-option rationale"
    assert "value=\"next\"" in instant_html, "Instant quiz result did not render the next button"

    response = client.post(
        "/quiz/instant",
        data={
            "action": "finish",
            "csrf_token": csrf_token_from_session(client),
        },
        follow_redirects=True,
    )
    quick_result_html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert quick_result_html.count('class="panel quiz-card') == 1, "Quick mode result should only include answered questions"

    response = client.post(
        "/quiz/report",
        data={
            "question_kind": "practice",
            "item_id": batch_question_id,
            "issue_type": "translation",
            "note": "smoke test report",
            "return_to": "/quiz",
            "csrf_token": csrf_token_from_session(client),
        },
        follow_redirects=False,
    )
    assert response.status_code == 302

    response = client.get("/")
    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("X-Frame-Options") == "DENY"
    assert "default-src 'self'" in response.headers.get("Content-Security-Policy", "")

    with app.app_context():
        db = get_session()
        try:
            after_attempts = db.scalar(select(func.count()).select_from(QuizAttempt)) or 0
            after_items = db.scalar(select(func.count()).select_from(QuizAttemptItem)) or 0
        finally:
            db.close()

    assert after_attempts >= before_attempts + 1, "Quiz attempts were not persisted"
    assert after_items >= before_items + 1, "Quiz attempt items were not persisted"
    print("smoke_test_app: ok")


if __name__ == "__main__":
    main()
