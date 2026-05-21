from __future__ import annotations

import os
import ssl
import sys
import unittest
from unittest.mock import patch
from pathlib import Path
from urllib import error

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
    LlmGenerationError,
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
                "LLM_API_STYLE",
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
            "LLM_API_STYLE",
        ]:
            os.environ.pop(key, None)

        os.environ["LLM_ENABLED"] = "true"

        with self.assertRaises(LlmConfigurationError):
            LlmGenerationClient.from_env()

    def test_default_timeout_seconds_is_60_when_env_is_omitted(self) -> None:
        os.environ["LLM_ENABLED"] = "true"
        os.environ["LLM_API_KEY"] = "key"
        os.environ["LLM_BASE_URL"] = "https://example.com/v1"
        os.environ["LLM_MODEL"] = "glm-test"
        os.environ["LLM_API_STYLE"] = "chat_completions"
        os.environ.pop("LLM_TIMEOUT_SECONDS", None)

        client = LlmGenerationClient.from_env()

        self.assertEqual(client.timeout_seconds, 60)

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

    def test_invalid_api_style_raises(self) -> None:
        os.environ["LLM_ENABLED"] = "true"
        os.environ["LLM_API_KEY"] = "key"
        os.environ["LLM_BASE_URL"] = "https://example.com/v1"
        os.environ["LLM_MODEL"] = "glm-test"
        os.environ["LLM_API_STYLE"] = "not-supported"

        with self.assertRaises(LlmConfigurationError):
            LlmGenerationClient.from_env()

    def test_chat_completions_payload_uses_messages_shape(self) -> None:
        client = LlmGenerationClient(
            api_key="k",
            base_url="https://open.bigmodel.cn/api/paas/v4",
            model="glm-5.1",
            api_style="chat_completions",
            timeout_seconds=30,
        )
        payload = client.build_request_payload(
            task_type="planning_task",
            system_prompt="system",
            task_context={"stage_id": "stage_1"},
            grounding_payload={"unit_ids": ["u1"]},
            schema_name="learning_path",
        )

        self.assertEqual(payload["model"], "glm-5.1")
        self.assertEqual(payload["stream"], False)
        self.assertEqual(payload["messages"][0]["role"], "system")
        self.assertEqual(payload["messages"][0]["content"], "system")
        self.assertEqual(payload["messages"][1]["role"], "user")
        self.assertIn("schema_name", payload["messages"][1]["content"])
        self.assertEqual(payload["response_format"], {"type": "json_object"})

    def test_extract_response_content_supports_chat_completions_shape(self) -> None:
        client = LlmGenerationClient(
            api_key="k",
            base_url="https://open.bigmodel.cn/api/paas/v4",
            model="glm-5.1",
            api_style="chat_completions",
            timeout_seconds=30,
        )

        content = client._extract_response_content(
            {
                "choices": [
                    {
                        "message": {
                            "content": '{"path_title":"Plan","estimated_total_time":"15 minutes","current_stage_index":1,"stages":[{"stage_id":"stage_1","label":"Focus","status":"current","goal":"Learn basics"}]}'
                        }
                    }
                ]
            }
        )

        self.assertEqual(content["path_title"], "Plan")

    def test_extract_response_content_accepts_dict_message_content(self) -> None:
        client = LlmGenerationClient(
            api_key="k",
            base_url="https://open.bigmodel.cn/api/paas/v4",
            model="glm-5.1",
            api_style="chat_completions",
            timeout_seconds=30,
        )

        content = client._extract_response_content(
            {
                "choices": [
                    {
                        "message": {
                            "content": {
                                "path_title": "Plan",
                                "estimated_total_time": "15 minutes",
                                "current_stage_index": 1,
                                "stages": [
                                    {
                                        "stage_id": "stage_1",
                                        "label": "Focus",
                                        "status": "current",
                                        "goal": "Learn basics",
                                    }
                                ],
                            }
                        }
                    }
                ]
            }
        )

        self.assertEqual(content["path_title"], "Plan")

    def test_extract_response_content_supports_text_block_arrays(self) -> None:
        client = LlmGenerationClient(
            api_key="k",
            base_url="https://open.bigmodel.cn/api/paas/v4",
            model="glm-5.1",
            api_style="chat_completions",
            timeout_seconds=30,
        )

        content = client._extract_response_content(
            {
                "choices": [
                    {
                        "message": {
                            "content": [
                                {
                                    "type": "text",
                                    "text": '{"path_title":"Plan","estimated_total_time":"15 minutes",'
                                    '"current_stage_index":1,"stages":[{"stage_id":"stage_1","label":"Focus",'
                                    '"status":"current","goal":"Learn basics"}]}',
                                }
                            ]
                        }
                    }
                ]
            }
        )

        self.assertEqual(content["stages"][0]["stage_id"], "stage_1")

    def test_generate_structured_json_rejects_reasoning_only_chat_completion_content(self) -> None:
        class _StubClient(LlmGenerationClient):
            def _post_json(self, payload: dict[str, object]) -> dict[str, object]:
                return {
                    "choices": [
                        {
                            "message": {
                                "content": None,
                                "reasoning_content": "internal reasoning only",
                                "tool_calls": None,
                            }
                        }
                    ]
                }

        client = _StubClient(
            api_key="k",
            base_url="https://open.bigmodel.cn/api/paas/v4",
            model="glm-5.1",
            api_style="chat_completions",
            timeout_seconds=30,
        )

        with self.assertRaises(LlmGenerationError) as context:
            import asyncio

            asyncio.run(
                client.generate_structured_json(
                    task_type="planning_task",
                    system_prompt="system",
                    task_context={"stage_id": "stage_1"},
                    grounding_payload={"unit_ids": ["u1"]},
                    schema_name="learning_path",
                )
            )

        self.assertIn("normalization failed", str(context.exception).lower())
        self.assertIn("reasoning", str(context.exception).lower())

    def test_generate_structured_json_rejects_tool_calls_instead_of_structured_content(self) -> None:
        class _StubClient(LlmGenerationClient):
            def _post_json(self, payload: dict[str, object]) -> dict[str, object]:
                return {
                    "choices": [
                        {
                            "message": {
                                "content": None,
                                "tool_calls": [{"id": "call_1"}],
                            }
                        }
                    ]
                }

        client = _StubClient(
            api_key="k",
            base_url="https://open.bigmodel.cn/api/paas/v4",
            model="glm-5.1",
            api_style="chat_completions",
            timeout_seconds=30,
        )

        with self.assertRaises(LlmGenerationError) as context:
            import asyncio

            asyncio.run(
                client.generate_structured_json(
                    task_type="planning_task",
                    system_prompt="system",
                    task_context={"stage_id": "stage_1"},
                    grounding_payload={"unit_ids": ["u1"]},
                    schema_name="learning_path",
                )
            )

        self.assertIn("normalization failed", str(context.exception).lower())
        self.assertIn("tool_calls", str(context.exception).lower())

    def test_generate_structured_json_unwraps_learning_path_wrapper(self) -> None:
        class _StubClient(LlmGenerationClient):
            def _post_json(self, payload: dict[str, object]) -> dict[str, object]:
                return {
                    "choices": [
                        {
                            "message": {
                                "content": (
                                    '{"learning_path":{"path_title":"Plan","estimated_total_time":"15 minutes",'
                                    '"current_stage_index":1,"stages":[{"stage_id":"stage_1","label":"Focus",'
                                    '"status":"current","goal":"Learn basics"}]}}'
                                )
                            }
                        }
                    ]
                }

        client = _StubClient(
            api_key="k",
            base_url="https://open.bigmodel.cn/api/paas/v4",
            model="glm-5.1",
            api_style="chat_completions",
            timeout_seconds=30,
        )

        import asyncio

        payload = asyncio.run(
            client.generate_structured_json(
                task_type="planning_task",
                system_prompt="system",
                task_context={"stage_id": "stage_1"},
                grounding_payload={"unit_ids": ["u1"]},
                schema_name="learning_path",
            )
        )

        self.assertEqual(payload["path_title"], "Plan")

    def test_generate_structured_json_surfaces_learning_path_validation_details(self) -> None:
        class _StubClient(LlmGenerationClient):
            def _post_json(self, payload: dict[str, object]) -> dict[str, object]:
                return {
                    "choices": [
                        {
                            "message": {
                                "content": (
                                    '{"path_title":"Plan","estimated_total_time":"15 minutes",'
                                    '"current_stage_index":"one","stages":[{"stage_id":"stage_1","label":"Focus"}]}'
                                )
                            }
                        }
                    ]
                }

        client = _StubClient(
            api_key="k",
            base_url="https://open.bigmodel.cn/api/paas/v4",
            model="glm-5.1",
            api_style="chat_completions",
            timeout_seconds=30,
        )

        with self.assertRaises(LlmGenerationError) as context:
            import asyncio

            asyncio.run(
                client.generate_structured_json(
                    task_type="planning_task",
                    system_prompt="system",
                    task_context={"stage_id": "stage_1"},
                    grounding_payload={"unit_ids": ["u1"]},
                    schema_name="learning_path",
                )
            )

        self.assertIn("LLM response failed schema validation for 'learning_path'", str(context.exception))
        self.assertIn("current_stage_index", str(context.exception))
        self.assertIn("stages.0.status", str(context.exception))

    def test_post_json_retries_once_for_transient_ssl_eof(self) -> None:
        class _RetryingClient(LlmGenerationClient):
            def __init__(self, **kwargs) -> None:
                super().__init__(**kwargs)
                self.calls = 0

            def _perform_http_json_request(self, payload: dict[str, object]) -> dict[str, object]:
                self.calls += 1
                if self.calls == 1:
                    raise error.URLError(ssl.SSLEOFError(8, "EOF occurred in violation of protocol"))
                return {"output": {"path_title": "Plan", "estimated_total_time": "15 minutes", "current_stage_index": 1, "stages": [{"stage_id": "stage_1", "label": "Focus", "status": "current", "goal": "Learn basics"}]}}

        client = _RetryingClient(
            api_key="k",
            base_url="https://open.bigmodel.cn/api/paas/v4",
            model="glm-5.1",
            api_style="chat_completions",
            timeout_seconds=30,
        )

        payload = client._post_json({"model": "glm-5.1"})

        self.assertEqual(client.calls, 2)
        self.assertEqual(payload["output"]["path_title"], "Plan")

    def test_generate_structured_json_logs_request_lifecycle_on_success(self) -> None:
        class _StubClient(LlmGenerationClient):
            def _post_json(self, payload: dict[str, object]) -> dict[str, object]:
                return {
                    "choices": [
                        {
                            "message": {
                                "content": (
                                    '{"path_title":"Plan","estimated_total_time":"15 minutes",'
                                    '"current_stage_index":1,"stages":[{"stage_id":"stage_1","label":"Focus",'
                                    '"status":"current","goal":"Learn basics"}]}'
                                )
                            }
                        }
                    ]
                }

        client = _StubClient(
            api_key="k",
            base_url="https://open.bigmodel.cn/api/paas/v4",
            model="glm-5.1",
            api_style="chat_completions",
            timeout_seconds=30,
        )

        with patch("app.integrations.llm_generation_client.logger") as logger_mock:
            import asyncio

            payload = asyncio.run(
                client.generate_structured_json(
                    task_type="planning_task",
                    system_prompt="system",
                    task_context={"stage_id": "stage_1"},
                    grounding_payload={"unit_ids": ["u1"]},
                    schema_name="learning_path",
                )
            )

        self.assertEqual(payload["path_title"], "Plan")
        self.assertGreaterEqual(logger_mock.info.call_count, 2)
        start_message = logger_mock.info.call_args_list[0].args[0]
        finish_message = logger_mock.info.call_args_list[-1].args[0]
        self.assertIn("LLM request started", start_message)
        self.assertIn("LLM request succeeded", finish_message)

    def test_generate_structured_json_logs_failure_context(self) -> None:
        class _StubClient(LlmGenerationClient):
            def _post_json(self, payload: dict[str, object]) -> dict[str, object]:
                raise LlmGenerationError("upstream timeout")

        client = _StubClient(
            api_key="k",
            base_url="https://open.bigmodel.cn/api/paas/v4",
            model="glm-5.1",
            api_style="chat_completions",
            timeout_seconds=30,
        )

        with patch("app.integrations.llm_generation_client.logger") as logger_mock:
            with self.assertRaises(LlmGenerationError):
                import asyncio

                asyncio.run(
                    client.generate_structured_json(
                        task_type="card_generation_task",
                        system_prompt="system",
                        task_context={"card_type": "concept_explainer"},
                        grounding_payload={"unit_ids": ["u1"]},
                        schema_name="concept_explainer_body",
                    )
                )

        self.assertGreaterEqual(logger_mock.exception.call_count, 1)
        failure_message = logger_mock.exception.call_args_list[-1].args[0]
        self.assertIn("LLM request failed", failure_message)


class TestCreateRunLlmValidation(unittest.TestCase):
    def setUp(self) -> None:
        self._env_snapshot = {
            key: os.environ.get(key)
            for key in [
                "LLM_ENABLED",
                "LLM_API_KEY",
                "LLM_BASE_URL",
                "LLM_MODEL",
                "LLM_API_STYLE",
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
            "LLM_API_STYLE",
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
