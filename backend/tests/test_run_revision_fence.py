from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain.models import ResourceCard, Run
from app.persistence.in_memory import InMemoryRunRepository


class TestRunRevisionFence(unittest.TestCase):
    def test_set_cards_for_stage_assigns_default_slot_identity_to_stored_cards(self) -> None:
        run = Run(
            run_id="run_1",
            status="streaming",
            current_stage="stage_1_foundation",
            learner_profile={},
            learning_path={},
            cards_by_stage={},
            sidebar_summary={},
            timeouts={},
            generation_revision=2,
            created_at="t1",
            updated_at="t1",
        )

        run.set_cards_for_stage(
            "stage_1_foundation",
            [
                ResourceCard(
                    card_id="card-1",
                    run_id="run_1",
                    stage_id="stage_1_foundation",
                    card_type="concept_explainer",
                    title="Concept",
                    status="pending",
                )
            ],
        )

        stored_card = run.cards_by_stage["stage_1_foundation"][0]
        self.assertEqual(stored_card.slot_key, "stage_1_foundation:concept_explainer")
        self.assertEqual(
            run.stage_slots["stage_1_foundation"]["concept_explainer"],
            "stage_1_foundation:concept_explainer",
        )

    def test_set_cards_for_stage_rebuilds_slot_metadata_for_full_stage_replacement(self) -> None:
        run = Run(
            run_id="run_1",
            status="streaming",
            current_stage="stage_1_foundation",
            learner_profile={},
            learning_path={},
            cards_by_stage={
                "stage_1_foundation": [
                    ResourceCard(
                        card_id="card-1",
                        run_id="run_1",
                        stage_id="stage_1_foundation",
                        card_type="concept_explainer",
                        title="Concept",
                        slot_key="stage_1_foundation:concept_explainer",
                    ),
                    ResourceCard(
                        card_id="card-2",
                        run_id="run_1",
                        stage_id="stage_1_foundation",
                        card_type="practice_set",
                        title="Practice",
                        slot_key="stage_1_foundation:practice_set",
                    ),
                ]
            },
            stage_slots={
                "stage_1_foundation": {
                    "concept_explainer": "stage_1_foundation:concept_explainer",
                    "practice_set": "stage_1_foundation:practice_set",
                }
            },
            sidebar_summary={},
            timeouts={},
            generation_revision=2,
            created_at="t1",
            updated_at="t1",
        )

        run.set_cards_for_stage(
            "stage_1_foundation",
            [
                ResourceCard(
                    card_id="card-3",
                    run_id="run_1",
                    stage_id="stage_1_foundation",
                    card_type="knowledge_map",
                    title="Knowledge map",
                )
            ],
        )

        self.assertEqual(
            list(run.stage_slots["stage_1_foundation"].keys()),
            ["knowledge_map"],
        )
        self.assertNotIn("practice_set", run.stage_slots["stage_1_foundation"])
        self.assertEqual(len(run.cards_by_stage["stage_1_foundation"]), 1)

    def test_slot_upsert_rejects_stale_revision_and_preserves_sibling_slots(self) -> None:
        repo = InMemoryRunRepository(
            [
                Run(
                    run_id="run_1",
                    status="streaming",
                    current_stage="stage_1_foundation",
                    learner_profile={},
                    learning_path={},
                    cards_by_stage={
                        "stage_1_foundation": [
                            ResourceCard(
                                card_id="existing-practice",
                                run_id="run_1",
                                stage_id="stage_1_foundation",
                                card_type="practice_set",
                                title="Practice",
                                status="ready",
                                slot_key="stage_1_foundation:practice_set",
                            )
                        ]
                    },
                    sidebar_summary={},
                    timeouts={},
                    generation_revision=2,
                    run_deadline_at="t9",
                    stage_slots={
                        "stage_1_foundation": {
                            "concept_explainer": "stage_1_foundation:concept_explainer",
                            "practice_set": "stage_1_foundation:practice_set",
                        }
                    },
                    created_at="t1",
                    updated_at="t1",
                )
            ]
        )

        stale_write = repo.upsert_card_for_slot(
            run_id="run_1",
            stage_id="stage_1_foundation",
            card_type="concept_explainer",
            generation_revision=1,
            card=ResourceCard(
                card_id="stale-card",
                run_id="run_1",
                stage_id="stage_1_foundation",
                card_type="concept_explainer",
                title="Old shell",
                status="failed",
                retryable=True,
                slot_key="wrong-value",
            ),
            updated_at="t2",
        )

        self.assertFalse(stale_write)
        after_stale = repo.get_model_by_run_id("run_1")
        self.assertIsNotNone(after_stale)
        assert after_stale is not None
        self.assertEqual(len(after_stale.cards_by_stage["stage_1_foundation"]), 1)
        self.assertEqual(after_stale.cards_by_stage["stage_1_foundation"][0].card_type, "practice_set")
        self.assertEqual(after_stale.updated_at, "t1")

        fresh_write = repo.upsert_card_for_slot(
            run_id="run_1",
            stage_id="stage_1_foundation",
            card_type="concept_explainer",
            generation_revision=2,
            card=ResourceCard(
                card_id="card-1",
                run_id="run_1",
                stage_id="stage_1_foundation",
                card_type="concept_explainer",
                title="Concept shell",
                status="failed",
                is_shell=True,
                retryable=True,
                error={"code": "timeout", "message": "Generation timed out"},
            ),
            updated_at="t3",
        )

        self.assertTrue(fresh_write)
        saved = repo.get_model_by_run_id("run_1")
        self.assertIsNotNone(saved)
        assert saved is not None
        stage_cards = saved.cards_by_stage["stage_1_foundation"]
        self.assertEqual([card.card_type for card in stage_cards], ["practice_set", "concept_explainer"])
        concept_card = next(card for card in stage_cards if card.card_type == "concept_explainer")
        self.assertEqual(concept_card.slot_key, "stage_1_foundation:concept_explainer")
        self.assertTrue(concept_card.is_shell)
        self.assertTrue(concept_card.retryable)
        self.assertEqual(concept_card.status, "failed")
        self.assertEqual(saved.stage_slots["stage_1_foundation"]["concept_explainer"], concept_card.slot_key)
        self.assertEqual(saved.updated_at, "t3")

    def test_slot_upsert_rejects_mismatched_card_identity(self) -> None:
        repo = InMemoryRunRepository(
            [
                Run(
                    run_id="run_1",
                    status="streaming",
                    current_stage="stage_1_foundation",
                    learner_profile={},
                    learning_path={},
                    cards_by_stage={},
                    sidebar_summary={},
                    timeouts={},
                    generation_revision=2,
                    created_at="t1",
                    updated_at="t1",
                )
            ]
        )

        accepted = repo.upsert_card_for_slot(
            run_id="run_1",
            stage_id="stage_1_foundation",
            card_type="concept_explainer",
            generation_revision=2,
            card=ResourceCard(
                card_id="card-1",
                run_id="run_1",
                stage_id="stage_1_foundation",
                card_type="practice_set",
                title="Wrong identity",
            ),
            updated_at="t2",
        )

        self.assertFalse(accepted)
        saved = repo.get_model_by_run_id("run_1")
        self.assertIsNotNone(saved)
        assert saved is not None
        self.assertEqual(saved.cards_by_stage.get("stage_1_foundation", []), [])
        self.assertEqual(saved.stage_slots.get("stage_1_foundation", {}), {})
        self.assertEqual(saved.updated_at, "t1")

    def test_mark_terminal_status_preserves_existing_cards(self) -> None:
        repo = InMemoryRunRepository(
            [
                Run(
                    run_id="run_1",
                    status="streaming",
                    current_stage="stage_1_foundation",
                    learner_profile={},
                    learning_path={},
                    cards_by_stage={
                        "stage_1_foundation": [
                            ResourceCard(
                                card_id="card-1",
                                run_id="run_1",
                                stage_id="stage_1_foundation",
                                card_type="concept_explainer",
                                title="Concept shell",
                                status="failed",
                                retryable=True,
                                slot_key="stage_1_foundation:concept_explainer",
                            )
                        ]
                    },
                    sidebar_summary={},
                    timeouts={},
                    generation_revision=2,
                    created_at="t1",
                    updated_at="t1",
                )
            ]
        )

        updated = repo.mark_terminal_status(
            run_id="run_1",
            status="partial_completed",
            updated_at="t2",
        )

        self.assertIsNotNone(updated)
        assert updated is not None
        self.assertEqual(updated["status"], "partial_completed")
        self.assertEqual(len(updated["cards_by_stage"]["stage_1_foundation"]), 1)
        self.assertEqual(
            updated["cards_by_stage"]["stage_1_foundation"][0]["card_type"],
            "concept_explainer",
        )


if __name__ == "__main__":
    unittest.main()
