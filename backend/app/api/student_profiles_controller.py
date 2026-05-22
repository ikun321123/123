from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from .contracts import StudentProfileReader
from .dependencies import get_student_profile_reader
from .schemas import StudentProfileResponse


router = APIRouter(prefix="/api/student-profiles", tags=["student-profiles"])


@router.get("/{student_id}", response_model=StudentProfileResponse)
async def get_student_profile(
    student_id: str,
    reader: StudentProfileReader = Depends(get_student_profile_reader),
) -> StudentProfileResponse:
    profile = await reader.get_student_profile(student_id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student profile '{student_id}' was not found.",
        )

    return StudentProfileResponse.model_validate(profile)
