from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any


UTC = timezone.utc


class InMemoryStudentProfileRepository:
    def __init__(self) -> None:
        self._profiles: dict[str, dict[str, Any]] = {}

    def get(self, student_id: str) -> dict[str, Any] | None:
        profile = self._profiles.get(student_id)
        return None if profile is None else deepcopy(profile)

    def upsert(
        self,
        *,
        student_id: str,
        learner_profile: dict[str, Any],
        source: str,
    ) -> dict[str, Any]:
        now = datetime.now(UTC).isoformat()
        existing = self._profiles.get(student_id)
        changes = self._build_changes(
            previous_profile=existing["latest_profile"] if existing is not None else None,
            next_profile=learner_profile,
        )
        history_entry = {
            "updated_at": now,
            "source": source,
            "changes": changes,
            "profile": deepcopy(learner_profile),
        }

        if existing is None:
          stored = {
                "student_id": student_id,
                "latest_profile": deepcopy(learner_profile),
                "profile_history": [history_entry],
                "created_at": now,
                "updated_at": now,
            }
        else:
            stored = deepcopy(existing)
            stored["latest_profile"] = deepcopy(learner_profile)
            stored["profile_history"] = [*stored.get("profile_history", []), history_entry]
            stored["updated_at"] = now

        self._profiles[student_id] = stored
        return deepcopy(stored)

    def _build_changes(
        self,
        *,
        previous_profile: dict[str, Any] | None,
        next_profile: dict[str, Any],
    ) -> list[dict[str, Any]]:
        if previous_profile is None:
            return []

        changes: list[dict[str, Any]] = []
        for key, value in next_profile.items():
            if key == "last_updated_at":
                continue
            if not isinstance(value, dict) or "value" not in value:
                continue

            previous_value = previous_profile.get(key, {})
            previous_raw = previous_value.get("value") if isinstance(previous_value, dict) else None
            next_raw = value.get("value")
            if previous_raw == next_raw:
                continue

            changes.append(
                {
                    "field": key,
                    "previous_value": deepcopy(previous_raw),
                    "next_value": deepcopy(next_raw),
                }
            )

        return changes
