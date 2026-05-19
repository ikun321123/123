from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

from app.domain.models import RetrievalSnapshot


class RetrievalInsufficientGroundingError(RuntimeError):
    """Raised when retrieval produced no grounded units for planning."""


class RetrievalClient:
    def __init__(self, corpus_path: Path | None = None) -> None:
        self._corpus_path = corpus_path or Path(__file__).resolve().parents[3] / "docs" / "2026-05-09-first-batch-concept-units.json"

    def freeze_snapshot(
        self,
        *,
        weak_topics: list[str],
        preferred_resource_style: list[str],
    ) -> RetrievalSnapshot:
        units = json.loads(self._corpus_path.read_text(encoding="utf-8"))
        normalized_topics = {topic.lower() for topic in weak_topics}
        normalized_styles = {style.lower() for style in preferred_resource_style}
        matched_units: list[dict[str, object]] = []
        affinity_buckets: dict[str, list[dict[str, object]]] = {
            style: [] for style in normalized_styles
        }

        for unit in units:
            topic = str(unit.get("topic", "")).lower()
            if normalized_topics and topic not in normalized_topics:
                continue

            affinities = [str(value).lower() for value in unit.get("resource_affinity", [])]
            matching_affinities = [value for value in affinities if value in normalized_styles]

            unit_payload = {
                "unit_id": unit["unit_id"],
                "version": unit.get("version", "2026-05-09.1"),
                "reason": "topic_match",
                "topic": unit.get("topic"),
                "resource_affinity": matching_affinities,
            }
            matched_units.append(unit_payload)
            for affinity in matching_affinities:
                affinity_buckets.setdefault(affinity, []).append(unit_payload)

        return RetrievalSnapshot(
            snapshot_id=f"snapshot_{uuid4().hex[:10]}",
            knowledge_version="2026-05-09.1",
            unit_count=len(matched_units),
            unit_ids=[str(unit["unit_id"]) for unit in matched_units],
            matched_units=matched_units,
            affinity_buckets=affinity_buckets,
        )


def ensure_snapshot_has_grounding(snapshot: RetrievalSnapshot) -> RetrievalSnapshot:
    if snapshot.unit_count <= 0 or not snapshot.unit_ids:
        raise RetrievalInsufficientGroundingError(
            "Retrieval snapshot did not contain enough grounded units to start planning."
        )
    return snapshot
