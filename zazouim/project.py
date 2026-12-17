from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path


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
    return path

def load_project(path: Path) -> Project:
    data = json.loads((path / "project.json").read_text(encoding="utf-8"))
    data.setdefault("provider", "manual")
    data.setdefault("enabled_skills", [])
    data.setdefault("disabled_skills", [])
    return Project(**data)
