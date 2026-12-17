import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS_FILE = ROOT / "skills" / "sources.yaml"

def default_projects_dir() -> Path:
    return Path(os.environ.get("ZAZOUIM_HOME", Path.home() / ".zazouim")) / "projects"
