from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.contracts import ApiServices
from app.api.api_router import api_router
from app.api.dependencies import bind_api_services
from app.dependencies import container


def create_app() -> FastAPI:
    app = FastAPI(title="Learning Package Backend", version="0.1.0")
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
            run_snapshot_reader=container.create_run_snapshot_reader(),
            run_events_reader=container.create_run_events_reader(),
            run_cancellation_handler=container.create_run_cancellation_handler(),
            run_card_regeneration_handler=container.create_run_card_regeneration_handler(),
            run_followup_handler=container.create_run_followup_handler(),
            run_event_stream=container.create_run_event_stream(),
        ),
    )
    app.include_router(api_router)
    return app


app = create_app()
