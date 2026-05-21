from __future__ import annotations

import asyncio
import json
import logging
import os
import socket
import ssl
import time
from dataclasses import dataclass
from typing import Any
from urllib import error, request

from app.domain import validate_schema_payload
from pydantic import ValidationError

logger = logging.getLogger(__name__)


def _is_truthy(value: str | None) -> bool:
    if value is None:
        return False
    return value.strip().lower() in {"1", "true", "yes", "on"}


class LlmConfigurationError(RuntimeError):
    """Raised when queue-backed LLM generation is enabled but misconfigured."""


class LlmGenerationError(RuntimeError):
    """Raised when the upstream LLM request fails or returns invalid output."""


def _is_transient_network_error(exc: Exception) -> bool:
    if isinstance(exc, TimeoutError | socket.timeout | ssl.SSLEOFError):
        return True
    if isinstance(exc, error.URLError):
        reason = exc.reason
        if isinstance(reason, TimeoutError | socket.timeout | ssl.SSLEOFError):
            return True
        if isinstance(reason, str):
            lowered = reason.lower()
            return "unexpected eof while reading" in lowered or "timed out" in lowered
    return False


def _strip_known_json_wrappers(raw: str) -> str:
    text = raw.strip()
    if text.startswith("<think>") and "</think>" in text:
        _, _, remainder = text.partition("</think>")
        text = remainder.strip()
    if text.startswith("<|begin_of_box|>") and text.endswith("<|end_of_box|>"):
        text = text[len("<|begin_of_box|>") : -len("<|end_of_box|>")].strip()
    return text


@dataclass(slots=True)
class LlmGenerationClient:
    api_key: str
    base_url: str
    model: str
    api_style: str = "responses"
    timeout_seconds: int = 120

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
        api_style = os.getenv("LLM_API_STYLE", "responses").strip().lower()
        timeout_raw = os.getenv("LLM_TIMEOUT_SECONDS", "60").strip()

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
        if api_style not in {"responses", "chat_completions"}:
            raise LlmConfigurationError("LLM_API_STYLE must be either 'responses' or 'chat_completions'.")

        return cls(
            api_key=api_key,
            base_url=base_url.rstrip("/"),
            model=model,
            api_style=api_style,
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
        if self.api_style == "chat_completions":
            payload: dict[str, object] = {
                "model": self.model,
                "messages": [
                    {
                        "role": "system",
                        "content": system_prompt,
                    },
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "task_type": task_type,
                                "schema_name": schema_name,
                                "task_context": task_context,
                                "grounding_payload": grounding_payload,
                                "instruction": "Return only valid JSON matching the requested schema.",
                            },
                            ensure_ascii=False,
                        ),
                    },
                ],
                "stream": False,
                "temperature": 0.2,
            }
            if self._supports_json_object_response_format():
                payload["response_format"] = {"type": "json_object"}
            return payload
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
        start = time.perf_counter()
        logger.info(
            "LLM request started task_type=%s schema_name=%s api_style=%s model=%s",
            task_type,
            schema_name,
            self.api_style,
            self.model,
        )
        try:
            response_payload = await asyncio.to_thread(self._post_json, payload)
        except Exception:
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            logger.exception(
                "LLM request failed task_type=%s schema_name=%s api_style=%s model=%s elapsed_ms=%s",
                task_type,
                schema_name,
                self.api_style,
                self.model,
                elapsed_ms,
            )
            raise
        try:
            content = self._extract_response_content(response_payload)
        except LlmGenerationError as exc:
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            logger.exception(
                "LLM normalization failed task_type=%s schema_name=%s api_style=%s model=%s elapsed_ms=%s",
                task_type,
                schema_name,
                self.api_style,
                self.model,
                elapsed_ms,
            )
            raise LlmGenerationError(
                f"LLM response normalization failed for '{schema_name}': {exc}"
            ) from exc
        if not isinstance(content, dict):
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            logger.error(
                "LLM response did not contain object task_type=%s schema_name=%s api_style=%s model=%s elapsed_ms=%s content_type=%s",
                task_type,
                schema_name,
                self.api_style,
                self.model,
                elapsed_ms,
                type(content).__name__,
            )
            raise LlmGenerationError("LLM response did not contain a structured JSON object.")
        content = self._apply_schema_compatibility(schema_name=schema_name, content=content)
        try:
            normalized = validate_schema_payload(schema_name, content)
        except ValidationError as exc:
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            logger.exception(
                "LLM schema validation failed task_type=%s schema_name=%s api_style=%s model=%s elapsed_ms=%s",
                task_type,
                schema_name,
                self.api_style,
                self.model,
                elapsed_ms,
            )
            raise LlmGenerationError(
                f"LLM response failed schema validation for '{schema_name}': {exc}"
            ) from exc
        except Exception as exc:  # pragma: no cover - exact pydantic shape is covered elsewhere
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            logger.exception(
                "LLM unexpected validation failure task_type=%s schema_name=%s api_style=%s model=%s elapsed_ms=%s",
                task_type,
                schema_name,
                self.api_style,
                self.model,
                elapsed_ms,
            )
            raise LlmGenerationError(f"LLM response failed schema validation for '{schema_name}'.") from exc
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        logger.info(
            "LLM request succeeded task_type=%s schema_name=%s api_style=%s model=%s elapsed_ms=%s",
            task_type,
            schema_name,
            self.api_style,
            self.model,
            elapsed_ms,
        )
        return normalized

    def _post_json(self, payload: dict[str, object]) -> dict[str, object]:
        last_error: Exception | None = None
        for attempt in range(2):
            try:
                return self._perform_http_json_request(payload)
            except Exception as exc:
                last_error = exc
                if attempt == 1 or not _is_transient_network_error(exc):
                    break
                time.sleep(0.4)
        assert last_error is not None
        raise last_error

    def _perform_http_json_request(self, payload: dict[str, object]) -> dict[str, object]:
        if self.api_style == "chat_completions":
            target_url = f"{self.base_url}/chat/completions"
        else:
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

    def _supports_json_object_response_format(self) -> bool:
        if self.api_style != "chat_completions":
            return False
        lowered_base_url = self.base_url.lower()
        lowered_model = self.model.lower()
        return "open.bigmodel.cn" in lowered_base_url or lowered_model.startswith("glm-")

    def _parse_json_object(self, raw: str, *, error_message: str) -> dict[str, object]:
        normalized = _strip_known_json_wrappers(raw)
        try:
            parsed = json.loads(normalized)
        except json.JSONDecodeError as exc:
            raise LlmGenerationError(error_message) from exc
        if not isinstance(parsed, dict):
            raise LlmGenerationError("LLM chat completion content must decode to a JSON object.")
        return parsed

    def _extract_chat_message_content(self, message: dict[str, Any]) -> dict[str, object]:
        content = message.get("content")
        if isinstance(content, dict):
            return content
        if isinstance(content, str):
            return self._parse_json_object(
                content,
                error_message="LLM chat completion content was not valid JSON.",
            )
        if isinstance(content, list):
            text_parts: list[str] = []
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "text" and isinstance(block.get("text"), str):
                    text_parts.append(block["text"])
            if text_parts:
                return self._parse_json_object(
                    "".join(text_parts),
                    error_message="LLM chat completion text blocks were not valid JSON.",
                )
            raise LlmGenerationError("LLM chat completion content blocks did not contain usable text.")
        if content is None:
            if message.get("tool_calls"):
                raise LlmGenerationError("LLM chat completion returned tool_calls instead of structured JSON content.")
            if message.get("reasoning_content") or message.get("reasoning"):
                raise LlmGenerationError("LLM chat completion returned reasoning-only content without structured JSON.")
        raise LlmGenerationError("LLM chat completion did not contain structured JSON content.")

    def _apply_schema_compatibility(
        self,
        *,
        schema_name: str,
        content: dict[str, object],
    ) -> dict[str, object]:
        if schema_name == "learning_path" and set(content.keys()) == {"learning_path"}:
            nested = content.get("learning_path")
            if isinstance(nested, dict):
                return nested
        return content

    def _extract_response_content(self, response_payload: dict[str, Any]) -> Any:
        if "output" in response_payload and isinstance(response_payload["output"], dict):
            return response_payload["output"]
        if "content" in response_payload and isinstance(response_payload["content"], dict):
            return response_payload["content"]
        if "json" in response_payload and isinstance(response_payload["json"], dict):
            return response_payload["json"]
        if "choices" in response_payload and isinstance(response_payload["choices"], list):
            first_choice = response_payload["choices"][0] if response_payload["choices"] else None
            if isinstance(first_choice, dict):
                message = first_choice.get("message")
                if isinstance(message, dict):
                    return self._extract_chat_message_content(message)
        return response_payload
