from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.domain.models import Run, RunEvent


UTC = timezone.utc
DEFAULT_STAGE_ID = "stage_1_foundation"
DEFAULT_RUN_TIMEOUT_MINUTES = 2


def build_pending_run(
    *,
    user_input: str,
    goal_type: str | None = None,
    time_budget: str | None = None,
    preferred_resource_style: list[str] | None = None,
    course_scope: list[str] | None = None,
    idempotency_key: str | None = None,
    run_id: str | None = None,
    now: datetime | None = None,
) -> Run:
    timestamp = now or datetime.now(UTC)
    resolved_run_id = run_id or f"run_{uuid4().hex[:12]}"
    stage_id = DEFAULT_STAGE_ID

    return Run(
        run_id=resolved_run_id,
        idempotency_key=idempotency_key,
        status="pending",
        current_stage=stage_id,
        learner_profile={
            "weak_topics": course_scope or ["tree", "graph", "sorting"],
            "goal_type": goal_type or "unknown",
            "goal_depth": "foundation_to_practice",
            "time_budget": time_budget or "unspecified",
            "preferred_resource_style": preferred_resource_style or [],
            "prior_knowledge": "partial",
            "common_mistake_signals": [],
        },
        retrieval_snapshot_summary=None,
        learning_path={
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
        cards_by_stage={stage_id: []},
        sidebar_summary={
            "input_summary": user_input,
            "latest_key_events": ["已创建学习包任务"],
        },
        timeouts={
            "run_deadline_at": (timestamp + timedelta(minutes=DEFAULT_RUN_TIMEOUT_MINUTES)).isoformat(),
        },
        cancel_state="active",
        created_at=timestamp.isoformat(),
        updated_at=timestamp.isoformat(),
    )


def build_run_created_event(*, run_id: str, now: datetime | None = None) -> RunEvent:
    timestamp = now or datetime.now(UTC)
    return RunEvent(
        event_id=f"evt_{uuid4().hex[:12]}",
        run_id=run_id,
        event_type="run_created",
        stage="system",
        payload={"message": "已创建学习包任务"},
        created_at=timestamp.isoformat(),
    )
