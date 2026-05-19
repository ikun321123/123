from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any, Literal, NotRequired, TypedDict


CardStatus = Literal["pending", "streaming", "ready", "partial", "failed"]
CardPriority = Literal["primary", "secondary", "action", "implementation", "structural"]
CardType = Literal[
    "concept_explainer",
    "knowledge_map",
    "practice_set",
    "code_demo",
    "learning_path",
    "extension_reading",
    "project_brief",
    "media_asset",
]


class CardError(TypedDict):
    code: str
    message: str
    recover_hint: NotRequired[str]


class CardCitation(TypedDict):
    unit_id: str
    version: str
    label: str
    reason: str


class CardAction(TypedDict):
    action_id: str
    label: str
    kind: str


@dataclass(slots=True)
class ResourceCard:
    card_id: str
    run_id: str
    stage_id: str
    card_type: CardType | str
    title: str
    subtitle: str | None = None
    slot_key: str | None = None
    status: CardStatus | str = "pending"
    priority: CardPriority | str = "secondary"
    default_expanded: bool = False
    is_shell: bool = False
    retryable: bool = False
    error: CardError | dict[str, Any] | None = None
    summary_tags: list[str] = field(default_factory=list)
    citations: list[CardCitation | dict[str, Any]] = field(default_factory=list)
    source_snapshot_ids: list[str] = field(default_factory=list)
    actions: list[CardAction | dict[str, Any]] = field(default_factory=list)
    body: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> "ResourceCard":
        return cls(
            card_id=data["card_id"],
            run_id=data["run_id"],
            stage_id=data["stage_id"],
            card_type=data["card_type"],
            title=data["title"],
            subtitle=data.get("subtitle"),
            slot_key=data.get("slot_key"),
            status=data.get("status", "pending"),
            priority=data.get("priority", "secondary"),
            default_expanded=data.get("default_expanded", False),
            is_shell=data.get("is_shell", False),
            retryable=data.get("retryable", False),
            error=deepcopy(data.get("error")),
            summary_tags=list(data.get("summary_tags", [])),
            citations=deepcopy(data.get("citations", [])),
            source_snapshot_ids=list(data.get("source_snapshot_ids", [])),
            actions=deepcopy(data.get("actions", [])),
            body=deepcopy(data.get("body", {})),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "card_id": self.card_id,
            "run_id": self.run_id,
            "stage_id": self.stage_id,
            "card_type": self.card_type,
            "title": self.title,
            "subtitle": self.subtitle,
            "slot_key": self.slot_key,
            "status": self.status,
            "priority": self.priority,
            "default_expanded": self.default_expanded,
            "is_shell": self.is_shell,
            "retryable": self.retryable,
            "error": deepcopy(self.error),
            "summary_tags": list(self.summary_tags),
            "citations": deepcopy(self.citations),
            "source_snapshot_ids": list(self.source_snapshot_ids),
            "actions": deepcopy(self.actions),
            "body": deepcopy(self.body),
        }
