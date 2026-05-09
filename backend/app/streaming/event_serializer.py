from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import date, datetime
from typing import Any


class EventSerializer:
    """Serialize structured event dictionaries into SSE wire format."""

    def serialize(self, message: Mapping[str, Any]) -> str:
        event_name = str(message.get("event", "message"))
        data = message.get("data", {})
        event_id = message.get("id")
        retry = message.get("retry")

        lines: list[str] = []
        if event_id is not None:
            lines.append(f"id: {event_id}")

        lines.append(f"event: {event_name}")

        if retry is not None:
            lines.append(f"retry: {int(retry)}")

        payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), default=self._json_default)
        for line in payload.splitlines() or ["{}"]:
            lines.append(f"data: {line}")

        return "\n".join(lines) + "\n\n"

    @staticmethod
    def _json_default(value: Any) -> Any:
        if isinstance(value, (datetime, date)):
            return value.isoformat()
        if hasattr(value, "model_dump"):
            return value.model_dump()
        if hasattr(value, "__dict__"):
            return value.__dict__
        return str(value)
