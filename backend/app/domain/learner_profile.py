from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any


UTC = timezone.utc


def create_learner_profile(
    *,
    major_background: str = "unknown",
    learning_goal: str = "unknown",
    knowledge_foundation: str = "partial",
    weak_topics: list[str] | None = None,
    cognitive_style: str = "example_first",
    resource_preference: list[str] | None = None,
    time_budget: str = "unspecified",
) -> dict[str, Any]:
    updated_at = datetime.now(UTC).isoformat()
    return {
        "major_background": {
            "value": major_background,
            "summary": "Current academic or disciplinary context inferred for this learner.",
            "updated_at": updated_at,
        },
        "learning_goal": {
            "value": learning_goal,
            "summary": "Immediate study objective used to shape the learning run.",
            "updated_at": updated_at,
        },
        "knowledge_foundation": {
            "value": knowledge_foundation,
            "summary": "Estimated starting familiarity before the personalized package is generated.",
            "updated_at": updated_at,
        },
        "weak_topics": {
            "value": list(weak_topics or ["tree", "graph", "sorting"]),
            "summary": "Topics currently treated as the highest-priority weak areas.",
            "updated_at": updated_at,
        },
        "cognitive_style": {
            "value": cognitive_style,
            "summary": "Preferred explanation style used to bias generated resources.",
            "updated_at": updated_at,
        },
        "resource_preference": {
            "value": list(resource_preference or []),
            "summary": "Formats the learner currently prefers to receive first.",
            "updated_at": updated_at,
        },
        "time_budget": {
            "value": time_budget,
            "summary": "Time window used to keep the package realistic.",
            "updated_at": updated_at,
        },
        "last_updated_at": updated_at,
    }


def learner_profile_value(
    learner_profile: dict[str, Any],
    key: str,
    default: Any = None,
) -> Any:
    raw_value = learner_profile.get(key, default)
    if isinstance(raw_value, dict) and "value" in raw_value:
        return deepcopy(raw_value["value"])
    return deepcopy(raw_value)
