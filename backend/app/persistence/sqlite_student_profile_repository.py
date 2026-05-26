from __future__ import annotations

from contextlib import closing
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.persistence.sqlite_utils import connect, ensure_schema, json_dumps, json_loads


UTC = timezone.utc


class SqliteStudentProfileRepository:
    def __init__(self, db_path: str | Path) -> None:
        self._db_path = Path(db_path)
        ensure_schema(self._db_path)

    def get(self, student_id: str) -> dict[str, Any] | None:
        with closing(connect(self._db_path)) as connection:
            row = connection.execute(
                """
                SELECT student_id, latest_profile_json, profile_history_json, created_at, updated_at
                FROM student_profiles
                WHERE student_id = ?
                """,
                (student_id,),
            ).fetchone()
        if row is None:
            return None

        return {
            "student_id": row["student_id"],
            "latest_profile": json_loads(row["latest_profile_json"], default={}),
            "profile_history": json_loads(row["profile_history_json"], default=[]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def upsert(
        self,
        *,
        student_id: str,
        learner_profile: dict[str, Any],
        source: str,
    ) -> dict[str, Any]:
        with closing(connect(self._db_path)) as connection:
            with connection:
                connection.execute("BEGIN IMMEDIATE")
                now = datetime.now(UTC).isoformat()
                row = connection.execute(
                    """
                    SELECT student_id, latest_profile_json, profile_history_json, created_at, updated_at
                    FROM student_profiles
                    WHERE student_id = ?
                    """,
                    (student_id,),
                ).fetchone()

                existing = None
                if row is not None:
                    existing = {
                        "student_id": row["student_id"],
                        "latest_profile": json_loads(row["latest_profile_json"], default={}),
                        "profile_history": json_loads(row["profile_history_json"], default=[]),
                        "created_at": row["created_at"],
                        "updated_at": row["updated_at"],
                    }

                changes = self._build_changes(
                    previous_profile=existing["latest_profile"] if existing is not None else None,
                    next_profile=learner_profile,
                )
                history_entry = {
                    "updated_at": now,
                    "source": source,
                    "changes": changes,
                    "profile": deepcopy(learner_profile),
                }
                stored = {
                    "student_id": student_id,
                    "latest_profile": deepcopy(learner_profile),
                    "profile_history": (
                        [history_entry]
                        if existing is None
                        else [*existing.get("profile_history", []), history_entry]
                    ),
                    "created_at": existing["created_at"] if existing is not None else now,
                    "updated_at": now,
                }

                connection.execute(
                    """
                    INSERT INTO student_profiles (
                        student_id,
                        latest_profile_json,
                        profile_history_json,
                        created_at,
                        updated_at
                    ) VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(student_id) DO UPDATE SET
                        latest_profile_json = excluded.latest_profile_json,
                        profile_history_json = excluded.profile_history_json,
                        created_at = excluded.created_at,
                        updated_at = excluded.updated_at
                    """,
                    (
                        stored["student_id"],
                        json_dumps(stored["latest_profile"]),
                        json_dumps(stored["profile_history"]),
                        stored["created_at"],
                        stored["updated_at"],
                    ),
                )

        return deepcopy(stored)

    def _build_changes(
        self,
        *,
        previous_profile: dict[str, Any] | None,
        next_profile: dict[str, Any],
    ) -> list[dict[str, Any]]:
        if previous_profile is None:
            return []

        changes: list[dict[str, Any]] = []
        for key, value in next_profile.items():
            if key == "last_updated_at":
                continue
            if not isinstance(value, dict) or "value" not in value:
                continue

            previous_value = previous_profile.get(key, {})
            previous_raw = previous_value.get("value") if isinstance(previous_value, dict) else None
            next_raw = value.get("value")
            if previous_raw == next_raw:
                continue

            changes.append(
                {
                    "field": key,
                    "previous_value": deepcopy(previous_raw),
                    "next_value": deepcopy(next_raw),
                }
            )

        return changes
