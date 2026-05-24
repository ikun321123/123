from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.persistence.sqlite_utils import ensure_schema


class TestSqliteUtils(unittest.TestCase):
    def test_ensure_schema_creates_all_required_tables(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "app.db"
            ensure_schema(db_path)

            connection = sqlite3.connect(db_path)
            try:
                names = {
                    row[0]
                    for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type = 'table'"
                    ).fetchall()
                }
            finally:
                connection.close()

        self.assertTrue(
            {"runs", "run_events", "queue_tasks", "retrieval_snapshots", "learning_events"}.issubset(names)
        )


if __name__ == "__main__":
    unittest.main()
