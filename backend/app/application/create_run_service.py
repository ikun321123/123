from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from app.domain import create_learner_profile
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
    student_id: str | None = None


@dataclass(slots=True)
class CreateRunResult:
    run_id: str
    status: str
    current_stage: str
    stream_url: str
    poll_url: str
    created_at: str


class CreateRunService:
    def __init__(
        self,
        run_repository: Any,
        event_repository: Any,
        *,
        student_profile_repository: Any | None = None,
    ) -> None:
        self._run_repository = run_repository
        self._event_repository = event_repository
        self._student_profile_repository = student_profile_repository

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
        learner_profile = self._build_learner_profile(command)
        run = {
            "run_id": run_id,
            "idempotency_key": command.idempotency_key,
            "student_id": command.student_id,
            "status": "pending",
            "current_stage": stage_id,
            "learner_profile": learner_profile,
            "retrieval_snapshot_summary": None,
            "learning_path": {
                "path_title": "学习路径生成中",
                "estimated_total_time": "待估算",
                "current_stage_index": 1,
                "stages": [
                    {
                        "stage_id": stage_id,
                        "label": "夯实核心概念",
                        "status": "current",
                        "goal": "等待系统生成个性化学习内容",
                    }
                ],
            },
            "cards_by_stage": {stage_id: []},
            "sidebar_summary": {
                "input_summary": command.user_input,
                "latest_key_events": ["已创建学习任务"],
            },
            "timeouts": {
                "run_deadline_at": (now + timedelta(minutes=2)).isoformat(),
            },
            "cancel_state": "active",
            "created_at": now.isoformat(),
            "updated_at": now.isoformat(),
        }
        self._run_repository.save(run)
        if command.student_id and self._student_profile_repository is not None:
            self._student_profile_repository.upsert(
                student_id=command.student_id,
                learner_profile=learner_profile,
                source="create_run",
            )
        self._event_repository.append(
            {
                "event_id": f"evt_{uuid4().hex[:12]}",
                "run_id": run_id,
                "event_type": "run_created",
                "stage": "system",
                "payload": {"message": "已创建学习任务"},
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

    def _build_learner_profile(self, command: CreateRunCommand) -> dict[str, Any]:
        if command.student_id and self._student_profile_repository is not None:
            existing = self._student_profile_repository.get(command.student_id)
            if existing is not None:
                return deepcopy(existing["latest_profile"])

        return create_learner_profile(
            learning_goal=command.goal_type or "unknown",
            weak_topics=command.course_scope or ["tree", "graph", "sorting"],
            resource_preference=command.preferred_resource_style or [],
            time_budget=command.time_budget or "unspecified",
        )

    def _validate_llm_configuration_if_enabled(self) -> None:
        if not LlmGenerationClient.is_enabled_from_env():
            return
        LlmGenerationClient.from_env()
