from __future__ import annotations

import asyncio
import json
import os
from dataclasses import dataclass
from typing import Any
from urllib import error, request

from app.domain import validate_schema_payload


def _is_truthy(value: str | None) -> bool:
    if value is None:
        return False
    return value.strip().lower() in {"1", "true", "yes", "on"}


class LlmConfigurationError(RuntimeError):
    """Raised when queue-backed LLM generation is enabled but misconfigured."""


class LlmGenerationError(RuntimeError):
    """Raised when the upstream LLM request fails or returns invalid output."""


@dataclass(slots=True)
class LlmGenerationClient:
    api_key: str
    base_url: str
    model: str
    timeout_seconds: int = 30

    @classmethod
    def is_enabled_from_env(cls) -> bool:
        return _is_truthy(os.getenv("LLM_ENABLED"))

    @classmethod
    def from_env(cls) -> LlmGenerationClient:
        if not cls.is_enabled_from_env():
            raise LlmConfigurationError("Queue-backed LLM generation is disabled.")

        api_key = os.getenv("LLM_API_KEY", "").strip()
        base_url = os.getenv("LLM_BASE_URL", "").strip()
        model = os.getenv("LLM_MODEL", "").strip()
        timeout_raw = os.getenv("LLM_TIMEOUT_SECONDS", "30").strip()

        missing = [
            name
            for name, value in (
                ("LLM_API_KEY", api_key),
                ("LLM_BASE_URL", base_url),
                ("LLM_MODEL", model),
            )
            if not value
        ]
        if missing:
            joined = ", ".join(missing)
            raise LlmConfigurationError(
                f"Queue-backed LLM generation is enabled but missing required configuration: {joined}."
            )

        try:
            timeout_seconds = int(timeout_raw)
        except ValueError as exc:
            raise LlmConfigurationError("LLM_TIMEOUT_SECONDS must be an integer.") from exc

        if timeout_seconds <= 0:
            raise LlmConfigurationError("LLM_TIMEOUT_SECONDS must be greater than zero.")

        return cls(
            api_key=api_key,
            base_url=base_url.rstrip("/"),
            model=model,
            timeout_seconds=timeout_seconds,
        )

    def build_request_payload(
        self,
        *,
        task_type: str,
        system_prompt: str,
        task_context: dict[str, object],
        grounding_payload: dict[str, object],
        schema_name: str,
    ) -> dict[str, object]:
        return {
            "model": self.model,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": schema_name},
            },
            "input": {
                "system_prompt": system_prompt,
                "task_context": task_context,
                "grounding_payload": grounding_payload,
            },
            "metadata": {
                "task_type": task_type,
                "schema_name": schema_name,
            },
        }

    async def generate_structured_json(
        self,
        *,
        task_type: str,
        system_prompt: str,
        task_context: dict[str, object],
        grounding_payload: dict[str, object],
        schema_name: str,
    ) -> dict[str, object]:
        payload = self.build_request_payload(
            task_type=task_type,
            system_prompt=system_prompt,
            task_context=task_context,
            grounding_payload=grounding_payload,
            schema_name=schema_name,
        )
        response_payload = await asyncio.to_thread(self._post_json, payload)
        content = self._extract_response_content(response_payload)
        if not isinstance(content, dict):
            raise LlmGenerationError("LLM response did not contain a structured JSON object.")
        try:
            return validate_schema_payload(schema_name, content)
        except Exception as exc:  # pragma: no cover - exact pydantic shape is covered elsewhere
            raise LlmGenerationError(f"LLM response failed schema validation for '{schema_name}'.") from exc

    def _post_json(self, payload: dict[str, object]) -> dict[str, object]:
        target_url = f"{self.base_url}/responses"
        raw_body = json.dumps(payload).encode("utf-8")
        http_request = request.Request(
            target_url,
            data=raw_body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with request.urlopen(http_request, timeout=self.timeout_seconds) as response:
                body = response.read().decode("utf-8")
        except error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise LlmGenerationError(f"LLM request failed with HTTP {exc.code}: {detail}") from exc
        except error.URLError as exc:
            raise LlmGenerationError(f"LLM request failed: {exc.reason}") from exc

        try:
            parsed = json.loads(body)
        except json.JSONDecodeError as exc:
            raise LlmGenerationError("LLM response was not valid JSON.") from exc

        if not isinstance(parsed, dict):
            raise LlmGenerationError("LLM response payload must be a JSON object.")
        return parsed

    def _extract_response_content(self, response_payload: dict[str, Any]) -> Any:
        if "output" in response_payload and isinstance(response_payload["output"], dict):
            return response_payload["output"]
        if "content" in response_payload and isinstance(response_payload["content"], dict):
            return response_payload["content"]
        if "json" in response_payload and isinstance(response_payload["json"], dict):
            return response_payload["json"]
        return response_payload
