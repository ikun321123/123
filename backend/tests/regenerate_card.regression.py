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
            user_input="I need a refreshable learning package.",
            goal_type="final-exam",
            time_budget="7_days",
            preferred_resource_style=["explanation", "quiz"],
            course_scope=["tree", "graph"],
            idempotency_key="regenerate-regression-001",
        )
    )

    await container.orchestrator.advance_run(result.run_id)
    run = container.run_repository.get_by_run_id(result.run_id)
    assert run is not None

    current_stage = run["current_stage"]
    cards = run["cards_by_stage"][current_stage]
    target_card = cards[0]

    regeneration = await container.create_run_card_regeneration_handler().regenerate_card(
        result.run_id,
        card_id=target_card["card_id"],
        stage_id=current_stage,
    )
    updated_run = container.run_repository.get_by_run_id(result.run_id)
    events = container.event_repository.list_by_run_id(result.run_id)

    assert regeneration["status"] == "accepted", regeneration
    assert updated_run is not None
    updated_card = next(card for card in updated_run["cards_by_stage"][current_stage] if card["card_id"] == target_card["card_id"])
    assert updated_card["status"] == "ready", updated_card
    assert updated_card["body"]["refresh_count"] == 1, updated_card
    assert [event["event_type"] for event in events[-2:]] == ["card_regeneration_started", "card_ready"], events[-2:]

    print("REGENERATE_FLOW_OK", result.run_id, target_card["card_id"])


if __name__ == "__main__":
    asyncio.run(main())
