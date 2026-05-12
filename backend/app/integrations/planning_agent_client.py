from __future__ import annotations

from app.domain.models import RetrievalSnapshot


class PlanningAgentClient:
    def build_learning_path(
        self,
        *,
        learner_profile: dict[str, object],
        snapshot: RetrievalSnapshot,
        current_stage: str,
    ) -> dict[str, object]:
        weak_topics = [str(topic) for topic in learner_profile.get("weak_topics", [])]
        topic_text = " / ".join(weak_topics[:3]) if weak_topics else "core topics"
        unit_count = snapshot.unit_count
        duration = max(12, unit_count * 4)

        return {
            "path_title": f"Clarify {topic_text}, then reinforce with practice and code",
            "estimated_total_time": f"{duration} minutes",
            "current_stage_index": 1,
            "stages": [
                {
                    "stage_id": current_stage,
                    "label": "Clarify core distinctions",
                    "status": "current",
                    "goal": f"Separate the essential ideas inside {topic_text}.",
                },
                {
                    "stage_id": "stage_2_practice",
                    "label": "Practice and validate",
                    "status": "upcoming",
                    "goal": "Use short exercises to confirm the concepts are stable.",
                },
            ],
        }
