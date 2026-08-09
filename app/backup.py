from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def sqlite_path_from_url(database_url: str) -> Path | None:
    prefix = "sqlite:///"
    if not database_url.startswith(prefix):
        return None
    return Path(database_url.removeprefix(prefix)).resolve()


def backup_sqlite_database(database_url: str, backup_dir: Path) -> Path | None:
    source_path = sqlite_path_from_url(database_url)
    if source_path is None or not source_path.exists():
        return None

    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target_path = backup_dir / f"{source_path.stem}-{timestamp}.sqlite3"
    source = sqlite3.connect(source_path)
    target = sqlite3.connect(target_path)
    try:
        source.backup(target)
    finally:
        target.close()
        source.close()
    return target_path
