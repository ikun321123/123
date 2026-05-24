from __future__ import annotations

from contextlib import closing
from copy import deepcopy
from pathlib import Path
from typing import Any, Mapping

from app.domain.models import RetrievalSnapshot
from app.persistence.sqlite_utils import connect, ensure_schema, json_dumps, json_loads


class SqliteRetrievalSnapshotRepository:
    def __init__(self, db_path: str | Path) -> None:
        self._db_path = Path(db_path)
        ensure_schema(self._db_path)

    def save(self, snapshot: RetrievalSnapshot | Mapping[str, Any]) -> RetrievalSnapshot:
        model = self._coerce_snapshot(snapshot)
        with closing(connect(self._db_path)) as connection:
            with connection:
                connection.execute(
                    """
                    INSERT OR REPLACE INTO retrieval_snapshots (
                        snapshot_id,
                        knowledge_version,
                        unit_count,
                        unit_ids_json,
                        matched_units_json,
                        affinity_buckets_json
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        model.snapshot_id,
                        model.knowledge_version,
                        model.unit_count,
                        json_dumps(model.unit_ids),
                        json_dumps(model.matched_units),
                        json_dumps(model.affinity_buckets),
                    ),
                )
        return RetrievalSnapshot.from_mapping(model.to_dict())

    def get(self, snapshot_id: str) -> RetrievalSnapshot | None:
        with closing(connect(self._db_path)) as connection:
            row = connection.execute(
                """
                SELECT
                    snapshot_id,
                    knowledge_version,
                    unit_count,
                    unit_ids_json,
                    matched_units_json,
                    affinity_buckets_json
                FROM retrieval_snapshots
                WHERE snapshot_id = ?
                """,
                (snapshot_id,),
            ).fetchone()
        return None if row is None else self._row_to_snapshot(row)

    @staticmethod
    def _coerce_snapshot(snapshot: RetrievalSnapshot | Mapping[str, Any]) -> RetrievalSnapshot:
        if isinstance(snapshot, RetrievalSnapshot):
            return RetrievalSnapshot.from_mapping(snapshot.to_dict())
        return RetrievalSnapshot.from_mapping(deepcopy(dict(snapshot)))

    @staticmethod
    def _row_to_snapshot(row: Any) -> RetrievalSnapshot:
        return RetrievalSnapshot.from_mapping(
            {
                "snapshot_id": row["snapshot_id"],
                "knowledge_version": row["knowledge_version"],
                "unit_count": row["unit_count"],
                "unit_ids": json_loads(row["unit_ids_json"], default=[]),
                "matched_units": json_loads(row["matched_units_json"], default=[]),
                "affinity_buckets": json_loads(row["affinity_buckets_json"], default={}),
            }
        )
