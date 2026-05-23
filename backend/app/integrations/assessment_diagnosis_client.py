from __future__ import annotations

from copy import deepcopy
from typing import Any


class AssessmentDiagnosisClient:
    def refresh(self, assessment_summary: Any) -> dict[str, Any]:
        summary = assessment_summary.to_dict() if hasattr(assessment_summary, "to_dict") else deepcopy(assessment_summary)
        summary["diagnosis_status"] = "ready"
        summary["llm_diagnosis"] = "Assessment diagnosis is available."
        summary["adjustment_rationale"] = "Use the latest score and preference signals to guide the next step."
        summary["student_facing_summary"] = "You have an updated diagnosis based on your recent work."
        return summary
