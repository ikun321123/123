from __future__ import annotations

from app.domain import learner_profile_value, validate_schema_payload
from app.domain.models import RetrievalSnapshot
from app.integrations.retrieval_client import ensure_snapshot_has_grounding


class PlanningAgentClient:
    def __init__(self, *, llm_client=None) -> None:
        self._llm_client = llm_client

    async def build_learning_path(
        self,
        *,
        learner_profile: dict[str, object],
        snapshot: RetrievalSnapshot,
        current_stage: str,
    ) -> dict[str, object]:
        grounded_snapshot = ensure_snapshot_has_grounding(snapshot)
        if self._llm_client is None:
            return self._build_deterministic_learning_path(
                learner_profile=learner_profile,
                snapshot=grounded_snapshot,
                current_stage=current_stage,
            )

        learning_path = await self._llm_client.generate_structured_json(
            task_type="planning_task",
            system_prompt=(
                "Create a grounded learning path using only the frozen retrieval snapshot. "
                "Return only a single valid JSON object that matches the learning_path schema. "
                "The top-level JSON object must contain these fields directly: "
                "\"path_title\": string, "
                "\"estimated_total_time\": string, "
                "\"current_stage_index\": integer, "
                "\"stages\": array of objects. "
                "Each object inside \"stages\" must contain exactly these fields: "
                "\"stage_id\": string, "
                "\"label\": string, "
                "\"status\": string, "
                "\"goal\": string. "
                "Do not include alternate or extra stage fields such as "
                "\"stage_title\", \"stage_description\", \"estimated_time\", \"unit_ids\", or \"resource_styles\". "
                "Do not wrap the result in a top-level \"learning_path\" property. "
                "Do not wrap the JSON in markdown fences. "
                "Do not include any explanation, preface, or trailing text. "
                "Use double-quoted JSON keys and string values. "
                "Provide a practical first stage and a clear next stage."
            ),
            task_context={
                "learner_profile": learner_profile,
                "current_stage": current_stage,
            },
            grounding_payload=grounded_snapshot.to_dict(),
            schema_name="learning_path",
        )
        return validate_schema_payload("learning_path", learning_path)

    def _build_deterministic_learning_path(
        self,
        *,
        learner_profile: dict[str, object],
        snapshot: RetrievalSnapshot,
        current_stage: str,
    ) -> dict[str, object]:
        weak_topics = [
            str(topic)
            for topic in learner_profile_value(learner_profile, "weak_topics", [])
        ]
        topic_text = " / ".join(weak_topics[:3]) if weak_topics else "core topics"
        unit_count = snapshot.unit_count
        duration = max(12, unit_count * 4)
        return validate_schema_payload(
            "learning_path",
            {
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
            },
        )
