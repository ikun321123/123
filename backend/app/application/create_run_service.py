from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from app.integrations.llm_generation_client import LlmGenerationClient


UTC = timezone.utc


@dataclass(slots=True)
class CreateRunCommand:
    user_input: str
    goal_type: str | None = None
    time_budget: str | None = None
    preferred_resource_style: list[str] | None = None
    course_scope: list[str] | None = None
    idempotency_key: str | None = None


@dataclass(slots=True)
class CreateRunResult:
    run_id: str
    status: str
    current_stage: str
    stream_url: str
    poll_url: str
    created_at: str


class CreateRunService:
    def __init__(self, run_repository: Any, event_repository: Any) -> None:
        self._run_repository = run_repository
        self._event_repository = event_repository

    def execute(self, command: CreateRunCommand) -> CreateRunResult:
        if command.idempotency_key:
            existing = self._run_repository.get_by_idempotency_key(command.idempotency_key)
            if existing is not None:
                return CreateRunResult(
                    run_id=existing["run_id"],
                    status=existing["status"],
                    current_stage=existing["current_stage"],
                    stream_url=f"/api/runs/{existing['run_id']}/stream",
                    poll_url=f"/api/runs/{existing['run_id']}",
                    created_at=existing["created_at"],
                )

        self._validate_llm_configuration_if_enabled()

        now = datetime.now(UTC)
        run_id = f"run_{uuid4().hex[:12]}"
        stage_id = "stage_1_foundation"
        run = {
            "run_id": run_id,
            "idempotency_key": command.idempotency_key,
            "status": "pending",
            "current_stage": stage_id,
            "learner_profile": {
                "weak_topics": command.course_scope or ["tree", "graph", "sorting"],
                "goal_type": command.goal_type or "unknown",
                "goal_depth": "foundation_to_practice",
                "time_budget": command.time_budget or "unspecified",
                "preferred_resource_style": command.preferred_resource_style or [],
                "prior_knowledge": "partial",
                "common_mistake_signals": [],
            },
            "retrieval_snapshot_summary": None,
            "learning_path": {
                "path_title": "学习路径待生成",
                "estimated_total_time": "待计算",
                "current_stage_index": 1,
                "stages": [
                    {
                        "stage_id": stage_id,
                        "label": "理解核心差异",
                        "status": "current",
                        "goal": "等待学习骨架生成",
                    }
                ],
            },
            "cards_by_stage": {stage_id: []},
            "sidebar_summary": {
                "input_summary": command.user_input,
                "latest_key_events": ["已创建学习包任务"],
            },
            "timeouts": {
                "run_deadline_at": (now + timedelta(minutes=2)).isoformat(),
            },
            "cancel_state": "active",
            "created_at": now.isoformat(),
            "updated_at": now.isoformat(),
        }
        self._run_repository.save(run)
        self._event_repository.append(
            {
                "event_id": f"evt_{uuid4().hex[:12]}",
                "run_id": run_id,
                "event_type": "run_created",
                "stage": "system",
                "payload": {"message": "已创建学习包任务"},
                "created_at": now.isoformat(),
            }
        )
        return CreateRunResult(
            run_id=run_id,
            status=run["status"],
            current_stage=stage_id,
            stream_url=f"/api/runs/{run_id}/stream",
            poll_url=f"/api/runs/{run_id}",
            created_at=run["created_at"],
        )

    def _validate_llm_configuration_if_enabled(self) -> None:
        if not LlmGenerationClient.is_enabled_from_env():
            return
        LlmGenerationClient.from_env()
