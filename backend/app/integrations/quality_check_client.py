from __future__ import annotations

from app.domain.models import Run


class QualityCheckClient:
    REQUIRED_CORE_SLOTS: tuple[str, ...] = (
        "learning_path",
        "concept_explainer",
        "knowledge_map",
        "practice_set",
        "code_demo",
    )
    TERMINAL_CARD_STATUSES: frozenset[str] = frozenset({"ready", "failed", "partial"})

    def validate_run_completion(self, run: Run) -> None:
        stage_id = run.current_stage
        stage_slots = run.stage_slots.get(stage_id, {})
        missing_slots = [slot for slot in self.REQUIRED_CORE_SLOTS if slot not in stage_slots]
        if missing_slots:
            raise ValueError(f"Run is missing required core slots: {', '.join(missing_slots)}")

        cards_by_slot = {str(card.card_type): card for card in run.cards_by_stage.get(stage_id, [])}
        missing_cards = [slot for slot in self.REQUIRED_CORE_SLOTS if slot not in cards_by_slot]
        if missing_cards:
            raise ValueError(f"Run is missing required core slot cards: {', '.join(missing_cards)}")

        for slot in self.REQUIRED_CORE_SLOTS:
            card = cards_by_slot[slot]
            if str(card.status) not in self.TERMINAL_CARD_STATUSES:
                raise ValueError(f"Required core slot '{slot}' is not terminal.")
            if str(card.status) == "ready":
                if not card.citations:
                    raise ValueError(f"Successful card '{slot}' must include citations.")
                if not card.source_snapshot_ids or not all(snapshot_id for snapshot_id in card.source_snapshot_ids):
                    raise ValueError(f"Successful card '{slot}' must include source snapshot ids.")
