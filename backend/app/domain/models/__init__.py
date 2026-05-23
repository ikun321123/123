from .learning_event import LearningEvent
from .retrieval_snapshot import RetrievalSnapshot
from .resource_card import ResourceCard
from .run import Run
from .run_event import RunEvent
from .task import QueueTask

try:
    from .llm_schemas import get_schema_model, validate_schema_payload
except ModuleNotFoundError as exc:  # pragma: no cover - exercised only in minimal test envs
    if exc.name != "pydantic":
        raise

    def get_schema_model(*args, **kwargs):  # type: ignore[no-redef]
        raise ModuleNotFoundError("pydantic is required to load schema models")

    def validate_schema_payload(*args, **kwargs):  # type: ignore[no-redef]
        raise ModuleNotFoundError("pydantic is required to validate schema payloads")

__all__ = [
    "Run",
    "RunEvent",
    "LearningEvent",
    "ResourceCard",
    "RetrievalSnapshot",
    "QueueTask",
    "get_schema_model",
    "validate_schema_payload",
]
