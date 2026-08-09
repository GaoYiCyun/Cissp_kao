from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from app.backup import backup_sqlite_database


class BackupTests(unittest.TestCase):
    def test_sqlite_backup_contains_committed_data(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.sqlite3"
            connection = sqlite3.connect(source)
            try:
                connection.execute("CREATE TABLE sample (value TEXT NOT NULL)")
                connection.execute("INSERT INTO sample VALUES ('ok')")
                connection.commit()
            finally:
                connection.close()

            backup = backup_sqlite_database(f"sqlite:///{source.as_posix()}", root / "backups")
            self.assertIsNotNone(backup)
            connection = sqlite3.connect(backup)
            try:
                value = connection.execute("SELECT value FROM sample").fetchone()[0]
            finally:
                connection.close()
            self.assertEqual(value, "ok")


if __name__ == "__main__":
    unittest.main()
