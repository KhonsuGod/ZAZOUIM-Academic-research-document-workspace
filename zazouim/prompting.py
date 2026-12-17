import json
from pathlib import Path

from .brainstorm import analyze
from .project import load_project
from .skills import resolve_skills


def build_prompt(project_path: Path, brainstorm_text: str, available_skills: list[str]) -> str:
    project = load_project(project_path)
    active = resolve_skills(project.skill_mode, brainstorm_text, available_skills, project.enabled_skills, project.disabled_skills)
    return f"""You are the Zazouim academic research agent.

PROJECT
- title: {project.title}
- workflow: {project.workflow}
- language: {project.language}
- active skills: {', '.join(active)}

NON-NEGOTIABLE RULES
- Never invent citations, DOI values, data, results, quotations, or sources.
- Treat brainstorming as unverified input.
- Mark unsupported claims as citation-needed.
- Preserve user meaning and technical terms.
- Produce a reviewable draft and validation report.

BRAINSTORM ANALYSIS
{json.dumps(analyze(brainstorm_text), indent=2, ensure_ascii=False)}

RAW BRAINSTORM
{brainstorm_text}

TASK
Prepare the next reviewable artifact for this workflow. Separate facts, assumptions,
open questions, and proposed text. Stop for human confirmation where required.
"""
