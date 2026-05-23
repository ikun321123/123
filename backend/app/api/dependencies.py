from __future__ import annotations

from typing import Any

from fastapi import HTTPException, Request, status

from .contracts import (
    AssessmentReader,
    ApiServices,
    PracticeAttemptHandler,
    ResourceFeedbackHandler,
    RunCreationHandler,
    RunCancellationHandler,
    RunCardRegenerationHandler,
    RunEventStream,
    RunEventsReader,
    RunFollowupHandler,
    RunListReader,
    RunSnapshotReader,
    StudentProfileReader,
    RunTasksReader,
)

_SERVICE_CONTAINER_KEY = "api_services"


def bind_api_services(app: Any, services: ApiServices) -> None:
    """Attach API-facing service implementations to a FastAPI app instance."""

    setattr(app.state, _SERVICE_CONTAINER_KEY, services)


def get_api_services(request: Request) -> ApiServices:
    services = getattr(request.app.state, _SERVICE_CONTAINER_KEY, None)
    if isinstance(services, ApiServices):
        return services

    return ApiServices()


def _missing_dependency(name: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=(
            f"{name} is not wired yet. "
            "Attach concrete implementations via bind_api_services(app, ApiServices(...))."
        ),
    )


def get_run_snapshot_reader(request: Request) -> RunSnapshotReader:
    services = get_api_services(request)
    if services.run_snapshot_reader is None:
        raise _missing_dependency("run_snapshot_reader")
    return services.run_snapshot_reader


def get_run_creation_handler(request: Request) -> RunCreationHandler:
    services = get_api_services(request)
    if services.run_creation_handler is None:
        raise _missing_dependency("run_creation_handler")
    return services.run_creation_handler


def get_run_list_reader(request: Request) -> RunListReader:
    services = get_api_services(request)
    if services.run_list_reader is None:
        raise _missing_dependency("run_list_reader")
    return services.run_list_reader


def get_run_events_reader(request: Request) -> RunEventsReader:
    services = get_api_services(request)
    if services.run_events_reader is None:
        raise _missing_dependency("run_events_reader")
    return services.run_events_reader


def get_run_tasks_reader(request: Request) -> RunTasksReader:
    services = get_api_services(request)
    if services.run_tasks_reader is None:
        raise _missing_dependency("run_tasks_reader")
    return services.run_tasks_reader


def get_student_profile_reader(request: Request) -> StudentProfileReader:
    services = get_api_services(request)
    if services.student_profile_reader is None:
        raise _missing_dependency("student_profile_reader")
    return services.student_profile_reader


def get_assessment_reader(request: Request) -> AssessmentReader:
    services = get_api_services(request)
    if services.assessment_reader is None:
        raise _missing_dependency("assessment_reader")
    return services.assessment_reader


def get_practice_attempt_handler(request: Request) -> PracticeAttemptHandler:
    services = get_api_services(request)
    if services.practice_attempt_handler is None:
        raise _missing_dependency("practice_attempt_handler")
    return services.practice_attempt_handler


def get_resource_feedback_handler(request: Request) -> ResourceFeedbackHandler:
    services = get_api_services(request)
    if services.resource_feedback_handler is None:
        raise _missing_dependency("resource_feedback_handler")
    return services.resource_feedback_handler


def get_run_cancellation_handler(request: Request) -> RunCancellationHandler:
    services = get_api_services(request)
    if services.run_cancellation_handler is None:
        raise _missing_dependency("run_cancellation_handler")
    return services.run_cancellation_handler


def get_run_card_regeneration_handler(request: Request) -> RunCardRegenerationHandler:
    services = get_api_services(request)
    if services.run_card_regeneration_handler is None:
        raise _missing_dependency("run_card_regeneration_handler")
    return services.run_card_regeneration_handler


def get_run_followup_handler(request: Request) -> RunFollowupHandler:
    services = get_api_services(request)
    if services.run_followup_handler is None:
        raise _missing_dependency("run_followup_handler")
    return services.run_followup_handler


def get_run_event_stream(request: Request) -> RunEventStream:
    services = get_api_services(request)
    if services.run_event_stream is None:
        raise _missing_dependency("run_event_stream")
    return services.run_event_stream
