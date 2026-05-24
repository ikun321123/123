from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from uuid import uuid4

from app.domain import learner_profile_value
from app.domain.models import QueueTask, ResourceCard, RetrievalSnapshot
from app.integrations.llm_generation_client import LlmGenerationClient
from app.integrations.quality_check_client import QualityCheckClient
from app.integrations.retrieval_client import RetrievalInsufficientGroundingError
from app.persistence.protocols import (
    RetrievalSnapshotRepositoryProtocol,
    RunEventRepositoryProtocol,
    RunRepositoryProtocol,
    TaskRepositoryProtocol,
)


UTC = timezone.utc


class DemoRunOrchestrator:
    def __init__(
        self,
        run_repository: RunRepositoryProtocol,
        event_repository: RunEventRepositoryProtocol,
        *,
        retrieval_client=None,
        generation_agent_client=None,
        planning_agent_client=None,
        quality_check_client: QualityCheckClient | None = None,
        task_queue=None,
        task_repository: TaskRepositoryProtocol | None = None,
        retrieval_snapshot_repository: RetrievalSnapshotRepositoryProtocol | None = None,
        student_profile_repository=None,
        learner_profile_update_service=None,
    ) -> None:
        self._run_repository = run_repository
        self._event_repository = event_repository
        self._retrieval_client = retrieval_client
        self._generation_agent_client = generation_agent_client
        self._planning_agent_client = planning_agent_client
        self._quality_check_client = quality_check_client
        self._task_queue = task_queue
        self._task_repository = task_repository
        self._retrieval_snapshot_repository = retrieval_snapshot_repository
        self._student_profile_repository = student_profile_repository
        self._learner_profile_update_service = learner_profile_update_service

    async def resume_run(self, run_id: str) -> None:
        run = self._run_repository.get_model_by_run_id(run_id)
        if run is None:
            return
        if self._task_queue is None or self._task_repository is None:
            return
        if self._task_repository.list_by_run(run_id):
            await self._task_queue.run_until_idle()
            return
        await self._advance_run_via_queue(run_id)

    async def advance_run(self, run_id: str) -> None:
        if self._task_queue is not None and self._task_repository is not None:
            self._validate_llm_configuration_if_enabled()
            await self._advance_run_via_queue(run_id)
            return

        run = self._get_active_run(run_id)
        if run is None:
            return

        stage_id = run.current_stage

        now = datetime.now(UTC).isoformat()
        run.status = "streaming"
        run.updated_at = now
        run.append_sidebar_event("Profile analysis started")
        self._run_repository.save(run)
        self._append_event(
          run_id,
          "run_status",
          "system",
          {"status": "streaming", "current_stage": stage_id, "message": "Preparing your learning package."},
          now,
        )
        await asyncio.sleep(0.35)

        run = self._get_active_run(run_id)
        if run is None:
            return
        now = datetime.now(UTC).isoformat()
        run.updated_at = now
        run.append_sidebar_event("Learner profile ready")
        self._run_repository.save(run)
        self._append_event(
            run_id,
            "profile_ready",
            "profile_stage",
            {
                "message": "Learner profile prepared.",
                "learner_profile": run.learner_profile,
            },
            now,
        )
        await asyncio.sleep(0.35)

        run = self._get_active_run(run_id)
        if run is None:
            return
        now = datetime.now(UTC).isoformat()
        if run.retrieval_snapshot_summary is not None:
            snapshot_summary = self._snapshot_summary_to_mapping(run.retrieval_snapshot_summary)
        elif self._retrieval_client is not None:
            run.retrieval_snapshot_summary = self._retrieval_client.freeze_snapshot(
                weak_topics=list(
                    learner_profile_value(run.learner_profile, "weak_topics", [])
                ),
                preferred_resource_style=list(
                    learner_profile_value(
                        run.learner_profile,
                        "resource_preference",
                        [],
                    )
                ),
            )
            snapshot_summary = self._snapshot_summary_to_mapping(run.retrieval_snapshot_summary)
        else:
            run.retrieval_snapshot_summary = {
                "snapshot_id": f"snapshot_{uuid4().hex[:10]}",
                "knowledge_version": "2026-05-09.1",
                "unit_count": 12,
                "unit_ids": [],
            }
            snapshot_summary = self._snapshot_summary_to_mapping(run.retrieval_snapshot_summary)
        run.updated_at = now
        run.append_sidebar_event("Knowledge snapshot frozen")
        self._run_repository.save(run)
        self._append_event(
            run_id,
            "snapshot_frozen",
            "retrieval_stage",
            {
                "message": "Snapshot locked for this learning run.",
                "snapshot_id": snapshot_summary["snapshot_id"],
                "knowledge_version": snapshot_summary["knowledge_version"],
                "unit_count": snapshot_summary["unit_count"],
            },
            now,
        )
        await asyncio.sleep(0.35)

        run = self._get_active_run(run_id)
        if run is None:
            return
        now = datetime.now(UTC).isoformat()
        snapshot_model = self._snapshot_summary_to_model(run.retrieval_snapshot_summary)
        if self._planning_agent_client is not None and snapshot_model is not None:
            try:
                run.learning_path = await self._planning_agent_client.build_learning_path(
                    learner_profile=run.learner_profile,
                    snapshot=snapshot_model,
                    current_stage=stage_id,
                )
            except RetrievalInsufficientGroundingError:
                run.learning_path = None
                run.status = "failed"
                run.updated_at = now
                run.append_sidebar_event("Planning failed: insufficient grounded retrieval")
                self._run_repository.save(run)
                self._append_event(
                    run_id,
                    "run_failed",
                    "planning_stage",
                    {
                        "message": "Planning failed because the frozen snapshot did not contain enough grounded units.",
                        "status": "failed",
                        "current_stage": stage_id,
                    },
                    now,
                )
                raise
        else:
            run.learning_path = {
                "path_title": "Clarify traversal vs search, then reinforce with practice and code",
                "estimated_total_time": "18 minutes",
                "current_stage_index": 1,
                "stages": [
                    {
                        "stage_id": stage_id,
                        "label": "Clarify core distinctions",
                        "status": "current",
                        "goal": "Separate traversal mechanics from search strategy.",
                    },
                    {
                        "stage_id": "stage_2_practice",
                        "label": "Practice and validate",
                        "status": "upcoming",
                        "goal": "Use short exercises to confirm the concepts are stable.",
                    },
                ],
            }
        run.updated_at = now
        run.append_sidebar_event("Stage plan generated")
        self._run_repository.save(run)
        self._append_event(
            run_id,
            "path_ready",
            "planning_stage",
            {
                "message": "Learning path generated.",
                "learning_path": run.learning_path,
            },
            now,
        )
        await asyncio.sleep(0.35)

        run = self._get_active_run(run_id)
        if run is None:
            return

        snapshot_model = self._snapshot_summary_to_model(run.retrieval_snapshot_summary)
        if self._generation_agent_client is not None and snapshot_model is not None:
            core_cards = await self._generation_agent_client.generate_stage_cards(
                run_id=run_id,
                stage_id=stage_id,
                learner_profile=run.learner_profile,
                snapshot=snapshot_model,
                learning_path=run.learning_path,
            )
            extended_cards = await self._generation_agent_client.generate_extended_cards(
                run_id=run_id,
                stage_id=stage_id,
                learner_profile=run.learner_profile,
                snapshot=snapshot_model,
                learning_path=run.learning_path,
            )
            cards = [*core_cards, *extended_cards]
        else:
            cards = self._build_initial_cards(
                run_id,
                stage_id,
                self._snapshot_summary_to_mapping(run.retrieval_snapshot_summary),
            )
        run.set_cards_for_stage(stage_id, cards)
        run.updated_at = now
        self._run_repository.save(run)
        for card in cards:
            self._append_event(
                run_id,
                "card_ready",
                "card_generation_stage",
                {
                    "stage_id": stage_id,
                    "card": card.to_dict(),
                },
                now,
            )
        await asyncio.sleep(0.2)

        run = self._get_active_run(run_id)
        if run is None:
            return
        if not self._complete_run_if_quality_checks_pass(
            run,
            completed_message="Learning package complete.",
            completed_sidebar_event="Learning package ready",
        ):
            return

    async def regenerate_card(self, run_id: str, card_id: str, *, stage_id: str | None = None) -> dict[str, str] | None:
        if self._task_queue is not None and self._task_repository is not None:
            return await self._regenerate_card_via_queue(run_id, card_id, stage_id=stage_id)

        run = self._get_active_run(run_id)
        if run is None:
            return None

        target_card, target_stage_id = self._find_card(run, card_id, stage_id=stage_id)
        if target_card is None or target_stage_id is None:
            return None

        now = datetime.now(UTC).isoformat()
        target_card.status = "streaming"
        target_card.error = None
        run.updated_at = now
        run.append_sidebar_event(f"Refreshing card: {target_card.title}")
        self._run_repository.save(run)
        self._append_event(
            run_id,
            "card_regeneration_started",
            "card_generation_stage",
            {
                "stage_id": target_stage_id,
                "card_id": target_card.card_id,
                "message": "Refreshing this card.",
            },
            now,
        )
        await asyncio.sleep(0.3)

        run = self._get_active_run(run_id)
        if run is None:
            return None
        target_card, target_stage_id = self._find_card(run, card_id, stage_id=stage_id)
        if target_card is None or target_stage_id is None:
            return None

        refreshed_card = self._build_regenerated_card(run_id, target_card, run.retrieval_snapshot_summary or {})
        stage_cards = list(run.cards_by_stage.get(target_stage_id, []))
        run.set_cards_for_stage(
            target_stage_id,
            [refreshed_card if card.card_id == card_id else card for card in stage_cards],
        )
        run.updated_at = datetime.now(UTC).isoformat()
        run.append_sidebar_event(f"Card refreshed: {refreshed_card.title}")
        self._run_repository.save(run)
        self._append_event(
            run_id,
            "card_ready",
            "card_generation_stage",
            {
                "stage_id": target_stage_id,
                "card": refreshed_card.to_dict(),
                "message": "Card refreshed.",
            },
            run.updated_at,
        )
        return {
            "run_id": run_id,
            "card_id": refreshed_card.card_id,
            "stage_id": target_stage_id,
            "status": "accepted",
            "message": "card regeneration started",
            "updated_at": run.updated_at,
        }

    async def regenerate_stage_from_followup(self, run_id: str, *, message: str) -> None:
        if self._task_queue is not None and self._task_repository is not None:
            await self._regenerate_stage_from_followup_via_queue(run_id, message=message)
            return

        run = self._run_repository.get_model_by_run_id(run_id)
        if run is None:
            return
        if not self._validate_existing_run_before_followup(run):
            return

        stage_id = run.current_stage
        now = datetime.now(UTC).isoformat()
        if self._learner_profile_update_service is not None:
            run.learner_profile = self._learner_profile_update_service.apply_followup(
                run.learner_profile,
                message,
            )
        run.updated_at = now
        run.append_sidebar_event("Applying followup to current stage")

        stage_cards = list(run.cards_by_stage.get(stage_id, []))
        refreshed_cards: list[ResourceCard] = []
        for index, card in enumerate(stage_cards, start=1):
            refreshed = self._build_followup_card(run_id, card, message, index=index)
            refreshed_cards.append(refreshed)

        run.set_cards_for_stage(stage_id, refreshed_cards)
        run.status = "streaming"
        run.updated_at = datetime.now(UTC).isoformat()
        self._run_repository.save(run)
        self._sync_student_profile(run, source="followup")
        self._append_event(
            run_id,
            "profile_updated",
            "profile_stage",
            {
                "message": "Learner profile updated from followup.",
                "student_id": run.student_id,
                "changes": self._latest_profile_changes(run),
            },
            run.updated_at,
        )

        for card in refreshed_cards:
            self._append_event(
                run_id,
                "card_ready",
                "card_generation_stage",
                {
                    "stage_id": stage_id,
                    "card": card.to_dict(),
                    "message": "Followup refreshed card.",
                },
                run.updated_at,
            )

        self._complete_run_if_quality_checks_pass(
            run,
            completed_message="Followup update complete.",
            completed_sidebar_event="Followup applied",
        )

    async def answer_tutor_question(self, run_id: str, *, message: str) -> None:
        run = self._get_active_run(run_id)
        if run is None:
            return
        tutor_state = dict(run.tutor_state)
        if not tutor_state.get("in_flight"):
            return

        now = datetime.now(UTC).isoformat()
        tutor_state.update(
            {
                "mode": "tutor_question",
                "last_answer_started_at": now,
            }
        )
        run.tutor_state = tutor_state
        run.updated_at = now
        stage_id = run.current_stage
        triggered_cards = await self._generate_tutor_cards_for_message(run, message=message)
        tutor_message = f"Tutor answer placeholder: {message}"
        run.append_sidebar_event("Tutor question answered")
        self._run_repository.save(run)
        self._append_event(
            run_id,
            "tutor_answer_ready",
            "tutor_stage",
            {
                "message": tutor_message,
                "question": message,
                "current_stage": stage_id,
                "triggered_cards": triggered_cards,
            },
            now,
        )
        self._append_event(
            run_id,
            "run_completed",
            "tutor_stage",
            {
                "message": "Tutor answer complete.",
                "status": "completed",
                "mode": "tutor_question",
                "current_stage": stage_id,
            },
            now,
        )

    async def _generate_tutor_cards_for_message(self, run, *, message: str) -> list[str]:
        stage_id = run.current_stage
        target_card_type = self._pick_tutor_card_type(message)
        if target_card_type is None:
            return []

        snapshot = self._snapshot_summary_to_model(run.retrieval_snapshot_summary)
        if snapshot is None:
            return []

        if self._generation_agent_client is not None:
            card = await self._generation_agent_client.generate_tutor_card(
                run_id=run.run_id,
                stage_id=stage_id,
                learner_profile=run.learner_profile,
                snapshot=snapshot,
                learning_path=run.learning_path,
                card_type=target_card_type,
            )
        else:
            cards = self._build_initial_cards(
                run.run_id,
                stage_id,
                self._snapshot_summary_to_mapping(run.retrieval_snapshot_summary),
            )
            card = next(
                candidate for candidate in cards if candidate.card_type == target_card_type
            )

        run.upsert_card_for_stage_slot(stage_id, target_card_type, card)
        run.updated_at = datetime.now(UTC).isoformat()
        self._run_repository.save(run)
        self._append_event(
            run.run_id,
            "card_ready",
            "tutor_stage",
            {
                "stage_id": stage_id,
                "card": card.to_dict(),
                "message": "Tutor requested card ready.",
            },
            run.updated_at,
        )
        return [target_card_type]

    @staticmethod
    def _pick_tutor_card_type(message: str) -> str | None:
        normalized = message.lower()
        practice_markers = (
            "practice set",
            "practice quiz",
            "practice questions",
            "practice problems",
            "short practice",
            "short exercises",
            "give me exercises",
            "quiz me",
        )
        knowledge_map_markers = (
            "concept map",
            "knowledge map",
            "relationship map",
        )
        if any(marker in normalized for marker in practice_markers):
            return "practice_set"
        if any(marker in normalized for marker in knowledge_map_markers):
            return "knowledge_map"
        return None

    async def _advance_run_via_queue(self, run_id: str) -> None:
        run = self._get_active_run(run_id)
        if run is None:
            return

        run = self._prepare_revision(run, bump_revision=False)
        stage_id = run.current_stage
        self._run_repository.save(run)

        now = datetime.now(UTC).isoformat()
        run.status = "streaming"
        run.updated_at = now
        run.append_sidebar_event("Profile analysis started")
        self._run_repository.save(run)
        self._append_event(
            run_id,
            "run_status",
            "system",
            {"status": "streaming", "current_stage": stage_id, "message": "Preparing your learning package."},
            now,
        )
        await asyncio.sleep(0.35)

        run = self._get_active_run(run_id)
        if run is None:
            return
        now = datetime.now(UTC).isoformat()
        run.updated_at = now
        run.append_sidebar_event("Learner profile ready")
        self._run_repository.save(run)
        self._append_event(
            run_id,
            "profile_ready",
            "profile_stage",
            {
                "message": "Learner profile prepared.",
                "learner_profile": run.learner_profile,
            },
            now,
        )
        await asyncio.sleep(0.35)

        graph = self._enqueue_stage_generation_graph(
            run,
            stage_id=stage_id,
            created_at=now,
            clear_snapshot=False,
        )
        await self._task_queue.run_until_idle()

        run = self._get_active_run(run_id)
        if run is None or run.retrieval_snapshot_summary is None:
            return
        snapshot_summary = self._snapshot_summary_to_mapping(run.retrieval_snapshot_summary)
        now = datetime.now(UTC).isoformat()
        run.updated_at = now
        run.append_sidebar_event("Knowledge snapshot frozen")
        self._run_repository.save(run)
        self._append_event(
            run_id,
            "snapshot_frozen",
            "retrieval_stage",
            {
                "message": "Snapshot locked for this learning run.",
                "snapshot_id": snapshot_summary["snapshot_id"],
                "knowledge_version": snapshot_summary["knowledge_version"],
                "unit_count": snapshot_summary["unit_count"],
            },
            now,
        )
        await asyncio.sleep(0.35)
        await self._emit_path_and_card_events(
            run_id,
            stage_id=stage_id,
            plan_task_id=graph["plan_task_id"],
        )
        await asyncio.sleep(0.2)

        await self._finalize_graph_run(
            run_id,
            stage_id=stage_id,
            quality_task_id=graph["quality_task_id"],
            plan_task_id=graph["plan_task_id"],
            completed_message="Learning package complete.",
            completed_sidebar_event="Learning package ready",
        )

    async def _regenerate_card_via_queue(
        self,
        run_id: str,
        card_id: str,
        *,
        stage_id: str | None = None,
    ) -> dict[str, str] | None:
        run = self._get_active_run(run_id)
        if run is None:
            return None

        target_card, target_stage_id = self._find_card(run, card_id, stage_id=stage_id)
        if target_card is None or target_stage_id is None:
            return None

        snapshot_summary = self._snapshot_summary_to_mapping(run.retrieval_snapshot_summary)
        run = self._prepare_revision(run, bump_revision=True)
        now = datetime.now(UTC).isoformat()
        target_card.status = "streaming"
        target_card.error = None
        run.status = "streaming"
        run.updated_at = now
        run.append_sidebar_event(f"Refreshing card: {target_card.title}")
        self._run_repository.save(run)
        self._append_event(
            run_id,
            "card_regeneration_started",
            "card_generation_stage",
            {
                "stage_id": target_stage_id,
                "card_id": target_card.card_id,
                "message": "Refreshing this card.",
            },
            now,
        )
        await asyncio.sleep(0.3)

        task_id = f"task_regenerate_{target_card.card_type}_{run.run_id}_{run.generation_revision}"
        self._save_task(
            QueueTask(
                task_id=task_id,
                run_id=run.run_id,
                task_type="regenerate_card_task",
                stage_id=target_stage_id,
                target_card_type=str(target_card.card_type),
                generation_revision=run.generation_revision,
                snapshot_id=snapshot_summary.get("snapshot_id"),
                max_attempts=1,
                payload={"target_card_type": str(target_card.card_type)},
                created_at=now,
                updated_at=now,
            )
        )
        await self._task_queue.run_until_idle()

        run = self._get_active_run(run_id)
        if run is None:
            return None
        task = self._task_repository.get(task_id)
        if task is not None and task.status != "succeeded":
            await self._finalize_graph_run(
                run_id,
                stage_id=target_stage_id,
                quality_task_id=None,
                plan_task_id=None,
                completed_message="Card refresh complete.",
                completed_sidebar_event="Card refresh complete",
            )
            return None
        refreshed_card, target_stage_id = self._find_card(run, card_id, stage_id=stage_id)
        if refreshed_card is None or target_stage_id is None:
            return None

        run.updated_at = datetime.now(UTC).isoformat()
        run.append_sidebar_event(f"Card refreshed: {refreshed_card.title}")
        self._run_repository.save(run)
        self._append_event(
            run_id,
            "card_ready",
            "card_generation_stage",
            {
                "stage_id": target_stage_id,
                "card": refreshed_card.to_dict(),
                "message": "Card refreshed.",
            },
            run.updated_at,
        )
        await self._finalize_graph_run(
            run_id,
            stage_id=target_stage_id,
            quality_task_id=None,
            plan_task_id=None,
            completed_message="Card refresh complete.",
            completed_sidebar_event="Card refresh complete",
        )
        return {
            "run_id": run_id,
            "card_id": refreshed_card.card_id,
            "stage_id": target_stage_id,
            "status": "accepted",
            "message": "card regeneration started",
            "updated_at": run.updated_at,
        }

    async def _regenerate_stage_from_followup_via_queue(self, run_id: str, *, message: str) -> None:
        run = self._run_repository.get_model_by_run_id(run_id)
        if run is None:
            return
        if not self._validate_existing_run_before_followup(run):
            return

        run = self._prepare_revision(run, bump_revision=True)
        stage_id = run.current_stage
        now = datetime.now(UTC).isoformat()
        run.status = "streaming"
        run.updated_at = now
        if self._learner_profile_update_service is not None:
            run.learner_profile = self._learner_profile_update_service.apply_followup(
                run.learner_profile,
                message,
            )
        run.learner_profile["followup_message"] = message
        run.retrieval_snapshot_summary = None
        run.append_sidebar_event("Applying followup to current stage")
        self._run_repository.save(run)
        self._sync_student_profile(run, source="followup")
        self._append_event(
            run_id,
            "profile_updated",
            "profile_stage",
            {
                "message": "Learner profile updated from followup.",
                "student_id": run.student_id,
                "changes": self._latest_profile_changes(run),
            },
            run.updated_at,
        )

        graph = self._enqueue_stage_generation_graph(
            run,
            stage_id=stage_id,
            created_at=now,
            clear_snapshot=True,
            task_payload={"followup_message": message},
        )
        await self._task_queue.run_until_idle()

        run = self._run_repository.get_model_by_run_id(run_id)
        if run is None or run.retrieval_snapshot_summary is None:
            return

        snapshot_summary = self._snapshot_summary_to_mapping(run.retrieval_snapshot_summary)
        snapshot_event_at = datetime.now(UTC).isoformat()
        run.updated_at = snapshot_event_at
        run.append_sidebar_event("Knowledge snapshot frozen")
        self._run_repository.save(run)
        self._append_event(
            run_id,
            "snapshot_frozen",
            "retrieval_stage",
            {
                "message": "Snapshot locked for this learning run.",
                "snapshot_id": snapshot_summary["snapshot_id"],
                "knowledge_version": snapshot_summary["knowledge_version"],
                "unit_count": snapshot_summary["unit_count"],
            },
            snapshot_event_at,
        )

        await self._emit_path_and_card_events(
            run_id,
            stage_id=stage_id,
            plan_task_id=graph["plan_task_id"],
            card_message="Followup refreshed card.",
        )
        await self._finalize_graph_run(
            run_id,
            stage_id=stage_id,
            quality_task_id=graph["quality_task_id"],
            plan_task_id=graph["plan_task_id"],
            completed_message="Followup update complete.",
            completed_sidebar_event="Followup applied",
        )

    def _save_task(self, task: QueueTask) -> QueueTask:
        assert self._task_repository is not None
        duplicate = self._task_repository.find_duplicate(
            run_id=task.run_id,
            generation_revision=task.generation_revision,
            stage_id=task.stage_id,
            task_type=task.task_type,
            target_card_type=task.target_card_type,
        )
        if duplicate is not None:
            return duplicate
        return self._task_repository.save(task)

    def _prepare_revision(self, run, *, bump_revision: bool):
        current_revision = max(0, int(run.generation_revision))
        run.generation_revision = current_revision + 1 if bump_revision else max(1, current_revision)
        run.sidebar_summary["generation_revision"] = run.generation_revision
        return run

    def _enqueue_stage_generation_graph(
        self,
        run,
        *,
        stage_id: str,
        created_at: str,
        clear_snapshot: bool,
        task_payload: dict | None = None,
    ) -> dict[str, str]:
        payload = dict(task_payload or {})
        if clear_snapshot:
            run.retrieval_snapshot_summary = None
            self._run_repository.save(run)

        snapshot_task_id = f"task_snapshot_{run.run_id}_{run.generation_revision}"
        self._save_task(
            QueueTask(
                task_id=snapshot_task_id,
                run_id=run.run_id,
                task_type="freeze_snapshot_task",
                stage_id=stage_id,
                target_card_type=None,
                generation_revision=run.generation_revision,
                snapshot_id=None,
                max_attempts=1,
                payload=payload,
                created_at=created_at,
                updated_at=created_at,
            )
        )

        plan_task_id = f"task_plan_{run.run_id}_{run.generation_revision}"
        self._save_task(
            QueueTask(
                task_id=plan_task_id,
                run_id=run.run_id,
                task_type="planning_task",
                stage_id=stage_id,
                target_card_type=None,
                generation_revision=run.generation_revision,
                snapshot_id=f"snapshot:{run.run_id}:{run.generation_revision}",
                max_attempts=1,
                depends_on=[snapshot_task_id],
                payload=payload,
                created_at=created_at,
                updated_at=created_at,
            )
        )

        for card_type in ("learning_path", "concept_explainer", "knowledge_map", "practice_set", "code_demo"):
            self._save_task(
                QueueTask(
                    task_id=f"task_core_{card_type}_{run.run_id}_{run.generation_revision}",
                    run_id=run.run_id,
                    task_type="generate_core_card_task",
                    stage_id=stage_id,
                    target_card_type=card_type,
                    generation_revision=run.generation_revision,
                    snapshot_id=f"snapshot:{run.run_id}:{run.generation_revision}",
                    max_attempts=1,
                    depends_on=[plan_task_id],
                    payload={"target_card_type": card_type, **payload},
                    created_at=created_at,
                    updated_at=created_at,
                )
            )
        for card_type in ("extension_reading", "project_brief", "media_asset"):
            self._save_task(
                QueueTask(
                    task_id=f"task_extended_{card_type}_{run.run_id}_{run.generation_revision}",
                    run_id=run.run_id,
                    task_type="generate_extended_card_task",
                    stage_id=stage_id,
                    target_card_type=card_type,
                    generation_revision=run.generation_revision,
                    snapshot_id=f"snapshot:{run.run_id}:{run.generation_revision}",
                    max_attempts=1,
                    depends_on=[plan_task_id],
                    payload={"target_card_type": card_type, **payload},
                    created_at=created_at,
                    updated_at=created_at,
                )
            )

        quality_task_id = f"task_quality_{run.run_id}_{run.generation_revision}"
        self._save_task(
            QueueTask(
                task_id=quality_task_id,
                run_id=run.run_id,
                task_type="quality_check_task",
                stage_id=stage_id,
                target_card_type=None,
                generation_revision=run.generation_revision,
                snapshot_id=f"snapshot:{run.run_id}:{run.generation_revision}",
                max_attempts=1,
                depends_on=[
                    f"task_core_{card_type}_{run.run_id}_{run.generation_revision}"
                    for card_type in ("learning_path", "concept_explainer", "knowledge_map", "practice_set", "code_demo")
                ],
                payload=payload,
                created_at=created_at,
                updated_at=created_at,
            )
        )
        return {
            "snapshot_task_id": snapshot_task_id,
            "plan_task_id": plan_task_id,
            "quality_task_id": quality_task_id,
        }

    def _sync_student_profile(self, run, *, source: str) -> None:
        if self._student_profile_repository is None or not getattr(run, "student_id", None):
            return
        self._student_profile_repository.upsert(
            student_id=run.student_id,
            learner_profile=run.learner_profile,
            source=source,
        )

    def _latest_profile_changes(self, run) -> list[dict]:
        if self._student_profile_repository is None or not getattr(run, "student_id", None):
            return []
        stored = self._student_profile_repository.get(run.student_id)
        if stored is None:
            return []
        history = stored.get("profile_history", [])
        if not history:
            return []
        latest_entry = history[-1]
        return list(latest_entry.get("changes", []))

    async def _emit_path_and_card_events(
        self,
        run_id: str,
        *,
        stage_id: str,
        plan_task_id: str | None,
        card_message: str | None = None,
    ) -> None:
        run = self._get_active_run(run_id)
        if run is None:
            return

        if plan_task_id is not None:
            plan_task = self._task_repository.get(plan_task_id)
            if plan_task is not None and plan_task.status == "failed":
                return

            now = datetime.now(UTC).isoformat()
            run.updated_at = now
            run.append_sidebar_event("Stage plan generated")
            self._run_repository.save(run)
            self._append_event(
                run_id,
                "path_ready",
                "planning_stage",
                {
                    "message": "Learning path generated.",
                    "learning_path": run.learning_path,
                },
                now,
            )
            await asyncio.sleep(0.35)

        event_at = datetime.now(UTC).isoformat()
        for card in run.cards_by_stage.get(stage_id, []):
            payload = {
                "stage_id": stage_id,
                "card": card.to_dict(),
            }
            if card_message:
                payload["message"] = card_message
            self._append_event(
                run_id,
                "card_ready",
                "card_generation_stage",
                payload,
                event_at,
            )

    async def _finalize_graph_run(
        self,
        run_id: str,
        *,
        stage_id: str,
        quality_task_id: str | None,
        plan_task_id: str | None,
        completed_message: str,
        completed_sidebar_event: str,
    ) -> None:
        run = self._run_repository.get_model_by_run_id(run_id)
        if run is None:
            return

        if plan_task_id is not None:
            plan_task = self._task_repository.get(plan_task_id)
            if plan_task is not None and plan_task.status == "failed":
                message = self._task_error_message(plan_task.error, "Planning failed.")
                sidebar_event = (
                    "Planning failed: insufficient grounded retrieval"
                    if "grounded" in message.lower()
                    else f"Planning failed: {message}"
                )
                run.learning_path = None
                self._mark_run_terminal(
                    run,
                    status="failed",
                    event_type="run_failed",
                    stage="planning_stage",
                    message=message,
                    sidebar_event=sidebar_event,
                    failure={"source": "planning_task", "task_id": plan_task.task_id, "message": message},
                )
                if "grounded" in message.lower():
                    raise RetrievalInsufficientGroundingError(message)
                return

        if quality_task_id is not None:
            quality_task = self._task_repository.get(quality_task_id)
            if quality_task is not None and quality_task.status == "succeeded":
                self._mark_run_terminal(
                    run,
                    status="completed",
                    event_type="run_completed",
                    stage="system",
                    message=completed_message,
                    sidebar_event=completed_sidebar_event,
                )
                return

            generation_tasks = [
                task
                for task in self._task_repository.list_by_run(run_id)
                if task.generation_revision == run.generation_revision
                and task.stage_id == stage_id
                and task.task_type in {"generate_core_card_task", "generate_extended_card_task"}
            ]
            generation_failures = [
                task for task in generation_tasks if task.status in {"failed", "cancelled", "timed_out"}
            ]
            if generation_failures and run.cards_by_stage.get(stage_id):
                failure_task = generation_failures[0]
                self._mark_run_terminal(
                    run,
                    status="partial_completed",
                    event_type="run_completed",
                    stage="system",
                    message="Learning package partially completed.",
                    sidebar_event="Learning package partially ready",
                    failure={
                        "source": failure_task.task_type,
                        "task_id": failure_task.task_id,
                        "message": self._task_error_message(
                            failure_task.error,
                            "One or more card generations did not succeed.",
                        ),
                    },
                )
                return

            if quality_task is not None and quality_task.status in {"failed", "cancelled", "timed_out"}:
                message = self._task_error_message(
                    quality_task.error,
                    "Quality validation failed.",
                )
                self._mark_run_terminal(
                    run,
                    status="failed",
                    event_type="run_failed",
                    stage="quality_check_stage",
                    message=message,
                    sidebar_event="Quality validation failed",
                    failure={"source": "quality_check_task", "task_id": quality_task.task_id, "message": message},
                )
                return

        self._mark_run_terminal(
            run,
            status="completed",
            event_type="run_completed",
            stage="system",
            message=completed_message,
            sidebar_event=completed_sidebar_event,
        )

    def _mark_run_terminal(
        self,
        run,
        *,
        status: str,
        event_type: str,
        stage: str,
        message: str,
        sidebar_event: str,
        failure: dict | None = None,
    ) -> None:
        now = datetime.now(UTC).isoformat()
        run.status = status
        run.updated_at = now
        run.append_sidebar_event(sidebar_event)
        if failure is None:
            run.sidebar_summary.pop("failure", None)
        else:
            run.sidebar_summary["failure"] = dict(failure)
        self._run_repository.save(run)
        payload = {
            "message": message,
            "status": status,
        }
        if event_type == "run_failed":
            payload["current_stage"] = run.current_stage
        if failure is not None:
            payload["failure"] = dict(failure)
        self._append_event(run.run_id, event_type, stage, payload, now)

    @staticmethod
    def _task_error_message(error, default: str) -> str:
        if isinstance(error, dict):
            return str(error.get("message") or default)
        if error:
            return str(error)
        return default

    def _build_initial_cards(self, run_id: str, stage_id: str, retrieval_snapshot_summary: dict) -> list[ResourceCard]:
        snapshot_id = retrieval_snapshot_summary.get("snapshot_id", "")
        learning_path_card = ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type="learning_path",
            title="Your current study path",
            subtitle="This path explains what to learn first and why the order matters.",
            status="ready",
            priority="structural",
            default_expanded=False,
            retryable=False,
            summary_tags=["path", "sequence", "study-plan"],
            citations=[
                {
                    "unit_id": "graph-bfs-vs-dfs-concept-v1",
                    "version": "2026-05-09.1",
                    "label": "BFS vs DFS core differences",
                    "reason": "Used to justify the first-stage focus on concept separation.",
                }
            ],
            source_snapshot_ids=[snapshot_id],
            actions=[],
            body={
                "body_type": "learning_path_body",
                "path_title": "Clarify traversal vs search, then reinforce with practice and code",
                "estimated_total_time": "18 minutes",
                "current_stage_index": 1,
                "stages": [
                    {
                        "stage_id": stage_id,
                        "label": "Clarify core distinctions",
                        "status": "current",
                        "goal": "Separate traversal mechanics from search strategy.",
                    },
                    {
                        "stage_id": "stage_2_practice",
                        "label": "Practice and validate",
                        "status": "upcoming",
                        "goal": "Use short exercises to confirm the concepts are stable.",
                    },
                ],
                "first_action": "Read the explanation card, then inspect the concept map before attempting the exercises.",
                "why_this_order": "Your current gap is conceptual confusion first, not coding mechanics first.",
            },
        )

        explainer_card = ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type="concept_explainer",
            title="Why trees and graphs get mixed together",
            subtitle="This first stage builds a clean mental model for traversal vs search.",
            status="ready",
            priority="primary",
            default_expanded=True,
            retryable=True,
            summary_tags=["tree", "graph", "BFS", "DFS"],
            citations=[
                {
                    "unit_id": "graph-bfs-vs-dfs-concept-v1",
                    "version": "2026-05-09.1",
                    "label": "BFS vs DFS core differences",
                    "reason": "Used to explain why traversal and search patterns get confused.",
                }
            ],
            source_snapshot_ids=[snapshot_id],
            actions=[
                {
                    "action_id": "regenerate-card",
                    "label": "Refresh this explanation",
                    "kind": "regenerate_card",
                }
            ],
            body={
                "body_type": "concept_explainer_body",
                "diagnosis": {
                    "weak_point_summary": "You are currently mixing tree traversal order with graph search strategy.",
                    "why_this_happens": "You remember parts of the vocabulary, but the access order, data structure, and use case are not yet connected into one model.",
                },
                "core_explanation": {
                    "headline": "Separate level-by-level expansion from depth-first path exploration",
                    "paragraphs": [
                        "Level-order traversal and BFS both move outward in layers and usually rely on a queue.",
                        "Preorder traversal and DFS both feel like diving down a path first, but they are not identical because the structures and visitation moments differ.",
                    ],
                },
                "key_points": [
                    "BFS emphasizes level expansion",
                    "DFS emphasizes dive first, backtrack later",
                    "Tree traversal also depends on where you record visit order",
                ],
                "common_traps": [
                    "Treating left-right child order as if it were level order",
                    "Memorizing DFS and recursion templates as one identical behavior",
                ],
                "mini_example": {
                    "prompt": "Why does level-order traversal feel closer to BFS than preorder traversal?",
                    "answer": "Because it expands layer by layer and usually relies on a queue rather than committing to one deep path first.",
                },
                "next_bridge": "Next we connect the concepts to practice so the distinction sticks under pressure.",
            },
        )

        knowledge_map_card = ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type="knowledge_map",
            title="Map the relationship between traversal and search",
            subtitle="Use this concept graph to keep level expansion and deep exploration separate.",
            status="ready",
            priority="secondary",
            default_expanded=False,
            retryable=True,
            summary_tags=["map", "BFS", "DFS", "traversal"],
            citations=[
                {
                    "unit_id": "graph-bfs-vs-dfs-concept-v1",
                    "version": "2026-05-09.1",
                    "label": "BFS vs DFS core differences",
                    "reason": "Used to structure the graph relationships and focus nodes.",
                }
            ],
            source_snapshot_ids=[snapshot_id],
            actions=[
                {
                    "action_id": "regenerate-card",
                    "label": "Refresh this concept map",
                    "kind": "regenerate_card",
                }
            ],
            body={
                "body_type": "knowledge_map_body",
                "map_title": "Traversal and search relationship map",
                "map_mode": "concept_graph",
                "nodes": [
                    {"id": "bfs", "label": "BFS", "kind": "method"},
                    {"id": "dfs", "label": "DFS", "kind": "method"},
                    {"id": "level_order", "label": "Level-order traversal", "kind": "concept"},
                    {"id": "preorder", "label": "Preorder traversal", "kind": "concept"},
                    {"id": "queue", "label": "Queue", "kind": "structure"},
                    {"id": "stack", "label": "Stack / recursion", "kind": "structure"},
                ],
                "edges": [
                    {"from": "level_order", "to": "bfs", "label": "resembles"},
                    {"from": "preorder", "to": "dfs", "label": "resembles"},
                    {"from": "bfs", "to": "queue", "label": "uses"},
                    {"from": "dfs", "to": "stack", "label": "uses"},
                ],
                "focus_nodes": ["bfs", "dfs", "level_order", "preorder"],
                "reading_hint": "Focus on the difference between layer expansion and path-first exploration.",
            },
        )

        practice_card = ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type="practice_set",
            title="Try 2 short checks to separate BFS and DFS",
            subtitle="This stage turns the conceptual distinction into an action you can repeat.",
            status="ready",
            priority="action",
            default_expanded=True,
            retryable=True,
            summary_tags=["practice", "BFS", "DFS"],
            citations=[
                {
                    "unit_id": "graph-bfs-concept-v1",
                    "version": "2026-05-09.1",
                    "label": "Breadth-first search in graphs",
                    "reason": "Used to shape layer-by-layer exercises.",
                },
                {
                    "unit_id": "graph-dfs-concept-v1",
                    "version": "2026-05-09.1",
                    "label": "Depth-first search in graphs",
                    "reason": "Used to shape dive-then-backtrack exercises.",
                },
            ],
            source_snapshot_ids=[snapshot_id],
            actions=[
                {
                    "action_id": "regenerate-card",
                    "label": "Refresh this practice set",
                    "kind": "regenerate_card",
                }
            ],
            body={
                "body_type": "practice_set_body",
                "goal": "Use the smallest possible exercise set to verify whether you can separate layered expansion from deep path exploration.",
                "difficulty": "foundation",
                "questions": [
                    {
                        "question_id": "q_bfs_001",
                        "type": "single_answer",
                        "prompt": "In an unweighted graph, which search is usually preferred when the goal is the fewest number of steps?",
                        "options": ["BFS", "DFS"],
                        "answer": "BFS",
                        "hint": "Think about which method naturally expands one layer at a time.",
                    },
                    {
                        "question_id": "q_dfs_002",
                        "type": "short_answer",
                        "prompt": "Why is DFS a better fit when you want to go as far as possible down one route before backing up?",
                        "hint": "Explain it using recursion or an explicit stack.",
                    },
                ],
                "success_criteria": "You can explain both the data structure used and the difference in visit order.",
                "next_bridge": "After the practice check, revisit the key idea and see whether your explanation still matches it.",
            },
        )

        code_demo_card = ResourceCard(
            card_id=f"card_{uuid4().hex[:10]}",
            run_id=run_id,
            stage_id=stage_id,
            card_type="code_demo",
            title="Anchor the distinction in code",
            subtitle="A minimal code example shows why visit position and data structure both matter.",
            status="ready",
            priority="implementation",
            default_expanded=False,
            retryable=True,
            summary_tags=["code", "cpp", "preorder", "queue"],
            citations=[
                {
                    "unit_id": "tree-preorder-traversal-concept-v1",
                    "version": "2026-05-09.1",
                    "label": "Preorder traversal",
                    "reason": "Used to explain where the visit step belongs.",
                }
            ],
            source_snapshot_ids=[snapshot_id],
            actions=[
                {
                    "action_id": "regenerate-card",
                    "label": "Refresh this code demo",
                    "kind": "regenerate_card",
                }
            ],
            body={
                "body_type": "code_demo_body",
                "language": "cpp",
                "scenario": "Use the smallest recursive template to demonstrate preorder traversal.",
                "snippet": "void preorder(TreeNode* root) {\n  if (!root) return;\n  visit(root);\n  preorder(root->left);\n  preorder(root->right);\n}",
                "line_notes": [
                    {
                        "line_ref": "visit(root);",
                        "note": "This line makes the traversal preorder rather than inorder or postorder.",
                    }
                ],
                "implementation_focus": [
                    "base case first",
                    "visit before recursive descent",
                    "left and right subtree order",
                ],
                "common_bug": "Placing visit between the recursive calls turns the pattern into inorder traversal.",
                "next_bridge": "After reading this code, return to the practice card and explain the order in plain language.",
            },
        )

        return [
            learning_path_card,
            explainer_card,
            knowledge_map_card,
            practice_card,
            code_demo_card,
        ]

    def _build_regenerated_card(
        self,
        run_id: str,
        card: ResourceCard,
        retrieval_snapshot_summary: dict,
    ) -> ResourceCard:
        body = dict(card.body)
        refresh_count = int(body.get("refresh_count", 0)) + 1
        body["refresh_count"] = refresh_count
        body["refreshed_at"] = datetime.now(UTC).isoformat()

        if card.card_type == "concept_explainer":
            key_points = list(body.get("key_points", []))
            key_points.append(
                f"Refresh {refresh_count}: verify visit order first, then map it to a queue or stack.",
            )
            body["key_points"] = key_points[-4:]
            body["next_bridge"] = "After the refresh, restate the distinction out loud and then retry one question."
        elif card.card_type == "practice_set":
            questions = list(body.get("questions", []))
            questions.append(
                {
                    "question_id": f"q_refresh_{refresh_count:03d}",
                    "type": "short_answer",
                    "prompt": "Describe the core difference between BFS and DFS in one sentence.",
                    "hint": "Use layer-by-layer expansion versus deep-path exploration.",
                }
            )
            body["questions"] = questions[-3:]
            body["next_bridge"] = "Use the refreshed question set, then compare your answer with the explanation card."
        else:
            body["refresh_note"] = f"Refresh {refresh_count} complete."

        return ResourceCard(
            card_id=card.card_id,
            run_id=run_id,
            stage_id=card.stage_id,
            card_type=card.card_type,
            title=f"{card.title} · refresh {refresh_count}",
            subtitle=card.subtitle,
            status="ready",
            priority=card.priority,
            default_expanded=card.default_expanded,
            retryable=card.retryable,
            error=None,
            summary_tags=list(dict.fromkeys([*card.summary_tags, f"refresh-{refresh_count}"])),
            citations=card.citations,
            source_snapshot_ids=card.source_snapshot_ids or [retrieval_snapshot_summary.get("snapshot_id", "")],
            actions=card.actions,
            body=body,
        )

    def _build_followup_card(
        self,
        run_id: str,
        card: ResourceCard,
        followup_message: str,
        *,
        index: int,
    ) -> ResourceCard:
        body = dict(card.body)
        body["followup_message"] = followup_message
        body["followup_updated_at"] = datetime.now(UTC).isoformat()

        if card.card_type == "concept_explainer":
            body["next_bridge"] = f"Followup focus applied: {followup_message}"
        elif card.card_type == "practice_set":
            questions = list(body.get("questions", []))
            questions.append(
                {
                    "question_id": f"q_followup_{index:03d}",
                    "type": "short_answer",
                    "prompt": f"Use this followup to guide your answer: {followup_message}",
                    "hint": "Tie your response back to the new emphasis in the followup.",
                }
            )
            body["questions"] = questions[-3:]

        return ResourceCard(
            card_id=card.card_id,
            run_id=run_id,
            stage_id=card.stage_id,
            card_type=card.card_type,
            title=f"{card.title} · followup update",
            subtitle=card.subtitle,
            status="ready",
            priority=card.priority,
            default_expanded=card.default_expanded,
            retryable=card.retryable,
            error=None,
            summary_tags=list(dict.fromkeys([*card.summary_tags, "followup"])),
            citations=card.citations,
            source_snapshot_ids=card.source_snapshot_ids,
            actions=card.actions,
            body=body,
        )

    def _append_event(self, run_id: str, event_type: str, stage: str, payload: dict, created_at: str) -> None:
        self._event_repository.append(
            {
                "event_id": f"evt_{uuid4().hex[:12]}",
                "run_id": run_id,
                "event_type": event_type,
                "stage": stage,
                "payload": payload,
                "created_at": created_at,
            }
        )

    def _complete_run_if_quality_checks_pass(
        self,
        run,
        *,
        completed_message: str,
        completed_sidebar_event: str,
    ) -> bool:
        now = datetime.now(UTC).isoformat()
        try:
            if self._quality_check_client is not None:
                self._quality_check_client.validate_run_completion(run)
        except ValueError as exc:
            run.status = "failed"
            run.updated_at = now
            run.append_sidebar_event("Quality validation failed")
            self._run_repository.save(run)
            self._append_event(
                run.run_id,
                "run_failed",
                "quality_check_stage",
                {
                    "message": str(exc),
                    "status": "failed",
                    "current_stage": run.current_stage,
                },
                now,
            )
            return False

        run.status = "completed"
        run.updated_at = now
        run.append_sidebar_event(completed_sidebar_event)
        self._run_repository.save(run)
        self._append_event(
            run.run_id,
            "run_completed",
            "system",
            {
                "message": completed_message,
                "status": "completed",
            },
            now,
        )
        return True

    def _validate_existing_run_before_followup(self, run) -> bool:
        now = datetime.now(UTC).isoformat()
        try:
            if self._quality_check_client is not None:
                self._quality_check_client.validate_run_completion(run)
        except ValueError as exc:
            run.status = "failed"
            run.updated_at = now
            run.append_sidebar_event("Quality validation failed")
            self._run_repository.save(run)
            self._append_event(
                run.run_id,
                "run_failed",
                "quality_check_stage",
                {
                    "message": str(exc),
                    "status": "failed",
                    "current_stage": run.current_stage,
                },
                now,
            )
            return False
        return True

    def _find_card(self, run, card_id: str, *, stage_id: str | None = None):
        stage_ids = [stage_id] if stage_id else list(run.cards_by_stage.keys())
        for candidate_stage_id in stage_ids:
            for card in run.cards_by_stage.get(candidate_stage_id, []):
                if card.card_id == card_id:
                    return card, candidate_stage_id
        return None, None

    def _get_active_run(self, run_id: str):
        run = self._run_repository.get_model_by_run_id(run_id)
        if run is None:
            return None
        if run.status in {"cancelled", "cancelling"}:
            return None
        if run.cancel_state == "cancelled":
            return None
        return run

    @staticmethod
    def _validate_llm_configuration_if_enabled() -> None:
        if not LlmGenerationClient.is_enabled_from_env():
            return
        LlmGenerationClient.from_env()

    @staticmethod
    def _snapshot_summary_to_mapping(snapshot_summary):
        if snapshot_summary is None:
            return {}
        if hasattr(snapshot_summary, "to_dict"):
            return snapshot_summary.to_dict()
        return dict(snapshot_summary)

    @staticmethod
    def _snapshot_summary_to_model(snapshot_summary):
        if snapshot_summary is None:
            return None
        if isinstance(snapshot_summary, RetrievalSnapshot):
            return snapshot_summary
        return RetrievalSnapshot.from_mapping(dict(snapshot_summary))
