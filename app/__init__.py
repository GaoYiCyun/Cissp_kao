from __future__ import annotations

import os
import secrets
from datetime import timedelta
from pathlib import Path

from flask import Flask

from .db import init_db
from .routes import main_blueprint
from .translation_workflow_routes import translation_workflow_blueprint
from .runtime import default_database_path, static_dir, template_dir
from .security import register_security


def env_flag(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_list(name: str) -> list[str]:
    raw = os.getenv(name, "")
    return [item.strip() for item in raw.split(",") if item.strip()]


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder=str(template_dir()),
        static_folder=str(static_dir()),
    )
    default_db_path = default_database_path()
    configured_db_url = os.getenv("DATABASE_URL")
    if configured_db_url:
        database_url = configured_db_url
    else:
        default_db_path.parent.mkdir(parents=True, exist_ok=True)
        database_url = f"sqlite:///{Path(default_db_path).resolve().as_posix()}"

    enforce_https = env_flag("ENFORCE_HTTPS")
    configured_secret = os.getenv("SECRET_KEY", "").strip()
    if configured_secret and configured_secret.lower() != "replace-this-secret":
        secret_key = configured_secret
    else:
        if enforce_https or env_flag("REQUIRE_CONFIGURED_SECRET"):
            raise RuntimeError("SECRET_KEY must be configured for production sessions and CSRF protection.")
        secret_key = secrets.token_urlsafe(32)

    app.config["SECRET_KEY"] = secret_key
    app.config["DATABASE_URL"] = database_url
    app.config["QUIZ_SIZE"] = int(os.getenv("QUIZ_SIZE", "10"))
    app.config["MAX_CONTENT_LENGTH"] = int(os.getenv("MAX_CONTENT_LENGTH", str(1024 * 1024)))
    app.config["ALLOWED_HOSTS"] = tuple(env_list("ALLOWED_HOSTS"))
    app.config["ENFORCE_HTTPS"] = enforce_https
    app.config["TRUST_X_FORWARDED_FOR"] = env_flag("TRUST_X_FORWARDED_FOR")
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = app.config["ENFORCE_HTTPS"] or env_flag("SESSION_COOKIE_SECURE")
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=int(os.getenv("SESSION_HOURS", "12")))
    app.config["ADMIN_PASSWORD"] = os.getenv("ADMIN_PASSWORD", "")
    app.config["ADMIN_PASSWORD_HASH"] = os.getenv("ADMIN_PASSWORD_HASH", "")
    app.config["ADMIN_LOGIN_RATE_LIMIT"] = int(os.getenv("ADMIN_LOGIN_RATE_LIMIT", "5"))
    app.config["ADMIN_LOGIN_RATE_WINDOW"] = int(os.getenv("ADMIN_LOGIN_RATE_WINDOW", str(15 * 60)))
    app.config["LEARNER_AUTH_RATE_LIMIT"] = int(os.getenv("LEARNER_AUTH_RATE_LIMIT", "10"))
    app.config["LEARNER_AUTH_RATE_WINDOW"] = int(os.getenv("LEARNER_AUTH_RATE_WINDOW", str(15 * 60)))
    app.config["REPORT_RATE_LIMIT"] = int(os.getenv("REPORT_RATE_LIMIT", "15"))
    app.config["REPORT_RATE_WINDOW"] = int(os.getenv("REPORT_RATE_WINDOW", str(10 * 60)))

    init_db(app.config["DATABASE_URL"])
    register_security(app)
    app.register_blueprint(main_blueprint)
    app.register_blueprint(translation_workflow_blueprint)
    return app
