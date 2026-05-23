from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class AssessmentSummary:
    knowledge_mastery: float | int | None = None
    resource_fit_score: float | None = None
    learning_risk_level: str | None = None
    weak_knowledge_tags: list[str] = field(default_factory=list)
    recommended_resource_types: list[str] = field(default_factory=list)
    recommended_plan_adjustments: list[str] = field(default_factory=list)
    diagnosis_status: str | None = None
    llm_diagnosis: str | None = None
    adjustment_rationale: str | None = None
    student_facing_summary: str | None = None
    updated_at: str = ""

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> "AssessmentSummary":
        return cls(
            knowledge_mastery=data.get("knowledge_mastery"),
            resource_fit_score=data.get("resource_fit_score"),
            learning_risk_level=data.get("learning_risk_level"),
            weak_knowledge_tags=list(data.get("weak_knowledge_tags", [])),
            recommended_resource_types=list(data.get("recommended_resource_types", [])),
            recommended_plan_adjustments=list(data.get("recommended_plan_adjustments", [])),
            diagnosis_status=data.get("diagnosis_status"),
            llm_diagnosis=data.get("llm_diagnosis"),
            adjustment_rationale=data.get("adjustment_rationale"),
            student_facing_summary=data.get("student_facing_summary"),
            updated_at=data.get("updated_at", ""),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "knowledge_mastery": self.knowledge_mastery,
            "resource_fit_score": self.resource_fit_score,
            "learning_risk_level": self.learning_risk_level,
            "weak_knowledge_tags": list(self.weak_knowledge_tags),
            "recommended_resource_types": list(self.recommended_resource_types),
            "recommended_plan_adjustments": list(self.recommended_plan_adjustments),
            "diagnosis_status": self.diagnosis_status,
            "llm_diagnosis": self.llm_diagnosis,
            "adjustment_rationale": self.adjustment_rationale,
            "student_facing_summary": self.student_facing_summary,
            "updated_at": self.updated_at,
        }
