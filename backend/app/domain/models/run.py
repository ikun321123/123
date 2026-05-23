from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any, Literal

from .assessment import AssessmentSummary
from .retrieval_snapshot import RetrievalSnapshot
from .resource_card import ResourceCard


RunStatus = Literal[
    "pending",
    "streaming",
    "completed",
    "partial_completed",
    "failed",
    "cancelling",
    "cancelled",
]


@dataclass(slots=True)
class Run:
    run_id: str
    idempotency_key: str | None = None
    student_id: str | None = None
    status: RunStatus | str = "pending"
    current_stage: str = "run_created"
    generation_revision: int = 0
    run_deadline_at: str | None = None
    learner_profile: dict[str, Any] = field(default_factory=dict)
    retrieval_snapshot_summary: RetrievalSnapshot | None = None
    assessment_summary: AssessmentSummary | None = None
    learning_path: dict[str, Any] = field(default_factory=dict)
    cards_by_stage: dict[str, list[ResourceCard]] = field(default_factory=dict)
    stage_slots: dict[str, dict[str, str]] = field(default_factory=dict)
    sidebar_summary: dict[str, Any] = field(default_factory=dict)
    tutor_state: dict[str, Any] = field(default_factory=dict)
    timeouts: dict[str, Any] = field(default_factory=dict)
    cancel_state: str = "active"
    created_at: str = ""
    updated_at: str = ""

    def with_updated_timestamp(self, updated_at: str) -> "Run":
        clone = Run.from_mapping(self.to_dict())
        clone.updated_at = updated_at
        return clone

    def set_cards_for_stage(self, stage_id: str, cards: list[ResourceCard | dict[str, Any]]) -> None:
        stage_cards = [
            card if isinstance(card, ResourceCard) else ResourceCard.from_mapping(card)
            for card in cards
        ]
        slot_map: dict[str, str] = {}
        for card in stage_cards:
            slot_key = self._slot_key_for(stage_id, str(card.card_type), card.slot_key)
            card.slot_key = slot_key
            slot_map[str(card.card_type)] = slot_key
        self.cards_by_stage[stage_id] = stage_cards
        self.stage_slots[stage_id] = slot_map

    def upsert_card_for_stage_slot(
        self,
        stage_id: str,
        card_type: str,
        card: ResourceCard | dict[str, Any],
    ) -> None:
        model = card if isinstance(card, ResourceCard) else ResourceCard.from_mapping(card)
        slot_key = self._slot_key_for(stage_id, card_type, model.slot_key)
        model.slot_key = slot_key

        cards = list(self.cards_by_stage.get(stage_id, []))
        replaced = False
        for index, existing in enumerate(cards):
            existing_slot_key = self._slot_key_for(
                stage_id,
                str(existing.card_type),
                existing.slot_key,
            )
            if existing_slot_key == slot_key:
                cards[index] = model
                replaced = True
                break
        if not replaced:
            cards.append(model)

        self.cards_by_stage[stage_id] = cards
        self.stage_slots.setdefault(stage_id, {})[card_type] = slot_key

    def revision_matches(self, generation_revision: int) -> bool:
        return generation_revision == self.generation_revision

    def append_sidebar_event(self, message: str, limit: int = 5) -> None:
        events = list(self.sidebar_summary.get("latest_key_events", []))
        events.append(message)
        self.sidebar_summary["latest_key_events"] = events[-limit:]

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> "Run":
        raw_cards = data.get("cards_by_stage", {})
        cards_by_stage: dict[str, list[ResourceCard]] = {}
        for stage_id, cards in raw_cards.items():
            cards_by_stage[stage_id] = [
                card if isinstance(card, ResourceCard) else ResourceCard.from_mapping(card)
                for card in cards
            ]

        return cls(
            run_id=data["run_id"],
            idempotency_key=data.get("idempotency_key"),
            student_id=data.get("student_id"),
            status=data.get("status", "pending"),
            current_stage=data.get("current_stage", "run_created"),
            generation_revision=data.get(
                "generation_revision",
                data.get("sidebar_summary", {}).get("generation_revision", 0),
            ),
            run_deadline_at=data.get("run_deadline_at"),
            learner_profile=deepcopy(data.get("learner_profile", {})),
            retrieval_snapshot_summary=cls._coerce_retrieval_snapshot(data.get("retrieval_snapshot_summary")),
            assessment_summary=cls._coerce_assessment_summary(data.get("assessment_summary")),
            learning_path=deepcopy(data.get("learning_path", {})),
            cards_by_stage=cards_by_stage,
            stage_slots=deepcopy(data.get("stage_slots", {})),
            sidebar_summary=deepcopy(data.get("sidebar_summary", {})),
            tutor_state=deepcopy(data.get("tutor_state", {})),
            timeouts=deepcopy(data.get("timeouts", {})),
            cancel_state=data.get("cancel_state", "active"),
            created_at=data.get("created_at", ""),
            updated_at=data.get("updated_at", ""),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "idempotency_key": self.idempotency_key,
            "student_id": self.student_id,
            "status": self.status,
            "current_stage": self.current_stage,
            "generation_revision": self.generation_revision,
            "run_deadline_at": self.run_deadline_at,
            "learner_profile": deepcopy(self.learner_profile),
            "retrieval_snapshot_summary": self._serialize_retrieval_snapshot(self.retrieval_snapshot_summary),
            "assessment_summary": self._serialize_assessment_summary(self.assessment_summary),
            "learning_path": deepcopy(self.learning_path),
            "cards_by_stage": {
                stage_id: [card.to_dict() for card in cards]
                for stage_id, cards in self.cards_by_stage.items()
            },
            "stage_slots": deepcopy(self.stage_slots),
            "sidebar_summary": deepcopy(self.sidebar_summary),
            "tutor_state": deepcopy(self.tutor_state),
            "timeouts": deepcopy(self.timeouts),
            "cancel_state": self.cancel_state,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @staticmethod
    def _slot_key_for(stage_id: str, card_type: str, slot_key: str | None = None) -> str:
        return slot_key or f"{stage_id}:{card_type}"

    @staticmethod
    def _coerce_retrieval_snapshot(
        snapshot: RetrievalSnapshot | dict[str, Any] | None,
    ) -> RetrievalSnapshot | None:
        if snapshot is None:
            return None
        if isinstance(snapshot, RetrievalSnapshot):
            return RetrievalSnapshot.from_mapping(snapshot.to_dict())
        return RetrievalSnapshot.from_mapping(deepcopy(snapshot))

    @staticmethod
    def _serialize_retrieval_snapshot(
        snapshot: RetrievalSnapshot | dict[str, Any] | None,
    ) -> dict[str, Any] | None:
        if snapshot is None:
            return None
        if isinstance(snapshot, RetrievalSnapshot):
            return snapshot.to_dict()
        return deepcopy(snapshot)

    @staticmethod
    def _coerce_assessment_summary(
        summary: AssessmentSummary | dict[str, Any] | None,
    ) -> AssessmentSummary | None:
        if summary is None:
            return None
        if isinstance(summary, AssessmentSummary):
            return AssessmentSummary.from_mapping(summary.to_dict())
        return AssessmentSummary.from_mapping(deepcopy(summary))

    @staticmethod
    def _serialize_assessment_summary(
        summary: AssessmentSummary | dict[str, Any] | None,
    ) -> dict[str, Any] | None:
        if summary is None:
            return None
        if isinstance(summary, AssessmentSummary):
            return summary.to_dict()
        return deepcopy(summary)
