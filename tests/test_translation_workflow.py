from __future__ import annotations

import os
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sqlalchemy import select

from app import create_app
from app import db as db_module
from app.db import get_session
from app.models import PracticeQuestion, QuestionBank, QuestionTranslationSnapshot, TranslationRun
from app.question_translation_service import (
    calculate_cost_usd,
    parse_metadata,
    pricing_snapshot,
    quarantine_source_issue,
)


class TranslationWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        database_path = Path(self.temp_dir.name) / "test.sqlite3"
        self.env_patch = patch.dict(
            os.environ,
            {
                "DATABASE_URL": f"sqlite:///{database_path.as_posix()}",
                "SECRET_KEY": "test-secret-key-that-is-long-enough",
                "ADMIN_PASSWORD": "test-admin-password",
                "OPENAI_API_KEY": "test-key",
                "USD_TWD_RATE": "32.37",
                "USD_TWD_RATE_DATE": "2026-08-05",
                "ENFORCE_HTTPS": "0",
                "REQUIRE_CONFIGURED_SECRET": "0",
            },
            clear=False,
        )
        self.env_patch.start()
        self.app = create_app()
        self.app.config.update(TESTING=True)
        self.client = self.app.test_client()
        with self.client.session_transaction() as session:
            session["is_admin_authenticated"] = True
            session["_csrf_token"] = "test-csrf"
        db = get_session()
        try:
            bank = QuestionBank(slug="test-bank", name="Test Bank")
            db.add(bank)
            db.flush()
            for number in range(1, 12):
                db.add(
                    PracticeQuestion(
                        bank_id=bank.id,
                        question_number=number,
                        prompt=f"Question {number}?",
                        option_a="Alpha",
                        option_b="Bravo",
                        option_c="Charlie",
                        option_d="Delta",
                        answer_key="A",
                    )
                )
            db.commit()
        finally:
            db.close()

    def tearDown(self) -> None:
        if db_module.engine is not None:
            db_module.engine.dispose()
        self.env_patch.stop()
        self.temp_dir.cleanup()

    def test_cached_tokens_use_cached_rate(self) -> None:
        usage = {
            "input_tokens": 1000,
            "cached_input_tokens": 400,
            "output_tokens": 500,
            "total_tokens": 1500,
        }
        cost = calculate_cost_usd(usage, pricing_snapshot("gpt-5.6-luna"))
        expected = ((600 * 0.20) + (400 * 0.02) + (500 * 1.20)) / 1_000_000
        self.assertAlmostEqual(cost, expected, places=8)

    def test_suspect_source_is_quarantined_without_erasing_translation(self) -> None:
        question = PracticeQuestion(
            bank_id=1,
            question_number=99,
            prompt="Incomplete question?",
            prompt_zh="不完整的題目？",
            option_a="A",
            option_b="B",
            option_c="C",
            option_d="",
            answer_key="A",
        )
        changed = quarantine_source_issue(
            question,
            {
                "source_status": "unresolvable",
                "issues": ["Option D is missing."],
                "reason": "The source structure is incomplete.",
            },
        )
        self.assertTrue(changed)
        self.assertTrue(question.is_disabled)
        self.assertTrue(question.needs_review)
        self.assertEqual(question.translation_status, "source_review_required")
        self.assertEqual(question.prompt_zh, "不完整的題目？")

    def test_legacy_human_review_run_usage_is_assigned_to_translator(self) -> None:
        metadata = parse_metadata(
            json.dumps(
                {
                    "pricing": pricing_snapshot("gpt-5.6-luna"),
                    "usage": {
                        "input_tokens": 1000,
                        "cached_input_tokens": 0,
                        "output_tokens": 300,
                        "total_tokens": 1300,
                    },
                }
            )
        )
        self.assertEqual(metadata["usage_by_model"]["gpt-5.6-luna"]["total_tokens"], 1300)
        self.assertEqual(metadata["usage_by_model"]["gpt-5.6-sol"]["total_tokens"], 0)
        self.assertEqual(metadata["usage_by_phase"]["translation"]["total_tokens"], 1300)
        self.assertEqual(metadata["usage_by_phase"]["re_review"]["total_tokens"], 0)

    def test_legacy_reviewer_usage_is_preserved_without_double_counting(self) -> None:
        metadata = parse_metadata(
            json.dumps(
                {
                    "pricing": pricing_snapshot("gpt-5.6-luna"),
                    "pricing_by_model": {
                        "gpt-5.6-luna": pricing_snapshot("gpt-5.6-luna"),
                        "gpt-5.6-sol": pricing_snapshot("gpt-5.6-sol"),
                    },
                    "usage": {
                        "input_tokens": 3000,
                        "cached_input_tokens": 0,
                        "output_tokens": 900,
                        "total_tokens": 3900,
                    },
                    "usage_by_model": {
                        "gpt-5.6-luna": {
                            "input_tokens": 1000,
                            "cached_input_tokens": 0,
                            "output_tokens": 300,
                            "total_tokens": 1300,
                        },
                        "gpt-5.6-sol": {
                            "input_tokens": 2000,
                            "cached_input_tokens": 0,
                            "output_tokens": 600,
                            "total_tokens": 2600,
                        },
                    },
                }
            )
        )
        self.assertTrue(metadata["phase_usage_migrated"])
        self.assertEqual(metadata["usage_by_phase"]["initial_review"]["total_tokens"], 2600)
        self.assertEqual(
            sum(item["total_tokens"] for item in metadata["usage_by_phase"].values()),
            metadata["usage"]["total_tokens"],
        )

    @patch("app.translation_workflow_routes.review_candidates")
    @patch("app.translation_workflow_routes.repair_candidate_from_review")
    @patch("app.translation_workflow_routes.generate_candidate")
    def test_frontend_workflow_auto_reviews_every_ten(
        self, generate_candidate_mock, repair_candidate_mock, review_candidates_mock
    ) -> None:
        def fake_candidate(client, *, model, question):
            candidate = {
                "prompt_zh": f"題目 {question.question_number}",
                "option_a_zh": "選項甲",
                "option_b_zh": "選項乙",
                "option_c_zh": "選項丙",
                "option_d_zh": "選項丁",
                "explanation_zh": "",
                "notes": "",
            }
            usage = {
                "input_tokens": 1000,
                "cached_input_tokens": 100,
                "output_tokens": 400,
                "total_tokens": 1400,
            }
            return candidate, usage, {}, {}

        generate_candidate_mock.side_effect = fake_candidate

        def fake_repair(client, *, model, question, candidate, review):
            updated = dict(candidate)
            updated["prompt_zh"] = f"修復題目 {question.question_number}"
            usage = {
                "input_tokens": 600,
                "cached_input_tokens": 0,
                "output_tokens": 200,
                "total_tokens": 800,
            }
            return updated, usage, {}, {}

        repair_candidate_mock.side_effect = fake_repair

        review_call = 0

        def fake_reviews(client, *, rows, model):
            nonlocal review_call
            review_call += 1
            reviews = {
                row["question"].id: {
                    "question_id": row["question"].id,
                    "score": 4 if review_call == 1 and index == 0 else 5,
                    "decision": "repair" if review_call == 1 and index == 0 else "approve",
                    "source_status": "valid",
                    "issues": ["Prompt wording needs repair."] if review_call == 1 and index == 0 else [],
                    "fields_to_fix": ["prompt_zh"] if review_call == 1 and index == 0 else [],
                    "reason": "Repair prompt." if review_call == 1 and index == 0 else "Faithful translation.",
                }
                for index, row in enumerate(rows)
            }
            usage = {
                "input_tokens": 5000,
                "cached_input_tokens": 500,
                "output_tokens": 1000,
                "total_tokens": 6000,
            }
            return reviews, usage

        review_candidates_mock.side_effect = fake_reviews
        response = self.client.post(
            "/admin/translations/start",
            data={
                "csrf_token": "test-csrf",
                "bank": "test-bank",
                "mode": "missing",
                "model": "gpt-5.6-luna",
            },
        )
        self.assertEqual(response.status_code, 302)
        run_id = int(response.headers["Location"].rstrip("/").split("/")[-1])

        payload = None
        for _ in range(10):
            response = self.client.post(
                f"/admin/translations/{run_id}/generate-next",
                headers={"X-CSRF-Token": "test-csrf", "Accept": "application/json"},
            )
            self.assertEqual(response.status_code, 200, response.get_data(as_text=True))
            payload = response.get_json()
        self.assertEqual(payload["status"], "awaiting_review")
        self.assertEqual(payload["generated_count"], 10)
        self.assertEqual(payload["usage"]["total_tokens"], 14000)
        self.assertIsNotNone(payload["projected_total_cost_usd"])
        page = self.client.get(f"/admin/translations/{run_id}")
        self.assertEqual(page.status_code, 200)
        self.assertIn("Agent Review", page.get_data(as_text=True))
        self.assertIn("translation-workflow.js", page.get_data(as_text=True))
        response = self.client.post(
            f"/admin/translations/{run_id}/auto-review",
            headers={"X-CSRF-Token": "test-csrf", "Accept": "application/json"},
        )
        self.assertEqual(response.status_code, 200, response.get_data(as_text=True))
        reviewed_payload = response.get_json()
        self.assertEqual(reviewed_payload["status"], "ready")
        self.assertEqual(reviewed_payload["reviewed_count"], 10)
        self.assertEqual(reviewed_payload["batch_approved"], 10)
        self.assertGreater(reviewed_payload["actual_cost_usd"], payload["actual_cost_usd"])
        self.assertEqual(reviewed_payload["usage_by_phase"]["translation"]["total_tokens"], 14000)
        self.assertEqual(reviewed_payload["usage_by_phase"]["initial_review"]["total_tokens"], 6000)
        self.assertEqual(reviewed_payload["usage_by_phase"]["repair"]["total_tokens"], 800)
        self.assertEqual(reviewed_payload["usage_by_phase"]["re_review"]["total_tokens"], 6000)
        self.assertGreater(reviewed_payload["cost_by_phase"]["re_review"], 0)
        self.assertAlmostEqual(
            reviewed_payload["actual_cost_twd"],
            round(reviewed_payload["actual_cost_usd"] * 32.37, 4),
            places=4,
        )
        self.assertIsNotNone(reviewed_payload["projected_total_cost_twd"])
        self.assertGreater(reviewed_payload["projected_cost_by_phase_twd"]["re_review"], 0)
        self.assertEqual(reviewed_payload["forecast_missing_basis_phases"], [])
        self.assertEqual(repair_candidate_mock.call_count, 1)
        self.assertEqual(review_candidates_mock.call_count, 2)

        db = get_session()
        try:
            run = db.get(TranslationRun, run_id)
            first_question = db.scalar(
                select(PracticeQuestion).where(PracticeQuestion.question_number == 1)
            )
            self.assertEqual(run.status, "ready")
            self.assertEqual(first_question.prompt_zh, "修復題目 1")
            self.assertEqual(first_question.translation_status, "ai_reviewed")
            self.assertEqual(first_question.reviewed_by, "ai_reviewer")
        finally:
            db.close()

        response = self.client.post(
            f"/admin/translations/{run_id}/generate-next",
            headers={"X-CSRF-Token": "test-csrf", "Accept": "application/json"},
        )
        self.assertEqual(response.get_json()["status"], "awaiting_review")
        final_review = self.client.post(
            f"/admin/translations/{run_id}/auto-review",
            headers={"X-CSRF-Token": "test-csrf", "Accept": "application/json"},
        )
        self.assertEqual(final_review.get_json()["status"], "completed")
        db = get_session()
        try:
            self.assertEqual(db.get(TranslationRun, run_id).status, "completed")
            statuses = set(
                db.scalars(
                    select(QuestionTranslationSnapshot.review_status).where(
                        QuestionTranslationSnapshot.run_id == run_id
                    )
                ).all()
            )
            self.assertEqual(statuses, {"agent_approved"})
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
