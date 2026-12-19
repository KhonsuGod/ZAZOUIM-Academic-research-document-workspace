from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .database import checkpoint, mark_opened, upsert_project


@dataclass
class Project:
    slug: str
    title: str
    workflow: str = "general"
    language: str = "id"
    skill_mode: str = "hybrid"
    provider: str = "manual"
    enabled_skills: list[str] = field(default_factory=list)
    disabled_skills: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    current_step: str = "setup"
    status: str = "active"
    last_action: str = "Project dibuat"

def slugify(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value.lower()).strip("-")
    return value or "research-project"

def create_project(base: Path, title: str, workflow: str = "general") -> Path:
    path = base / slugify(title)
    for name in ("brainstorm", "sources", "guidelines", "chapters", "prompts", "output", "reports"):
        (path / name).mkdir(parents=True, exist_ok=True)
    project = Project(slug=path.name, title=title, workflow=workflow)
    (path / "project.json").write_text(json.dumps(asdict(project), indent=2, ensure_ascii=False), encoding="utf-8")
    (path / "brainstorm" / "raw.txt").write_text("", encoding="utf-8")
    upsert_project(base, project, path, event_type="created", payload={"workflow": workflow})
    return path

def load_project(path: Path) -> Project:
    data = json.loads((path / "project.json").read_text(encoding="utf-8"))
    data.setdefault("provider", "manual")
    data.setdefault("enabled_skills", [])
    data.setdefault("disabled_skills", [])
    data.setdefault("current_step", "setup")
    data.setdefault("status", "active")
    data.setdefault("last_action", "Project dibuat")
    return Project(**data)


def open_project(projects_dir: Path, path: Path) -> Project:
    project = load_project(path)
    mark_opened(projects_dir, project.slug, step=project.current_step)
    return project


def save_checkpoint(projects_dir: Path, path: Path, step: str, status: str, action: str, **payload: object) -> Project:
    project = load_project(path)
    project.current_step = step
    project.status = status
    project.last_action = action
    project_path = path / "project.json"
    project_path.write_text(json.dumps(asdict(project), indent=2, ensure_ascii=False), encoding="utf-8")
    checkpoint(projects_dir, project.slug, step, status, {"action": action, **payload})
    return project
