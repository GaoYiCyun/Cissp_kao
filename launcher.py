from __future__ import annotations

import os
import socket
import sys
import threading
import webbrowser
from pathlib import Path

from dotenv import load_dotenv

def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def find_external_app_root() -> Path | None:
    if not is_frozen():
        return None

    exe_dir = Path(sys.executable).resolve().parent
    candidates = [
        exe_dir,
        exe_dir.parent,
        exe_dir / "override",
    ]
    for candidate in candidates:
        if (candidate / "app" / "__init__.py").exists():
            return candidate
    return None


def configure_external_app_override() -> Path | None:
    external_root = find_external_app_root()
    if external_root and str(external_root) not in sys.path:
        sys.path.insert(0, str(external_root))
    return external_root


def load_environment(external_root: Path | None = None) -> None:
    candidates = []

    if external_root:
        candidates.append(external_root / ".env")

    if is_frozen():
        exe_dir = Path(sys.executable).resolve().parent
        candidates.append(exe_dir / ".env")
        candidates.append(exe_dir.parent / ".env")
    else:
        candidates.append(Path(__file__).resolve().parent / ".env")

    for path in candidates:
        if path.exists():
            load_dotenv(path, override=True)
            break


def find_available_port(preferred: int = 5000, attempts: int = 20) -> int:
    for port in range(preferred, preferred + attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise RuntimeError(f"No available port found between {preferred} and {preferred + attempts - 1}.")


def schedule_browser_open(url: str) -> None:
    if os.getenv("NO_BROWSER") == "1":
        return
    timer = threading.Timer(1.2, lambda: webbrowser.open(url, new=2))
    timer.daemon = True
    timer.start()


def configure_local_launcher_security(host: str) -> None:
    if host not in {"127.0.0.1", "localhost"}:
        return

    # The local launcher serves plain HTTP only. If the deployment-oriented
    # .env forces HTTPS or secure-only cookies, browsers will upgrade the local
    # URL to HTTPS and then fail the TLS handshake against the HTTP dev server.
    os.environ["ENFORCE_HTTPS"] = "0"
    os.environ["SESSION_COOKIE_SECURE"] = "0"


def main() -> None:
    external_root = configure_external_app_override()
    load_environment(external_root)

    from app import create_app
    from app.runtime import default_database_path

    host = os.getenv("HOST", "127.0.0.1").strip() or "127.0.0.1"
    if host not in {"127.0.0.1", "localhost"} and os.getenv("ALLOW_UNSAFE_PUBLIC_DEV_SERVER") != "1":
        raise RuntimeError(
            "Refusing to expose the Flask development server on a public interface. "
            "Use a production WSGI server or set ALLOW_UNSAFE_PUBLIC_DEV_SERVER=1 only for temporary testing."
        )

    configure_local_launcher_security(host)

    preferred_port = int(os.getenv("PORT", "5000"))
    port = find_available_port(preferred_port)
    url = f"http://{host}:{port}"
    db_path = default_database_path()

    print("CISSP Practice Hub")
    if external_root:
        print(f"Using external app root: {external_root}")
    print(f"Database: {db_path}")
    if host in {"127.0.0.1", "localhost"}:
        print("Local launcher mode: HTTPS enforcement disabled for this session.")
    print(f"Opening browser at: {url}")
    print("Close this window to stop the server.")

    schedule_browser_open(url)
    app = create_app()
    flask_debug = os.getenv("FLASK_DEBUG", "0").strip().lower() in {"1", "true", "yes", "on"}
    app.run(host=host, port=port, debug=flask_debug, use_reloader=flask_debug)


if __name__ == "__main__":
    main()
