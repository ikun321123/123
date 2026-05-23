from __future__ import annotations

from dataclasses import dataclass
from typing import Any, AsyncIterator, Literal, Protocol


RunFollowupMode = Literal["run_revision", "tutor_question"]


class RunCreationHandler(Protocol):
    async def create_run(
        self,
        payload: dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Create or reuse a run and return a serialized acknowledgement."""


class RunSnapshotReader(Protocol):
    async def get_run_snapshot(self, run_id: str) -> dict[str, Any] | None:
        """Return a serialized run snapshot, including optional failure metadata, or None."""


class RunListReader(Protocol):
    async def list_runs(self) -> list[dict[str, Any]]:
        """Return serialized runs ordered for history display."""


class RunEventsReader(Protocol):
    async def list_run_events(
        self,
        run_id: str,
        *,
        limit: int = 50,
        after_event_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return serialized run events ordered from oldest to newest."""


class RunTasksReader(Protocol):
    async def get_run_tasks(self, run_id: str) -> list[dict[str, Any]] | None:
        """Return serialized queue tasks for a run, or None when the run does not exist."""


class StudentProfileReader(Protocol):
    async def get_student_profile(self, student_id: str) -> dict[str, Any] | None:
        """Return the serialized long-term learner profile for a student, or None."""


class AssessmentReader(Protocol):
    async def get_run_assessment(self, run_id: str) -> dict[str, Any] | None:
        """Return the latest persisted assessment summary for a run, or None."""


class PracticeAttemptHandler(Protocol):
    async def record_practice_attempt(self, run_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Record a practice attempt and return the latest serialized assessment."""


class ResourceFeedbackHandler(Protocol):
    async def record_resource_feedback(self, run_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Record resource feedback and return the latest serialized assessment."""


class RunCancellationHandler(Protocol):
    async def cancel_run(self, run_id: str) -> dict[str, Any]:
        """Cancel a run and return a serialized acknowledgement."""


class RunCardRegenerationHandler(Protocol):
    async def regenerate_card(
        self,
        run_id: str,
        *,
        card_id: str,
        stage_id: str | None = None,
    ) -> dict[str, Any]:
        """Regenerate a single card and return a serialized acknowledgement."""


class RunFollowupHandler(Protocol):
    async def submit_followup(
        self,
        run_id: str,
        *,
        message: str,
        mode: RunFollowupMode = "run_revision",
    ) -> dict[str, Any]:
        """Submit a mode-aware followup for an existing run."""


class RunEventStream(Protocol):
    async def stream_events(
        self,
        run_id: str,
        *,
        last_event_id: str | None = None,
    ) -> AsyncIterator[dict[str, Any]]:
        """Yield serialized SSE-ready event payloads for the run."""


@dataclass(slots=True)
class ApiServices:
    run_creation_handler: RunCreationHandler | None = None
    run_list_reader: RunListReader | None = None
    run_snapshot_reader: RunSnapshotReader | None = None
    run_events_reader: RunEventsReader | None = None
    run_tasks_reader: RunTasksReader | None = None
    student_profile_reader: StudentProfileReader | None = None
    assessment_reader: AssessmentReader | None = None
    practice_attempt_handler: PracticeAttemptHandler | None = None
    resource_feedback_handler: ResourceFeedbackHandler | None = None
    run_cancellation_handler: RunCancellationHandler | None = None
    run_card_regeneration_handler: RunCardRegenerationHandler | None = None
    run_followup_handler: RunFollowupHandler | None = None
    run_event_stream: RunEventStream | None = None
