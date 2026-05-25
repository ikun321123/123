from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any


UTC = timezone.utc


class UpdateLearnerProfileService:
    def apply_followup(
        self,
        learner_profile: dict[str, Any],
        followup_message: str,
    ) -> dict[str, Any]:
        updated = deepcopy(learner_profile)
        lowered = followup_message.lower()
        updated_at = datetime.now(UTC).isoformat()

        if "code" in lowered or "代码" in followup_message:
            updated["resource_preference"]["value"] = ["code-demo"]
            updated["resource_preference"]["evidence"] = (
                "Followup requested more code-focused material."
            )
            updated["resource_preference"]["updated_at"] = updated_at

        if "graph" in lowered or "图" in followup_message:
            updated["weak_topics"]["value"] = ["graph"]
            updated["weak_topics"]["evidence"] = (
                "Followup explicitly called out graphs as the weaker topic."
            )
            updated["weak_topics"]["updated_at"] = updated_at

        if "3 day" in lowered or "3 days" in lowered or "3天" in followup_message or "3 天" in followup_message:
            updated["time_budget"]["value"] = "3_days"
            updated["time_budget"]["evidence"] = (
                "Followup reduced the available study window to three days."
            )
            updated["time_budget"]["updated_at"] = updated_at

        updated["last_updated_at"] = updated_at
        return updated
