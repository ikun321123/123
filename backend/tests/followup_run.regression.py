from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.create_run_service import CreateRunCommand
from app.dependencies import container


async def main() -> None:
    service = container.create_run_service()
    result = service.execute(
        CreateRunCommand(
            user_input="I need a study pack for trees and graphs.",
            goal_type="final-exam",
            time_budget="7_days",
            preferred_resource_style=["explanation", "quiz"],
            course_scope=["tree", "graph"],
            idempotency_key="followup-regression-001",
        )
    )

    await container.orchestrator.advance_run(result.run_id)
    followup_message = "Focus on binary tree traversal first and add harder practice next."

    response = await container.create_run_followup_handler().submit_followup(
        result.run_id,
        message=followup_message,
        mode="run_revision",
    )
    updated_run = container.run_repository.get_by_run_id(result.run_id)
    events = container.event_repository.list_by_run_id(result.run_id)

    assert response["status"] == "streaming", response
    assert updated_run is not None
    assert updated_run["status"] == "completed", updated_run
    assert updated_run["sidebar_summary"]["input_summary"] == followup_message, updated_run["sidebar_summary"]
    assert any(event["event_type"] == "run_status" for event in events), events
    assert events[-1]["event_type"] == "run_completed", events[-1]

    print("FOLLOWUP_FLOW_OK", result.run_id)


if __name__ == "__main__":
    asyncio.run(main())
