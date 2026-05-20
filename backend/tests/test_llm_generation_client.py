from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import HTTPException

from app.application.create_run_service import (
    CreateRunCommand,
    CreateRunService,
)
from app.api.schemas import CreateRunRequest
from app.api.runs_controller import create_run
from app.integrations.llm_generation_client import (
    LlmConfigurationError,
    LlmGenerationClient,
)
from app.persistence.in_memory import InMemoryEventRepository, InMemoryRunRepository


def _restore_env(snapshot: dict[str, str | None]) -> None:
    for key, value in snapshot.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


class TestLlmGenerationClient(unittest.TestCase):
    def setUp(self) -> None:
        self._env_snapshot = {
            key: os.environ.get(key)
            for key in [
                "LLM_ENABLED",
                "LLM_API_KEY",
                "LLM_BASE_URL",
                "LLM_MODEL",
                "LLM_TIMEOUT_SECONDS",
            ]
        }

    def tearDown(self) -> None:
        _restore_env(self._env_snapshot)

    def test_missing_configuration_raises(self) -> None:
        for key in [
            "LLM_ENABLED",
            "LLM_API_KEY",
            "LLM_BASE_URL",
            "LLM_MODEL",
        ]:
            os.environ.pop(key, None)

        os.environ["LLM_ENABLED"] = "true"

        with self.assertRaises(LlmConfigurationError):
            LlmGenerationClient.from_env()

    def test_client_requires_structured_prompt_inputs(self) -> None:
        client = LlmGenerationClient(
            api_key="k",
            base_url="https://example.com",
            model="gpt-test",
            timeout_seconds=30,
        )
        payload = client.build_request_payload(
            task_type="planning_task",
            system_prompt="system",
            task_context={"stage_id": "stage_1"},
            grounding_payload={"unit_ids": ["u1"]},
            schema_name="learning_path",
        )

        self.assertEqual(payload["metadata"]["schema_name"], "learning_path")
        self.assertEqual(payload["metadata"]["task_type"], "planning_task")


class TestCreateRunLlmValidation(unittest.TestCase):
    def setUp(self) -> None:
        self._env_snapshot = {
            key: os.environ.get(key)
            for key in [
                "LLM_ENABLED",
                "LLM_API_KEY",
                "LLM_BASE_URL",
                "LLM_MODEL",
                "LLM_TIMEOUT_SECONDS",
            ]
        }

    def tearDown(self) -> None:
        _restore_env(self._env_snapshot)

    def test_create_run_rejects_invalid_llm_configuration_before_persisting(self) -> None:
        for key in [
            "LLM_ENABLED",
            "LLM_API_KEY",
            "LLM_BASE_URL",
            "LLM_MODEL",
        ]:
            os.environ.pop(key, None)

        os.environ["LLM_ENABLED"] = "true"
        run_repository = InMemoryRunRepository()
        event_repository = InMemoryEventRepository()
        service = CreateRunService(run_repository, event_repository)

        with self.assertRaises(LlmConfigurationError):
            service.execute(
                CreateRunCommand(
                    user_input="Need help with traversal basics",
                    idempotency_key="llm-config-invalid-001",
                )
            )

        self.assertEqual(run_repository.list_all(), [])
        self.assertEqual(event_repository.list_by_run_id("any-run"), [])


class _FailingRunCreationHandler:
    async def create_run(
        self,
        payload: dict[str, object],
        *,
        idempotency_key: str | None = None,
    ) -> dict[str, object]:
        raise LlmConfigurationError("Queue-backed LLM generation is enabled but missing required configuration.")


class TestCreateRunControllerLlmValidation(unittest.IsolatedAsyncioTestCase):
    async def test_create_run_returns_clear_http_error_for_llm_configuration_failure(self) -> None:
        with self.assertRaises(HTTPException) as context:
            await create_run(
                payload=CreateRunRequest(user_input="Need help with traversal basics"),
                idempotency_key="controller-llm-config-001",
                handler=_FailingRunCreationHandler(),
            )

        self.assertEqual(context.exception.status_code, 503)
        self.assertIn("LLM configuration", context.exception.detail)


if __name__ == "__main__":
    unittest.main()
