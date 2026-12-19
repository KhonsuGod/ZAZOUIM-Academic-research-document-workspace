"""Local SQLite persistence for project resume state and activity history."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def database_path(projects_dir: Path) -> Path:
    return projects_dir.parent / "zazouim.db"


def connect(projects_dir: Path) -> sqlite3.Connection:
    projects_dir.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path(projects_dir))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA foreign_keys=ON")
    initialize(connection)
    return connection


def initialize(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS projects (
            slug TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            workflow TEXT NOT NULL,
            path TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            last_opened_at TEXT,
            current_step TEXT NOT NULL DEFAULT 'setup',
            status TEXT NOT NULL DEFAULT 'active',
            last_action TEXT NOT NULL DEFAULT 'Project dibuat'
        );
        CREATE TABLE IF NOT EXISTS project_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_slug TEXT NOT NULL REFERENCES projects(slug) ON DELETE CASCADE,
            event_type TEXT NOT NULL,
            payload_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS project_checkpoints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_slug TEXT NOT NULL REFERENCES projects(slug) ON DELETE CASCADE,
            step TEXT NOT NULL,
            status TEXT NOT NULL,
            payload_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            username TEXT NOT NULL REFERENCES users(username) ON DELETE CASCADE,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_projects_recent ON projects(last_opened_at DESC, updated_at DESC);
        CREATE INDEX IF NOT EXISTS idx_events_project ON project_events(project_slug, created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_sessions_expiry ON sessions(expires_at);
        """
    )
    connection.commit()


def upsert_project(projects_dir: Path, project: Any, project_path: Path, *, event_type: str | None = None, payload: dict[str, Any] | None = None) -> None:
    now = utc_now()
    with connect(projects_dir) as connection:
        connection.execute(
            """
            INSERT INTO projects (slug, title, workflow, path, created_at, updated_at, current_step, status, last_action)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(slug) DO UPDATE SET
                title=excluded.title, workflow=excluded.workflow, path=excluded.path,
                updated_at=excluded.updated_at, current_step=excluded.current_step,
                status=excluded.status, last_action=excluded.last_action
            """,
            (
                project.slug,
                project.title,
                project.workflow,
                str(project_path),
                project.created_at,
                now,
                getattr(project, "current_step", "setup"),
                getattr(project, "status", "active"),
                getattr(project, "last_action", "Project dibuat"),
            ),
        )
        if event_type:
            connection.execute(
                "INSERT INTO project_events (project_slug, event_type, payload_json, created_at) VALUES (?, ?, ?, ?)",
                (project.slug, event_type, json.dumps(payload or {}, ensure_ascii=False), now),
            )


def mark_opened(projects_dir: Path, project_slug: str, *, step: str | None = None, action: str | None = None) -> None:
    now = utc_now()
    with connect(projects_dir) as connection:
        if step and action:
            connection.execute(
                "UPDATE projects SET last_opened_at=?, updated_at=?, current_step=?, last_action=? WHERE slug=?",
                (now, now, step, action, project_slug),
            )
        elif step:
            connection.execute(
                "UPDATE projects SET last_opened_at=?, updated_at=?, current_step=? WHERE slug=?",
                (now, now, step, project_slug),
            )
        elif action:
            connection.execute(
                "UPDATE projects SET last_opened_at=?, updated_at=?, last_action=? WHERE slug=?",
                (now, now, action, project_slug),
            )
        else:
            connection.execute(
                "UPDATE projects SET last_opened_at=?, updated_at=? WHERE slug=?",
                (now, now, project_slug),
            )
        connection.execute(
            "INSERT INTO project_events (project_slug, event_type, payload_json, created_at) VALUES (?, ?, ?, ?)",
            (project_slug, "opened", json.dumps({"step": step} if step else {}, ensure_ascii=False), now),
        )


def checkpoint(projects_dir: Path, project_slug: str, step: str, status: str, payload: dict[str, Any] | None = None) -> None:
    now = utc_now()
    detail = payload or {}
    with connect(projects_dir) as connection:
        connection.execute(
            "UPDATE projects SET updated_at=?, current_step=?, status=?, last_action=? WHERE slug=?",
            (now, step, status, detail.get("action", f"Checkpoint: {step}"), project_slug),
        )
        connection.execute(
            "INSERT INTO project_checkpoints (project_slug, step, status, payload_json, created_at) VALUES (?, ?, ?, ?, ?)",
            (project_slug, step, status, json.dumps(detail, ensure_ascii=False), now),
        )
        connection.execute(
            "INSERT INTO project_events (project_slug, event_type, payload_json, created_at) VALUES (?, ?, ?, ?)",
            (project_slug, "checkpoint", json.dumps({"step": step, "status": status, **detail}, ensure_ascii=False), now),
        )


def recent_projects(projects_dir: Path, limit: int = 6) -> list[dict[str, Any]]:
    with connect(projects_dir) as connection:
        rows = connection.execute(
            "SELECT slug, title, workflow, path, last_opened_at, current_step, status, last_action, updated_at FROM projects ORDER BY COALESCE(last_opened_at, updated_at) DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]

