from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any


def _configure_connection(connection: sqlite3.Connection) -> sqlite3.Connection:
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA busy_timeout=5000")
    return connection


def connect(db_path: Path) -> sqlite3.Connection:
    resolved = Path(db_path)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    return _configure_connection(sqlite3.connect(str(resolved)))


def json_dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def json_loads(value: str | None, *, default: Any) -> Any:
    if value is None:
        return default
    return json.loads(value)


def ensure_schema(db_path: Path) -> None:
    with closing(connect(db_path)) as connection:
        with connection:
            connection.executescript(
                """
            CREATE TABLE IF NOT EXISTS runs (
                run_id TEXT PRIMARY KEY,
                student_id TEXT NULL,
                status TEXT NOT NULL,
                current_stage TEXT NULL,
                cancel_state TEXT NULL,
                generation_revision INTEGER NOT NULL DEFAULT 0,
                idempotency_key TEXT NULL UNIQUE,
                created_at TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT '',
                run_deadline_at TEXT NULL,
                learner_profile_json TEXT NOT NULL DEFAULT '{}',
                learning_path_json TEXT NOT NULL DEFAULT '{}',
                cards_by_stage_json TEXT NOT NULL DEFAULT '{}',
                stage_slots_json TEXT NOT NULL DEFAULT '{}',
                sidebar_summary_json TEXT NOT NULL DEFAULT '{}',
                tutor_state_json TEXT NOT NULL DEFAULT '{}',
                failure_json TEXT NULL,
                retrieval_snapshot_summary_json TEXT NULL,
                assessment_summary_json TEXT NULL,
                timeouts_json TEXT NOT NULL DEFAULT '{}'
            );

            CREATE TABLE IF NOT EXISTS run_events (
                event_id TEXT PRIMARY KEY,
                run_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                stage TEXT NULL,
                payload_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS queue_tasks (
                task_id TEXT PRIMARY KEY,
                run_id TEXT NOT NULL,
                task_type TEXT NOT NULL,
                stage_id TEXT NOT NULL,
                target_card_type TEXT NULL,
                generation_revision INTEGER NOT NULL,
                snapshot_id TEXT NULL,
                status TEXT NOT NULL,
                attempt INTEGER NOT NULL DEFAULT 0,
                max_attempts INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT '',
                depends_on_json TEXT NOT NULL DEFAULT '[]',
                payload_json TEXT NOT NULL DEFAULT '{}',
                result_json TEXT NULL,
                error_json TEXT NULL,
                dedupe_key TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS retrieval_snapshots (
                snapshot_id TEXT PRIMARY KEY,
                knowledge_version TEXT NOT NULL,
                unit_count INTEGER NOT NULL,
                unit_ids_json TEXT NOT NULL DEFAULT '[]',
                matched_units_json TEXT NOT NULL DEFAULT '[]',
                affinity_buckets_json TEXT NOT NULL DEFAULT '{}'
            );

            CREATE TABLE IF NOT EXISTS learning_events (
                event_id TEXT PRIMARY KEY,
                run_id TEXT NOT NULL,
                student_id TEXT NULL,
                event_type TEXT NOT NULL,
                card_id TEXT NULL,
                stage_id TEXT NULL,
                created_at TEXT NOT NULL DEFAULT '',
                payload_json TEXT NOT NULL DEFAULT '{}'
            );

            CREATE TABLE IF NOT EXISTS student_profiles (
                student_id TEXT PRIMARY KEY,
                latest_profile_json TEXT NOT NULL DEFAULT '{}',
                profile_history_json TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT ''
            );

            CREATE INDEX IF NOT EXISTS idx_runs_status_updated_at
                ON runs(status, updated_at DESC);
            CREATE INDEX IF NOT EXISTS idx_runs_updated_at
                ON runs(updated_at DESC);
            CREATE INDEX IF NOT EXISTS idx_run_events_run_created
                ON run_events(run_id, created_at, event_id);
            CREATE INDEX IF NOT EXISTS idx_queue_tasks_run_id
                ON queue_tasks(run_id);
            CREATE INDEX IF NOT EXISTS idx_queue_tasks_status_created
                ON queue_tasks(status, created_at, task_id);
            CREATE INDEX IF NOT EXISTS idx_learning_events_run_type_created
                ON learning_events(run_id, event_type, created_at);
            CREATE INDEX IF NOT EXISTS idx_student_profiles_updated_at
                ON student_profiles(updated_at DESC);
                """
            )
