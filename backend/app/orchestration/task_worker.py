from __future__ import annotations

from copy import deepcopy
from typing import Any

from app.domain.models import ResourceCard, RetrievalSnapshot
from app.domain.models.task import QueueTask
from app.integrations.generation_agent_client import GenerationAgentClient
from app.integrations.planning_agent_client import PlanningAgentClient
from app.integrations.quality_check_client import QualityCheckClient


class TaskWorker:
    def __init__(
        self,
        *,
        run_repository,
        retrieval_snapshot_repository,
        llm_generation_client=None,
        quality_check_client: QualityCheckClient | None = None,
    ) -> None:
        self._run_repository = run_repository
        self._retrieval_snapshot_repository = retrieval_snapshot_repository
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
            card = await self._generate_single_card(
                task=task,
                snapshot=snapshot,
                learning_path=deepcopy(run.learning_path),
                extended=False,
            )
            return {"card": card.to_dict()}

        if task.task_type == "followup_replan_task":
            learning_path = await self._planning_agent_client.build_learning_path(
                learner_profile=self._learner_profile_with_followup(run, task),
                snapshot=snapshot,
                current_stage=task.stage_id,
            )
            return {"learning_path": learning_path}

        raise ValueError(f"Unsupported task type: {task.task_type}")

    async def apply_result(self, task: QueueTask, result: dict[str, Any]) -> bool:
        if "snapshot" in result:
            snapshot = RetrievalSnapshot.from_mapping(dict(result["snapshot"]))
            self._retrieval_snapshot_repository.save(snapshot)
            return True

        if "learning_path" in result:
            run = self._run_repository.get_model_by_run_id(task.run_id)
            if run is None or not run.revision_matches(task.generation_revision):
                return False
            run.learning_path = deepcopy(dict(result["learning_path"]))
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
        if not isinstance(snapshot_payload, dict):
            raise ValueError("freeze_snapshot_task requires payload.snapshot")
        return RetrievalSnapshot.from_mapping(snapshot_payload)

    def _get_snapshot(self, task: QueueTask) -> RetrievalSnapshot:
        snapshot_id = task.snapshot_id or str(task.payload.get("snapshot_id") or "")
        if not snapshot_id:
            raise ValueError(f"Task '{task.task_id}' is missing a snapshot id.")
        snapshot = self._retrieval_snapshot_repository.get(snapshot_id)
        if snapshot is None:
            raise ValueError(f"Snapshot '{snapshot_id}' not found for task '{task.task_id}'.")
        return snapshot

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
