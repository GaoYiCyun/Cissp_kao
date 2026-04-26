from __future__ import annotations

import hmac
import secrets
import threading
from collections import defaultdict, deque
from functools import wraps
from time import monotonic

from flask import abort, current_app, flash, redirect, request, session, url_for
from werkzeug.security import check_password_hash

_RATE_LIMIT_LOCK = threading.Lock()
_RATE_LIMIT_BUCKETS: dict[tuple[str, str], deque[float]] = defaultdict(deque)
_UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def generate_csrf_token() -> str:
    token = session.get("_csrf_token", "")
    if token:
        return token

    token = secrets.token_urlsafe(32)
    session["_csrf_token"] = token
    return token


def csrf_protect() -> None:
    if request.method not in _UNSAFE_METHODS:
        return

    expected = session.get("_csrf_token", "")
    provided = request.form.get("csrf_token", "") or request.headers.get("X-CSRF-Token", "")
    if not expected or not provided or not hmac.compare_digest(expected, provided):
        abort(400, description="Invalid CSRF token.")


def is_admin_configured() -> bool:
    return bool(
        current_app.config.get("ADMIN_PASSWORD_HASH", "").strip()
        or current_app.config.get("ADMIN_PASSWORD", "").strip()
    )


def is_admin_authenticated() -> bool:
    return bool(session.get("is_admin_authenticated", False))


def is_learner_authenticated() -> bool:
    learner_id = session.get("learner_account_id")
    learner_key = session.get("learner_key", "").strip()
    return bool(learner_id) and bool(learner_key)


def verify_admin_password(password: str) -> bool:
    stored_hash = current_app.config.get("ADMIN_PASSWORD_HASH", "").strip()
    if stored_hash:
        return check_password_hash(stored_hash, password)

    stored_password = current_app.config.get("ADMIN_PASSWORD", "").strip()
    if stored_password:
        return hmac.compare_digest(stored_password, password)

    return False


def admin_required(view_func):
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if not is_admin_configured():
            abort(404)
        if is_admin_authenticated():
            return view_func(*args, **kwargs)

        flash("Admin login is required.", "warning")
        return redirect(url_for("main.admin_login", next=request.full_path or request.path))

    return wrapped_view


def learner_required(view_func):
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if is_learner_authenticated():
            return view_func(*args, **kwargs)

        flash("請先登入帳號，系統才會依帳號記錄你的答題歷史。", "warning")
        return redirect(url_for("main.user_login", next=request.full_path or request.path))

    return wrapped_view


def normalize_host(value: str) -> str:
    return value.split(":", 1)[0].strip().rstrip(".").lower()


def host_matches(host: str, allowed: str) -> bool:
    allowed = normalize_host(allowed)
    if not allowed:
        return False
    if allowed.startswith("*."):
        suffix = allowed[1:]
        return host.endswith(suffix) and host != suffix[1:]
    return host == allowed


def validate_host_header() -> None:
    allowed_hosts = current_app.config.get("ALLOWED_HOSTS", ())
    if not allowed_hosts:
        return

    host = normalize_host(request.host)
    if any(host_matches(host, allowed) for allowed in allowed_hosts):
        return

    abort(400, description="Untrusted Host header.")


def maybe_enforce_https():
    if not current_app.config.get("ENFORCE_HTTPS", False):
        return None
    if request.is_secure:
        return None
    if request.headers.get("X-Forwarded-Proto", "").lower() == "https":
        return None

    secure_url = request.url.replace("http://", "https://", 1)
    return redirect(secure_url, code=308)


def client_identifier() -> str:
    forwarded_for = request.headers.get("X-Forwarded-For", "")
    if current_app.config.get("TRUST_X_FORWARDED_FOR", False) and forwarded_for:
        return forwarded_for.split(",", 1)[0].strip()
    return request.remote_addr or "unknown"


def is_rate_limited(scope: str, limit: int, window_seconds: int) -> bool:
    if limit <= 0 or window_seconds <= 0:
        return False

    now = monotonic()
    key = (scope, client_identifier())

    with _RATE_LIMIT_LOCK:
        bucket = _RATE_LIMIT_BUCKETS[key]
        while bucket and now - bucket[0] > window_seconds:
            bucket.popleft()
        if len(bucket) >= limit:
            return True
        bucket.append(now)
    return False


def set_security_headers(response):
    headers = response.headers
    headers.setdefault("X-Content-Type-Options", "nosniff")
    headers.setdefault("X-Frame-Options", "DENY")
    headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    headers.setdefault("Permissions-Policy", "camera=(), geolocation=(), microphone=()")
    headers.setdefault(
        "Content-Security-Policy",
        "; ".join(
            [
                "default-src 'self'",
                "img-src 'self' data:",
                "style-src 'self' 'unsafe-inline'",
                "script-src 'self'",
                "base-uri 'self'",
                "form-action 'self'",
                "frame-ancestors 'none'",
                "object-src 'none'",
            ]
        ),
    )
    if current_app.config.get("ENFORCE_HTTPS", False) or request.is_secure:
        headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


def register_security(app) -> None:
    @app.context_processor
    def inject_security_context():
        return {
            "csrf_token": generate_csrf_token,
            "admin_login_enabled": is_admin_configured(),
            "is_admin_authenticated": is_admin_authenticated(),
            "is_learner_authenticated": is_learner_authenticated(),
        }

    @app.before_request
    def enforce_request_security():
        validate_host_header()
        https_redirect = maybe_enforce_https()
        if https_redirect is not None:
            return https_redirect
        csrf_protect()
        return None

    @app.after_request
    def apply_response_security(response):
        return set_security_headers(response)
