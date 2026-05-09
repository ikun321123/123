from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.application.create_run_service import CreateRunCommand
from app.dependencies import container
from app.main import create_app


def main() -> None:
    app = create_app()
    assert app is not None

    service = container.create_run_service()
    result = service.execute(
        CreateRunCommand(
            user_input="我树和图很弱，准备期末。",
            goal_type="final-exam",
            time_budget="7_days",
            preferred_resource_style=["explanation", "quiz"],
            course_scope=["tree", "graph", "sorting"],
            idempotency_key="smoke-001",
        )
    )
    asyncio.run(container.orchestrator.advance_run(result.run_id))

    run = container.run_repository.get_by_run_id(result.run_id)
    events = container.event_repository.list_by_run_id(result.run_id)

    assert run is not None
    assert run["run_id"] == result.run_id
    assert events
    assert events[0]["event_type"] == "run_created"
    assert run["status"] == "completed"
    assert run["cards_by_stage"]["stage_1_foundation"]

    print("SMOKE_OK", result.run_id)


if __name__ == "__main__":
    main()
