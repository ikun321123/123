from __future__ import annotations

import asyncio
import os
from collections.abc import AsyncIterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.application.create_run_service import CreateRunService
from app.application.record_practice_attempt_service import RecordPracticeAttemptService
from app.application.record_resource_feedback_service import RecordResourceFeedbackService
from app.application.recompute_assessment_service import RecomputeAssessmentService
from app.application.run_recovery_service import RunRecoveryService
from app.api.contracts import RunFollowupMode
from app.application.get_run_snapshot_service import GetRunSnapshotService
from app.application.update_learner_profile_service import UpdateLearnerProfileService
from app.integrations.assessment_diagnosis_client import AssessmentDiagnosisClient
from app.integrations.generation_agent_client import GenerationAgentClient
from app.integrations.llm_generation_client import LlmGenerationClient
from app.integrations.planning_agent_client import PlanningAgentClient
from app.integrations.quality_check_client import QualityCheckClient
from app.integrations.retrieval_client import RetrievalClient
from app.orchestration.demo_orchestrator import DemoRunOrchestrator
from app.orchestration.task_queue import TaskQueue
from app.orchestration.task_worker import TaskWorker
from app.persistence import InMemoryStudentProfileRepository, SqliteStudentProfileRepository
from app.persistence.learning_event_repository import InMemoryLearningEventRepository
from app.persistence.in_memory import InMemoryEventRepository, InMemoryRunRepository
from app.persistence.protocols import (
    LearningEventRepositoryProtocol,
    RetrievalSnapshotRepositoryProtocol,
    RunEventRepositoryProtocol,
    RunRepositoryProtocol,
    TaskRepositoryProtocol,
)
from app.persistence.retrieval_snapshot_repository import InMemoryRetrievalSnapshotRepository
from app.persistence.sqlite_event_repository import SqliteRunEventRepository
from app.persistence.sqlite_learning_event_repository import SqliteLearningEventRepository
from app.persistence.sqlite_retrieval_snapshot_repository import SqliteRetrievalSnapshotRepository
from app.persistence.sqlite_run_repository import SqliteRunRepository
from app.persistence.task_repository import InMemoryTaskRepository, SqliteTaskRepository
from app.streaming.sse_publisher import SsePublisher


UTC = timezone.utc
REPO_ROOT = Path(__file__).resolve().parents[2]


def _resolve_sqlite_path(path_value: str | Path | None) -> Path:
    raw = Path(path_value or os.getenv("APP_SQLITE_PATH", "backend/data/app.db"))
    if raw.is_absolute():
        return raw
    return REPO_ROOT / raw


class RunCreationHandlerAdapter:
    def __init__(self, create_run_service: CreateRunService, orchestrator: DemoRunOrchestrator) -> None:
        self._service = create_run_service
        self._orchestrator = orchestrator

    async def create_run(
        self,
        payload: dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        from app.application.create_run_service import CreateRunCommand

        result = self._service.execute(
            CreateRunCommand(
                user_input=payload["user_input"],
                goal_type=payload.get("goal_type"),
                time_budget=payload.get("time_budget"),
                preferred_resource_style=payload.get("preferred_resource_style"),
                course_scope=payload.get("course_scope"),
                idempotency_key=idempotency_key,
                student_id=payload.get("student_id"),
            )
        )
        asyncio.create_task(self._orchestrator.advance_run(result.run_id))
        return {
            "run_id": result.run_id,
            "status": result.status,
            "current_stage": result.current_stage,
            "stream_url": result.stream_url,
            "poll_url": result.poll_url,
            "created_at": result.created_at,
        }


class RunSnapshotReaderAdapter:
    def __init__(self, get_run_snapshot_service: GetRunSnapshotService) -> None:
        self._service = get_run_snapshot_service

    async def get_run_snapshot(self, run_id: str) -> dict[str, Any] | None:
        return self._service.execute(run_id)


class RunListReaderAdapter:
    def __init__(self, run_repository: RunRepositoryProtocol) -> None:
        self._run_repository = run_repository

    async def list_runs(self) -> list[dict[str, Any]]:
        runs = self._run_repository.list_all()

        def _sort_key(run: dict[str, Any]) -> str:
            return str(run.get("updated_at") or run.get("created_at") or "")

        return sorted(runs, key=_sort_key, reverse=True)


class RunEventsReaderAdapter:
    def __init__(self, event_repository: RunEventRepositoryProtocol) -> None:
        self._event_repository = event_repository

    async def list_run_events(
        self,
        run_id: str,
        *,
        limit: int = 50,
        after_event_id: str | None = None,
    ) -> list[dict[str, Any]]:
        return self._event_repository.list_by_run_id(
            run_id,
            after_event_id=after_event_id,
            limit=limit,
        )


class RunTasksReaderAdapter:
    def __init__(
        self,
        run_repository: RunRepositoryProtocol,
        task_repository: TaskRepositoryProtocol,
    ) -> None:
        self._run_repository = run_repository
        self._task_repository = task_repository

    async def get_run_tasks(self, run_id: str) -> list[dict[str, Any]] | None:
        run = self._run_repository.get_by_run_id(run_id)
        if run is None:
            return None
        tasks = self._task_repository.list_by_run(run_id)
        return [task.to_dict() for task in tasks]


class StudentProfileReaderAdapter:
    def __init__(self, student_profile_repository) -> None:
        self._student_profile_repository = student_profile_repository

    async def get_student_profile(self, student_id: str) -> dict[str, Any] | None:
        return self._student_profile_repository.get(student_id)


class AssessmentReaderAdapter:
    def __init__(self, run_repository: RunRepositoryProtocol) -> None:
        self._run_repository = run_repository

    async def get_run_assessment(self, run_id: str) -> dict[str, Any] | None:
        run = self._run_repository.get_by_run_id(run_id)
        if run is None:
            return None
        return run.get("assessment_summary")


class PracticeAttemptHandlerAdapter:
    def __init__(self, service: RecordPracticeAttemptService) -> None:
        self._service = service

    async def record_practice_attempt(self, run_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._service.execute(run_id=run_id, **payload)


class ResourceFeedbackHandlerAdapter:
    def __init__(self, service: RecordResourceFeedbackService) -> None:
        self._service = service

    async def record_resource_feedback(self, run_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._service.execute(run_id=run_id, **payload)


class RunCancellationHandlerAdapter:
    def __init__(
        self,
        run_repository: RunRepositoryProtocol,
        event_repository: RunEventRepositoryProtocol,
        task_queue: TaskQueue,
    ) -> None:
        self._run_repository = run_repository
        self._event_repository = event_repository
        self._task_queue = task_queue

    async def cancel_run(self, run_id: str) -> dict[str, Any]:
        run = self._run_repository.get_model_by_run_id(run_id)
        if run is None:
            return {
                "run_id": run_id,
                "status": "not_found",
                "current_stage": None,
                "message": "run not found",
            }

        if run.status == "cancelled" or run.cancel_state == "cancelled":
            return {
                "run_id": run.run_id,
                "status": "cancelled",
                "current_stage": run.current_stage,
                "message": "Run already cancelled.",
            }

        if run.status == "cancelling" or run.cancel_state == "cancelling":
            return {
                "run_id": run.run_id,
                "status": "cancelling",
                "current_stage": run.current_stage,
                "message": "Cancellation already in progress.",
            }

        cancelling_at = datetime.now(UTC).isoformat()
        run.status = "cancelling"
        run.cancel_state = "cancelling"
        run.updated_at = cancelling_at
        run.append_sidebar_event("Cancelling run")
        self._run_repository.save(run)
        self._event_repository.append(
            {
                "event_id": f"evt_cancelling_{run_id}",
                "run_id": run_id,
                "event_type": "run_status",
                "stage": "system",
                "payload": {
                    "message": "Cancellation requested.",
                    "status": "cancelling",
                    "current_stage": run.current_stage,
                },
                "created_at": cancelling_at,
            }
        )

        await self._task_queue.cancel_run(run_id)
        run = self._run_repository.get_model_by_run_id(run_id) or run
        cancelled_at = datetime.now(UTC).isoformat()
        run.updated_at = cancelled_at
        run.append_sidebar_event("Run cancelled")
        self._run_repository.save(run)
        self._event_repository.append(
            {
                "event_id": f"evt_cancel_{run_id}",
                "run_id": run_id,
                "event_type": "run_cancelled",
                "stage": "system",
                "payload": {"message": "Run cancelled.", "status": "cancelled"},
                "created_at": cancelled_at,
            }
        )
        return {
            "run_id": run.run_id,
            "status": "cancelled",
            "current_stage": run.current_stage,
            "message": "Cancellation requested.",
        }


class RunCardRegenerationHandlerAdapter:
    def __init__(self, orchestrator: DemoRunOrchestrator) -> None:
        self._orchestrator = orchestrator

    async def regenerate_card(
        self,
        run_id: str,
        *,
        card_id: str,
        stage_id: str | None = None,
    ) -> dict[str, Any]:
        result = await self._orchestrator.regenerate_card(
            run_id,
            card_id,
            stage_id=stage_id,
        )
        if result is None:
            return {
                "run_id": run_id,
                "card_id": card_id,
                "stage_id": stage_id,
                "status": "not_found",
                "message": "run or card not found",
                "updated_at": None,
            }
        return result


class RunFollowupHandlerAdapter:
    def __init__(
        self,
        run_repository: RunRepositoryProtocol,
        event_repository: RunEventRepositoryProtocol,
        orchestrator: DemoRunOrchestrator,
    ) -> None:
        self._run_repository = run_repository
        self._event_repository = event_repository
        self._orchestrator = orchestrator

    async def submit_followup(
        self,
        run_id: str,
        *,
        message: str,
        mode: RunFollowupMode = "run_revision",
    ) -> dict[str, Any]:
        run = self._run_repository.get_model_by_run_id(run_id)
        accepted_at = datetime.now(UTC).isoformat()
        if run is None:
            return {
                "run_id": run_id,
                "status": "not_found",
                "current_stage": None,
                "accepted_at": accepted_at,
            }

        if mode == "tutor_question":
            return await self._submit_tutor_followup(run, message=message, accepted_at=accepted_at)

        run.status = "streaming"
        run.updated_at = accepted_at
        run.sidebar_summary["input_summary"] = message
        run.append_sidebar_event("Followup accepted")
        self._run_repository.save(run)
        self._event_repository.append(
            {
                "event_id": f"evt_followup_{run_id}",
                "run_id": run_id,
                "event_type": "run_status",
                "stage": "system",
                "payload": {
                    "message": "Followup accepted.",
                    "status": "streaming",
                    "current_stage": run.current_stage,
                },
                "created_at": accepted_at,
            }
        )

        await self._orchestrator.regenerate_stage_from_followup(run_id, message=message)
        return {
            "run_id": run.run_id,
            "status": "streaming",
            "current_stage": run.current_stage,
            "accepted_at": accepted_at,
        }

    async def _submit_tutor_followup(
        self,
        run,
        *,
        message: str,
        accepted_at: str,
    ) -> dict[str, Any]:
        tutor_state = dict(run.tutor_state)
        if tutor_state.get("in_flight"):
            return {
                "run_id": run.run_id,
                "status": "busy",
                "current_stage": run.current_stage,
                "accepted_at": accepted_at,
            }

        tutor_state.update(
            {
                "in_flight": True,
                "mode": "tutor_question",
                "last_submitted_at": accepted_at,
            }
        )
        run.tutor_state = tutor_state
        run.updated_at = accepted_at
        run.append_sidebar_event("Tutor question accepted")
        self._run_repository.save(run)
        self._event_repository.append(
            {
                "event_id": f"evt_{uuid4().hex[:12]}",
                "run_id": run.run_id,
                "event_type": "run_status",
                "stage": "system",
                "payload": {
                    "message": "Tutor question accepted.",
                    "status": "accepted",
                    "current_stage": run.current_stage,
                    "mode": "tutor_question",
                },
                "created_at": accepted_at,
            }
        )

        async def _run_tutor_answer() -> None:
            try:
                await self._orchestrator.answer_tutor_question(run.run_id, message=message)
            except Exception as exc:
                latest = self._run_repository.get_model_by_run_id(run.run_id)
                if latest is not None and latest.status not in {"cancelled", "cancelling"} and latest.cancel_state != "cancelled":
                    failed_at = datetime.now(UTC).isoformat()
                    latest.updated_at = failed_at
                    latest.append_sidebar_event("Tutor answer failed")
                    self._run_repository.save(latest)
                    self._event_repository.append(
                        {
                            "event_id": f"evt_{uuid4().hex[:12]}",
                            "run_id": run.run_id,
                            "event_type": "run_failed",
                            "stage": "tutor_stage",
                            "payload": {
                                "message": str(exc),
                                "status": "failed",
                                "mode": "tutor_question",
                                "current_stage": latest.current_stage,
                                "failure": {
                                    "source": "tutor_question",
                                    "message": str(exc),
                                },
                            },
                            "created_at": failed_at,
                        }
                    )
            finally:
                latest = self._run_repository.get_model_by_run_id(run.run_id)
                if latest is None:
                    return
                latest.tutor_state = dict(latest.tutor_state)
                latest.tutor_state["in_flight"] = False
                latest.updated_at = datetime.now(UTC).isoformat()
                self._run_repository.save(latest)

        asyncio.create_task(_run_tutor_answer())
        return {
            "run_id": run.run_id,
            "status": "accepted",
            "current_stage": run.current_stage,
            "accepted_at": accepted_at,
        }


class RunEventStreamAdapter:
    def __init__(self, event_repository: RunEventRepositoryProtocol) -> None:
        self._event_repository = event_repository

    async def stream_events(
        self,
        run_id: str,
        *,
        last_event_id: str | None = None,
    ) -> AsyncIterator[dict[str, Any]]:
        cursor = last_event_id
        heartbeat_counter = 0
        for _ in range(80):
            events = self._event_repository.list_by_run_id(
                run_id,
                after_event_id=cursor,
                limit=200,
            )
            if events:
                for event in events:
                    cursor = event["event_id"]
                    yield {
                        "id": event["event_id"],
                        "event": event["event_type"],
                        "data": event,
                    }
                if events[-1]["event_type"] in {"run_completed", "run_failed", "run_cancelled"}:
                    yield {
                        "event": "heartbeat",
                        "data": {"run_id": run_id, "ok": True},
                    }
                    return

            heartbeat_counter += 1
            if heartbeat_counter % 4 == 0:
                yield {
                    "event": "heartbeat",
                    "data": {"run_id": run_id, "ok": True},
                }
            await asyncio.sleep(0.25)


class DependencyContainer:
    def __init__(
        self,
        *,
        storage_mode: str | None = None,
        sqlite_path: str | Path | None = None,
    ) -> None:
        self.storage_mode = storage_mode or os.getenv("APP_STORAGE_MODE", "sqlite")
        self.sqlite_path = _resolve_sqlite_path(sqlite_path)
        self.run_repository = (
            InMemoryRunRepository()
            if self.storage_mode == "memory"
            else SqliteRunRepository(self.sqlite_path)
        )
        self.student_profile_repository = (
            InMemoryStudentProfileRepository()
            if self.storage_mode == "memory"
            else SqliteStudentProfileRepository(self.sqlite_path)
        )
        self.learning_event_repository = (
            InMemoryLearningEventRepository()
            if self.storage_mode == "memory"
            else SqliteLearningEventRepository(self.sqlite_path)
        )
        self.event_repository = (
            InMemoryEventRepository()
            if self.storage_mode == "memory"
            else SqliteRunEventRepository(self.sqlite_path)
        )
        self.task_repository = (
            InMemoryTaskRepository()
            if self.storage_mode == "memory"
            else SqliteTaskRepository(self.sqlite_path)
        )
        self.retrieval_snapshot_repository = (
            InMemoryRetrievalSnapshotRepository()
            if self.storage_mode == "memory"
            else SqliteRetrievalSnapshotRepository(self.sqlite_path)
        )
        self.sse_publisher = SsePublisher()
        self.retrieval_client = RetrievalClient()
        llm_client = LlmGenerationClient.from_env() if LlmGenerationClient.is_enabled_from_env() else None
        self.llm_generation_client = llm_client
        self.planning_agent_client = PlanningAgentClient(llm_client=llm_client)
        self.generation_agent_client = GenerationAgentClient(llm_client=llm_client)
        self.quality_check_client = QualityCheckClient()
        self.assessment_diagnosis_client = AssessmentDiagnosisClient()
        self.learner_profile_update_service = UpdateLearnerProfileService()
        self.run_recovery_service = RunRecoveryService(
            run_repository=self.run_repository,
            task_repository=self.task_repository,
        )
        self.recompute_assessment_service = RecomputeAssessmentService(
            run_repository=self.run_repository,
            learning_event_repository=self.learning_event_repository,
            student_profile_repository=self.student_profile_repository,
        )
        self.task_worker = TaskWorker(
            run_repository=self.run_repository,
            retrieval_snapshot_repository=self.retrieval_snapshot_repository,
            retrieval_client=self.retrieval_client,
            llm_generation_client=self.llm_generation_client,
            quality_check_client=self.quality_check_client,
        )
        self.task_queue = TaskQueue(
            task_repository=self.task_repository,
            run_repository=self.run_repository,
            worker=self.task_worker,
        )
        self.orchestrator = DemoRunOrchestrator(
            self.run_repository,
            self.event_repository,
            planning_agent_client=self.planning_agent_client,
            generation_agent_client=self.generation_agent_client,
            retrieval_client=self.retrieval_client,
            quality_check_client=self.quality_check_client,
            task_queue=self.task_queue,
            task_repository=self.task_repository,
            retrieval_snapshot_repository=self.retrieval_snapshot_repository,
            student_profile_repository=self.student_profile_repository,
            learner_profile_update_service=self.learner_profile_update_service,
        )

    async def startup(self) -> None:
        if self.storage_mode != "sqlite":
            return
        summary = self.run_recovery_service.recover()
        for run_id in summary.resumable_run_ids:
            await self.orchestrator.resume_run(run_id)

    def create_run_service(self) -> CreateRunService:
        return CreateRunService(
            self.run_repository,
            self.event_repository,
            student_profile_repository=self.student_profile_repository,
        )

    def create_student_profile_reader(self) -> StudentProfileReaderAdapter:
        return StudentProfileReaderAdapter(self.student_profile_repository)

    def create_assessment_reader(self) -> AssessmentReaderAdapter:
        return AssessmentReaderAdapter(self.run_repository)

    def get_run_snapshot_service(self) -> GetRunSnapshotService:
        return GetRunSnapshotService(self.run_repository)

    def create_run_creation_handler(self) -> RunCreationHandlerAdapter:
        return RunCreationHandlerAdapter(self.create_run_service(), self.orchestrator)

    def create_run_list_reader(self) -> RunListReaderAdapter:
        return RunListReaderAdapter(self.run_repository)

    def create_run_snapshot_reader(self) -> RunSnapshotReaderAdapter:
        return RunSnapshotReaderAdapter(self.get_run_snapshot_service())

    def create_practice_attempt_handler(self) -> PracticeAttemptHandlerAdapter:
        service = RecordPracticeAttemptService(
            run_repository=self.run_repository,
            learning_event_repository=self.learning_event_repository,
            recompute_assessment_service=self.recompute_assessment_service,
            diagnosis_client=self.assessment_diagnosis_client,
        )
        return PracticeAttemptHandlerAdapter(service)

    def create_resource_feedback_handler(self) -> ResourceFeedbackHandlerAdapter:
        service = RecordResourceFeedbackService(
            run_repository=self.run_repository,
            learning_event_repository=self.learning_event_repository,
            recompute_assessment_service=self.recompute_assessment_service,
            diagnosis_client=self.assessment_diagnosis_client,
        )
        return ResourceFeedbackHandlerAdapter(service)

    def create_run_events_reader(self) -> RunEventsReaderAdapter:
        return RunEventsReaderAdapter(self.event_repository)

    def create_run_tasks_reader(self) -> RunTasksReaderAdapter:
        return RunTasksReaderAdapter(self.run_repository, self.task_repository)

    def create_run_cancellation_handler(self) -> RunCancellationHandlerAdapter:
        return RunCancellationHandlerAdapter(
            self.run_repository,
            self.event_repository,
            self.task_queue,
        )

    def create_run_card_regeneration_handler(self) -> RunCardRegenerationHandlerAdapter:
        return RunCardRegenerationHandlerAdapter(self.orchestrator)

    def create_run_followup_handler(self) -> RunFollowupHandlerAdapter:
        return RunFollowupHandlerAdapter(self.run_repository, self.event_repository, self.orchestrator)

    def create_run_event_stream(self) -> RunEventStreamAdapter:
        return RunEventStreamAdapter(self.event_repository)


container = DependencyContainer()
