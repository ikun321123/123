from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .event_serializer import EventSerializer


class SsePublisher:
    """Thin adapter that turns structured event payloads into SSE frames."""

    def __init__(self, serializer: EventSerializer | None = None) -> None:
        self._serializer = serializer or EventSerializer()

    def publish(self, event: Mapping[str, Any]) -> str:
        return self._serializer.serialize(event)

    def heartbeat(self) -> str:
        return self.publish({"event": "heartbeat", "data": {"ok": True}})
