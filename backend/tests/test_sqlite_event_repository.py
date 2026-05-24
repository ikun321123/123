from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain.models.run_event import RunEvent
from app.persistence.sqlite_event_repository import SqliteRunEventRepository


class TestSqliteRunEventRepository(unittest.TestCase):
    def test_lists_events_after_cursor_in_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = SqliteRunEventRepository(Path(tmp) / "app.db")
            repo.append(
                RunEvent(
                    event_id="evt_1",
                    run_id="run_1",
                    event_type="run_created",
                    stage="system",
                    payload={"message": "created"},
                    created_at="2026-05-24T00:00:00+00:00",
                )
            )
            repo.append(
                RunEvent(
                    event_id="evt_2",
                    run_id="run_1",
                    event_type="run_status",
                    stage="system",
                    payload={"message": "streaming"},
                    created_at="2026-05-24T00:01:00+00:00",
                )
            )

            events = repo.list_by_run_id("run_1", after_event_id="evt_1", limit=10)

        self.assertEqual([event["event_id"] for event in events], ["evt_2"])


if __name__ == "__main__":
    unittest.main()
