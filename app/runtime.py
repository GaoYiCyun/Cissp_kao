from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

APP_DIR_NAME = "CisspPracticeHub"
DB_FILENAME = "cissp.db"


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def bundle_root() -> Path:
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parents[1]


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def runtime_root() -> Path:
    if not is_frozen():
        return project_root()

    local_app_data = Path(os.getenv("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    path = local_app_data / APP_DIR_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def template_dir() -> Path:
    return bundle_root() / "app" / "templates"


def static_dir() -> Path:
    return bundle_root() / "app" / "static"


def seed_database_path() -> Path:
    return bundle_root() / "data" / DB_FILENAME


def default_database_path() -> Path:
    if not is_frozen():
        return project_root() / "data" / DB_FILENAME

    target = runtime_root() / "data" / DB_FILENAME
    target.parent.mkdir(parents=True, exist_ok=True)

    bundled_db = seed_database_path()
    if bundled_db.exists() and not target.exists():
        shutil.copy2(bundled_db, target)

    return target
