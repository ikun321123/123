from __future__ import annotations

from fastapi import APIRouter

from .runs_controller import router as runs_router
from .sse_controller import router as sse_router


api_router = APIRouter()
api_router.include_router(runs_router)
api_router.include_router(sse_router)

__all__ = ["api_router"]
