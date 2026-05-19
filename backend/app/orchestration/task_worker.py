from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any

from app.domain.models import ResourceCard, RetrievalSnapshot
from app.domain.models.task import QueueTask
from app.integrations.generation_agent_client import GenerationAgentClient
from app.integrations.planning_agent_client import PlanningAgentClient
from app.integrations.quality_check_client import QualityCheckClient


UTC = timezone.utc


class TaskWorker:
    def __init__(
        self,
        *,
        run_repository,
        retrieval_snapshot_repository,
        retrieval_client=None,
        llm_generation_client=None,
        quality_check_client: QualityCheckClient | None = None,
    ) -> None:
        self._run_repository = run_repository
        self._retrieval_snapshot_repository = retrieval_snapshot_repository
        self._retrieval_client = retrieval_client
        self._llm_generation_client = llm_generation_client
        self._planning_agent_client = PlanningAgentClient(llm_client=llm_generation_client)
        self._generation_agent_client = GenerationAgentClient(llm_client=llm_generation_client)
        self._quality_check_client = quality_check_client or QualityCheckClient()

    async def execute(self, task: QueueTask) -> dict[str, Any]:
        run = self._run_repository.get_model_by_run_id(task.run_id)
        if run is None:
            raise ValueError(f"Run '{task.run_id}' not found for task '{task.task_id}'.")

        if task.task_type == "freeze_snapshot_task":
            snapshot = self._freeze_snapshot(task)
            return {"snapshot": snapshot.to_dict()}

        snapshot = self._get_snapshot(task)

        if task.task_type == "planning_task":
            learning_path = await self._planning_agent_client.build_learning_path(
                learner_profile=deepcopy(run.learner_profile),
                snapshot=snapshot,
                current_stage=task.stage_id,
            )
            return {"learning_path": learning_path}

        if task.task_type == "generate_core_card_task":
            card = await self._generate_single_card(
                task=task,
                snapshot=snapshot,
                learning_path=deepcopy(run.learning_path),
                extended=False,
            )
            return {"card": card.to_dict()}

        if task.task_type == "generate_extended_card_task":
            card = await self._generate_single_card(
                task=task,
                snapshot=snapshot,
                learning_path=deepcopy(run.learning_path),
                extended=True,
            )
            return {"card": card.to_dict()}

        if task.task_type == "quality_check_task":
            self._quality_check_client.validate_run_completion(run)
            return {"quality_check": "passed"}

        if task.task_type == "regenerate_card_task":
            card = self._build_regenerated_card(
                run_id=task.run_id,
                task=task,
                run=run,
            )
            return {"card": card.to_dict()}

        if task.task_type == "followup_replan_task":
            learning_path = await self._planning_agent_client.build_learning_path(
                learner_profile=self._learner_profile_with_followup(run, task),
                snapshot=snapshot,
                current_stage=task.stage_id,
            )
            refreshed_cards = self._build_followup_cards(
                run_id=task.run_id,
                stage_id=task.stage_id,
                run=run,
                followup_message=str(task.payload.get("followup_message") or ""),
            )
            return {
                "learning_path": learning_path,
                "cards": [card.to_dict() for card in refreshed_cards],
            }

        raise ValueError(f"Unsupported task type: {task.task_type}")

    async def apply_result(self, task: QueueTask, result: dict[str, Any]) -> bool:
        if "snapshot" in result:
            snapshot = RetrievalSnapshot.from_mapping(dict(result["snapshot"]))
            self._retrieval_snapshot_repository.save(snapshot)
            run = self._run_repository.get_model_by_run_id(task.run_id)
            if run is None or not run.revision_matches(task.generation_revision):
                return False
            run.retrieval_snapshot_summary = snapshot
            self._run_repository.save(run)
            return True

        if "learning_path" in result:
            run = self._run_repository.get_model_by_run_id(task.run_id)
            if run is None or not run.revision_matches(task.generation_revision):
                return False
            run.learning_path = deepcopy(dict(result["learning_path"]))
            if "cards" in result:
                cards = [ResourceCard.from_mapping(dict(card)) for card in result["cards"]]
                run.set_cards_for_stage(task.stage_id, cards)
            self._run_repository.save(run)
            return True

        if "card" in result:
            card = ResourceCard.from_mapping(dict(result["card"]))
            return self._run_repository.upsert_card_for_slot(
                run_id=task.run_id,
                stage_id=task.stage_id,
                card_type=str(card.card_type),
                generation_revision=task.generation_revision,
                card=card,
            )

        return True

    def _freeze_snapshot(self, task: QueueTask) -> RetrievalSnapshot:
        snapshot_payload = task.payload.get("snapshot")
        if isinstance(snapshot_payload, dict):
            return RetrievalSnapshot.from_mapping(snapshot_payload)

        run = self._run_repository.get_model_by_run_id(task.run_id)
        if run is None:
            raise ValueError(f"Run '{task.run_id}' not found for task '{task.task_id}'.")
        if run.retrieval_snapshot_summary is not None:
            if isinstance(run.retrieval_snapshot_summary, RetrievalSnapshot):
                return RetrievalSnapshot.from_mapping(run.retrieval_snapshot_summary.to_dict())
            return RetrievalSnapshot.from_mapping(dict(run.retrieval_snapshot_summary))
        if self._retrieval_client is None:
            raise ValueError("freeze_snapshot_task requires a retrieval client or payload.snapshot")
        return self._retrieval_client.freeze_snapshot(
            weak_topics=list(run.learner_profile.get("weak_topics", [])),
            preferred_resource_style=list(run.learner_profile.get("preferred_resource_style", [])),
        )

    def _get_snapshot(self, task: QueueTask) -> RetrievalSnapshot:
        snapshot_id = task.snapshot_id or str(task.payload.get("snapshot_id") or "")
        run = self._run_repository.get_model_by_run_id(task.run_id)
        if not snapshot_id:
            if run is None or run.retrieval_snapshot_summary is None:
                raise ValueError(f"Task '{task.task_id}' is missing a snapshot id.")
            snapshot_source = run.retrieval_snapshot_summary
            if isinstance(snapshot_source, RetrievalSnapshot):
                return RetrievalSnapshot.from_mapping(snapshot_source.to_dict())
            return RetrievalSnapshot.from_mapping(dict(snapshot_source))

        snapshot = self._retrieval_snapshot_repository.get(snapshot_id)
        if snapshot is not None:
            return snapshot

        if run is not None and run.revision_matches(task.generation_revision):
            snapshot_source = run.retrieval_snapshot_summary
            if snapshot_source is not None:
                if isinstance(snapshot_source, RetrievalSnapshot):
                    return RetrievalSnapshot.from_mapping(snapshot_source.to_dict())
                return RetrievalSnapshot.from_mapping(dict(snapshot_source))

        raise ValueError(f"Snapshot '{snapshot_id}' not found for task '{task.task_id}'.")

    async def _generate_single_card(
        self,
        *,
        task: QueueTask,
        snapshot: RetrievalSnapshot,
        learning_path: dict[str, Any],
        extended: bool,
    ) -> ResourceCard:
        run = self._run_repository.get_model_by_run_id(task.run_id)
        if run is None:
            raise ValueError(f"Run '{task.run_id}' not found for task '{task.task_id}'.")

        target_card_type = task.target_card_type or str(task.payload.get("target_card_type") or "")
        if not target_card_type:
            raise ValueError(f"Task '{task.task_id}' is missing target_card_type.")

        if extended:
            cards = await self._generation_agent_client.generate_extended_cards(
                run_id=task.run_id,
                stage_id=task.stage_id,
                learner_profile=deepcopy(run.learner_profile),
                snapshot=snapshot,
                learning_path=learning_path,
            )
        else:
            cards = await self._generation_agent_client.generate_stage_cards(
                run_id=task.run_id,
                stage_id=task.stage_id,
                learner_profile=deepcopy(run.learner_profile),
                snapshot=snapshot,
                learning_path=learning_path,
            )

        for card in cards:
            if str(card.card_type) == target_card_type:
                return card
        raise ValueError(f"Card type '{target_card_type}' was not generated for task '{task.task_id}'.")

    @staticmethod
    def _learner_profile_with_followup(run, task: QueueTask) -> dict[str, Any]:
        learner_profile = deepcopy(run.learner_profile)
        followup_message = task.payload.get("followup_message")
        if isinstance(followup_message, str) and followup_message:
            learner_profile["followup_message"] = followup_message
        return learner_profile

    @staticmethod
    def _build_regenerated_card(*, run_id: str, task: QueueTask, run) -> ResourceCard:
        stage_id = task.stage_id
        target_card_type = task.target_card_type or str(task.payload.get("target_card_type") or "")
        stage_cards = list(run.cards_by_stage.get(stage_id, []))
        for card in stage_cards:
            if str(card.card_type) != target_card_type:
                continue
            body = dict(card.body)
            refresh_count = int(body.get("refresh_count", 0)) + 1
            body["refresh_count"] = refresh_count
            body["refreshed_at"] = datetime.now(UTC).isoformat()
            if str(card.card_type) == "concept_explainer":
                key_points = list(body.get("key_points", []))
                key_points.append(
                    f"Refresh {refresh_count}: verify visit order first, then map it to a queue or stack."
                )
                body["key_points"] = key_points[-4:]
                body["next_bridge"] = (
                    "After the refresh, restate the distinction out loud and then retry one question."
                )
            elif str(card.card_type) == "practice_set":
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
                body["next_bridge"] = (
                    "Use the refreshed question set, then compare your answer with the explanation card."
                )
            else:
                body["refresh_note"] = f"Refresh {refresh_count} complete."

            return ResourceCard(
                card_id=card.card_id,
                run_id=run_id,
                stage_id=card.stage_id,
                card_type=card.card_type,
                title=f"{card.title} 路 refresh {refresh_count}",
                subtitle=card.subtitle,
                slot_key=card.slot_key,
                status="ready",
                priority=card.priority,
                default_expanded=card.default_expanded,
                retryable=card.retryable,
                error=None,
                summary_tags=list(dict.fromkeys([*card.summary_tags, f"refresh-{refresh_count}"])),
                citations=card.citations,
                source_snapshot_ids=card.source_snapshot_ids,
                actions=card.actions,
                body=body,
            )
        raise ValueError(f"Card type '{target_card_type}' was not found for task '{task.task_id}'.")

    @staticmethod
    def _build_followup_cards(
        *,
        run_id: str,
        stage_id: str,
        run,
        followup_message: str,
    ) -> list[ResourceCard]:
        refreshed_cards: list[ResourceCard] = []
        stage_cards = list(run.cards_by_stage.get(stage_id, []))
        for index, card in enumerate(stage_cards, start=1):
            body = dict(card.body)
            body["followup_message"] = followup_message
            body["followup_updated_at"] = datetime.now(UTC).isoformat()
            if str(card.card_type) == "concept_explainer":
                body["next_bridge"] = f"Followup focus applied: {followup_message}"
            elif str(card.card_type) == "practice_set":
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

            refreshed_cards.append(
                ResourceCard(
                    card_id=card.card_id,
                    run_id=run_id,
                    stage_id=card.stage_id,
                    card_type=card.card_type,
                    title=f"{card.title} 路 followup update",
                    subtitle=card.subtitle,
                    slot_key=card.slot_key,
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
            )
        return refreshed_cards
