from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import create_app
from app import db as db_module


class WebSecurityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        database_path = Path(self.temp_dir.name) / "test.sqlite3"
        env = {
            "DATABASE_URL": f"sqlite:///{database_path.as_posix()}",
            "SECRET_KEY": "test-secret-key-that-is-long-enough",
            "ADMIN_PASSWORD": "test-admin-password",
            "ENFORCE_HTTPS": "0",
            "REQUIRE_CONFIGURED_SECRET": "0",
        }
        self.env_patch = patch.dict(os.environ, env, clear=False)
        self.env_patch.start()
        self.app = create_app()
        self.app.config.update(TESTING=True)
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        if db_module.engine is not None:
            db_module.engine.dispose()
        self.env_patch.stop()
        self.temp_dir.cleanup()

    def test_csp_allows_external_scripts_without_unsafe_inline(self) -> None:
        response = self.client.get("/")
        csp = response.headers["Content-Security-Policy"]
        self.assertIn("script-src 'self'", csp)
        self.assertNotIn("script-src 'self' 'unsafe-inline'", csp)
        self.assertNotIn(b"<script>", response.data)
        self.assertIn(b"language-preference.js", response.data)

    def test_expired_login_csrf_redirects_to_fresh_form(self) -> None:
        response = self.client.post("/admin/login", data={"password": "wrong", "csrf_token": "expired"})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/admin/login"))


if __name__ == "__main__":
    unittest.main()
