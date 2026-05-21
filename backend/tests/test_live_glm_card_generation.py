from __future__ import annotations

import asyncio
import os
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.create_run_service import CreateRunCommand
from app.dependencies import container


class _LiveRunHelpers:
    REQUIRED_CARD_TYPES = {
        "knowledge_map",
        "practice_set",
        "extension_reading",
        "project_brief",
        "media_asset",
    }

    @staticmethod
    def missing_live_env() -> list[str]:
        missing: list[str] = []
        required = ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL")
        for key in required:
            if not os.getenv(key, "").strip():
                missing.append(key)
        return missing

    @staticmethod
    def should_skip_live_regression() -> str | None:
        if os.getenv("LIVE_LLM_REGRESSION", "").strip().lower() != "true":
            return "LIVE_LLM_REGRESSION is not enabled."
        if os.getenv("LLM_ENABLED", "").strip().lower() != "true":
            return "LLM_ENABLED must be true for live regression."
        if os.getenv("LLM_API_STYLE", "").strip().lower() != "chat_completions":
            return "LLM_API_STYLE must be chat_completions for live GLM regression."
        missing = _LiveRunHelpers.missing_live_env()
        if missing:
            return f"Missing live LLM configuration: {', '.join(missing)}"
        return None

    @staticmethod
    def summarize_required_cards(stage_cards: list[dict[str, object]]) -> tuple[list[str], dict[str, str]]:
        status_by_type = {
            str(card.get("card_type")): str(card.get("status"))
            for card in stage_cards
            if card.get("card_type") in _LiveRunHelpers.REQUIRED_CARD_TYPES
        }
        missing = sorted(_LiveRunHelpers.REQUIRED_CARD_TYPES - set(status_by_type))
        non_ready = {
            card_type: status
            for card_type, status in status_by_type.items()
            if status != "ready"
        }
        return missing, non_ready

    @staticmethod
    def wait_for_terminal_run(run_id: str, *, timeout_seconds: int = 180, poll_seconds: float = 1.0) -> dict[str, object]:
        deadline = time.time() + timeout_seconds
        last_run: dict[str, object] | None = None
        while time.time() < deadline:
            run = container.run_repository.get_by_run_id(run_id)
            if run is None:
                raise AssertionError(f"Run disappeared during live regression: {run_id}")
            last_run = run
            status = str(run.get("status"))
            if status in {"completed", "failed", "partial_completed", "cancelled"}:
                return run
            time.sleep(poll_seconds)
        last_status = None if last_run is None else last_run.get("status")
        raise AssertionError(
            f"Live regression timed out waiting for terminal status. run_id={run_id} last_status={last_status}"
        )


class TestLiveGlmRegressionHelpers(unittest.TestCase):
    def test_should_skip_when_live_flag_disabled(self) -> None:
        with patch.dict(os.environ, {"LIVE_LLM_REGRESSION": "false"}, clear=True):
            self.assertEqual(
                _LiveRunHelpers.should_skip_live_regression(),
                "LIVE_LLM_REGRESSION is not enabled.",
            )

    def test_missing_live_env_reports_missing_llm_fields(self) -> None:
        with patch.dict(
            os.environ,
            {
                "LIVE_LLM_REGRESSION": "true",
                "LLM_ENABLED": "true",
                "LLM_API_KEY": "",
                "LLM_BASE_URL": "",
                "LLM_MODEL": "",
            },
            clear=True,
        ):
            self.assertEqual(
                _LiveRunHelpers.missing_live_env(),
                ["LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL"],
            )

    def test_summarize_required_cards_reports_missing_and_non_ready_cards(self) -> None:
        missing, non_ready = _LiveRunHelpers.summarize_required_cards(
            [
                {"card_type": "knowledge_map", "status": "failed"},
                {"card_type": "practice_set", "status": "ready"},
                {"card_type": "extension_reading", "status": "ready"},
                {"card_type": "media_asset", "status": "running"},
            ]
        )

        self.assertEqual(missing, ["project_brief"])
        self.assertEqual(
            non_ready,
            {
                "knowledge_map": "failed",
                "media_asset": "running",
            },
        )


class TestLiveGlmCardGeneration(unittest.TestCase):
    def setUp(self) -> None:
        skip_reason = _LiveRunHelpers.should_skip_live_regression()
        if skip_reason is not None:
            self.skipTest(skip_reason)

    def test_live_glm_card_generation_regression(self) -> None:
        run = container.create_run_service().execute(
            CreateRunCommand(
                user_input="我树和图很弱，准备期末，除了讲解和题目，我还想要扩展阅读、小项目和一个适合做视频讲解的故事板。",
                goal_type="final-exam",
                time_budget="7_days",
                preferred_resource_style=["explanation", "quiz", "code-demo", "learning-path"],
                course_scope=["tree", "graph"],
                idempotency_key=f"live-glm-regression-{int(time.time())}",
            )
        )

        asyncio.run(container.orchestrator.advance_run(run.run_id))
        final_run = _LiveRunHelpers.wait_for_terminal_run(run.run_id)

        self.assertEqual(
            final_run["status"],
            "completed",
            msg=(
                f"Live GLM regression run did not complete successfully. "
                f"run_id={run.run_id} status={final_run.get('status')} failure={final_run.get('failure')}"
            ),
        )

        stage_cards = final_run["cards_by_stage"]["stage_1_foundation"]
        missing, non_ready = _LiveRunHelpers.summarize_required_cards(stage_cards)
        self.assertFalse(
            missing or non_ready,
            msg=(
                f"Live GLM regression card check failed. "
                f"run_id={run.run_id} missing={missing} non_ready={non_ready}"
            ),
        )


if __name__ == "__main__":
    unittest.main()
