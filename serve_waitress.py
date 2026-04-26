from __future__ import annotations

import os

from waitress import serve

from app import create_app
from launcher import load_environment


def env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default


def main() -> None:
    load_environment()

    host = os.getenv("WAITRESS_HOST", "127.0.0.1").strip() or "127.0.0.1"
    port = env_int("WAITRESS_PORT", 8000)
    threads = env_int("WAITRESS_THREADS", 8)
    connection_limit = env_int("WAITRESS_CONNECTION_LIMIT", 100)
    trusted_proxy = os.getenv("WAITRESS_TRUSTED_PROXY", "127.0.0.1").strip() or "127.0.0.1"

    app = create_app()
    print(f"Serving with Waitress on http://{host}:{port}")
    print(f"Trusted proxy: {trusted_proxy}")

    serve(
        app,
        host=host,
        port=port,
        threads=threads,
        connection_limit=connection_limit,
        trusted_proxy=trusted_proxy,
        trusted_proxy_count=1,
        trusted_proxy_headers={"x-forwarded-for", "x-forwarded-host", "x-forwarded-proto", "x-forwarded-port"},
        clear_untrusted_proxy_headers=True,
    )


if __name__ == "__main__":
    main()
