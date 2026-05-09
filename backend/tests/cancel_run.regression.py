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
            user_input="I want to cancel this run midway.",
            goal_type="final-exam",
            time_budget="7_days",
            preferred_resource_style=["explanation"],
            course_scope=["tree"],
            idempotency_key="cancel-regression-001",
        )
    )

    cancellation = await container.create_run_cancellation_handler().cancel_run(result.run_id)
    run = container.run_repository.get_by_run_id(result.run_id)
    events = container.event_repository.list_by_run_id(result.run_id)

    assert cancellation["status"] == "cancelling", cancellation
    assert run is not None
    assert run["status"] == "cancelled", run
    assert run["cancel_state"] == "cancelled", run
    assert [event["event_type"] for event in events[-2:]] == ["run_status", "run_cancelled"], events
    assert events[-2]["payload"]["status"] == "cancelling", events[-2]
    assert events[-1]["payload"]["status"] == "cancelled", events[-1]

    print("CANCEL_FLOW_OK", result.run_id)


if __name__ == "__main__":
    asyncio.run(main())
