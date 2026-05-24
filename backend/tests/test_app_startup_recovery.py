from __future__ import annotations

import sys
import unittest
from contextlib import AbstractAsyncContextManager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import create_app


class _RecoverySpy:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def create_run_creation_handler(self):
        return None

    def create_run_list_reader(self):
        return None

    def create_run_snapshot_reader(self):
        return None

    def create_run_events_reader(self):
        return None

    def create_run_tasks_reader(self):
        return None

    def create_student_profile_reader(self):
        return None

    def create_assessment_reader(self):
        return None

    def create_practice_attempt_handler(self):
        return None

    def create_resource_feedback_handler(self):
        return None

    def create_run_cancellation_handler(self):
        return None

    def create_run_card_regeneration_handler(self):
        return None

    def create_run_followup_handler(self):
        return None

    def create_run_event_stream(self):
        return None

    async def startup(self) -> None:
        self.calls.append("startup")


class TestAppStartupRecovery(unittest.TestCase):
    def test_lifespan_triggers_recovery_but_app_creation_does_not(self) -> None:
        import app.main as main_module

        original_container = main_module.container
        recovery_spy = _RecoverySpy()
        main_module.container = recovery_spy  # type: ignore[assignment]
        try:
            app = create_app()
            self.assertEqual(recovery_spy.calls, [])
            self.assertEqual(app.router.on_startup, [])

            lifespan_context = app.router.lifespan_context(app)
            self.assertIsInstance(lifespan_context, AbstractAsyncContextManager)

            async def _run_lifespan() -> None:
                async with lifespan_context:
                    return None

            import asyncio

            asyncio.run(_run_lifespan())
        finally:
            main_module.container = original_container

        self.assertEqual(recovery_spy.calls, ["startup"])


if __name__ == "__main__":
    unittest.main()
