from __future__ import annotations

from contextlib import asynccontextmanager
import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.contracts import ApiServices
from app.api.api_router import api_router
from app.api.dependencies import bind_api_services
from app.dependencies import container


def configure_llm_debug_logging(log_path: Path | None = None) -> None:
    resolved_path = log_path or Path(__file__).resolve().parents[1] / "llm-debug.log"
    resolved_path.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("app.integrations.llm_generation_client")
    logger.setLevel(logging.INFO)

    target = str(resolved_path.resolve())
    for handler in logger.handlers:
        if isinstance(handler, logging.FileHandler) and Path(handler.baseFilename).resolve() == Path(target):
            return

    file_handler = logging.FileHandler(resolved_path, encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    )
    logger.addHandler(file_handler)


def create_app() -> FastAPI:
    configure_llm_debug_logging()

    @asynccontextmanager
    async def _lifespan(_: FastAPI):
        await container.startup()
        yield

    app = FastAPI(title="Learning Package Backend", version="0.1.0", lifespan=_lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://127.0.0.1:3000",
            "http://localhost:3000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    bind_api_services(
        app,
        ApiServices(
            run_creation_handler=container.create_run_creation_handler(),
            run_list_reader=container.create_run_list_reader(),
            run_snapshot_reader=container.create_run_snapshot_reader(),
            run_events_reader=container.create_run_events_reader(),
            run_tasks_reader=container.create_run_tasks_reader(),
            student_profile_reader=container.create_student_profile_reader(),
            assessment_reader=container.create_assessment_reader(),
            practice_attempt_handler=container.create_practice_attempt_handler(),
            resource_feedback_handler=container.create_resource_feedback_handler(),
            run_cancellation_handler=container.create_run_cancellation_handler(),
            run_card_regeneration_handler=container.create_run_card_regeneration_handler(),
            run_followup_handler=container.create_run_followup_handler(),
            run_event_stream=container.create_run_event_stream(),
        ),
    )
    app.include_router(api_router)
    return app


app = create_app()
