from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain.models.run import Run
from app.persistence.sqlite_run_repository import SqliteRunRepository


class TestSqliteRunRepository(unittest.TestCase):
    def test_sqlite_run_repository_round_trips_nested_run_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = SqliteRunRepository(Path(tmp) / "app.db")
            run = Run.from_mapping(
                {
                    "run_id": "run_1",
                    "status": "streaming",
                    "current_stage": "stage_1_foundation",
                    "generation_revision": 2,
                    "learner_profile": {"goal": "trees"},
                    "cards_by_stage": {},
                    "stage_slots": {},
                    "sidebar_summary": {"latest_key_events": ["started"]},
                    "tutor_state": {"in_flight": False},
                    "cancel_state": "active",
                    "created_at": "2026-05-24T00:00:00+00:00",
                    "updated_at": "2026-05-24T00:01:00+00:00",
                }
            )
            repo.save(run)
            loaded = repo.get_model_by_run_id("run_1")

        self.assertIsNotNone(loaded)
        assert loaded is not None
        self.assertEqual(loaded.generation_revision, 2)
        self.assertEqual(loaded.sidebar_summary["latest_key_events"], ["started"])


if __name__ == "__main__":
    unittest.main()
