from __future__ import annotations

from fastapi import APIRouter

from .health_controller import router as health_router
from .runs_controller import router as runs_router
from .sse_controller import router as sse_router
from .student_profiles_controller import router as student_profiles_router


api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(runs_router)
api_router.include_router(sse_router)
api_router.include_router(student_profiles_router)

__all__ = ["api_router"]
