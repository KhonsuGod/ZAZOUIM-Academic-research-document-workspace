from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path


def available_providers() -> dict[str, bool]:
    return {
        "codex": shutil.which("codex") is not None,
        "openai-api": bool(os.environ.get("OPENAI_API_KEY")),
        "gemini-api": bool(os.environ.get("GEMINI_API_KEY")),
        "anthropic-api": bool(os.environ.get("ANTHROPIC_API_KEY")),
        "manual": True,
    }


def run_codex(prompt: str, project_dir: Path, output_file: Path) -> tuple[bool, str]:
    if not shutil.which("codex"):
        return False, "Codex CLI not found. Export the prompt or install/login to Codex first."
    output_file.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        ["codex", "exec", "--cd", str(project_dir), "--sandbox", "read-only", "--output-last-message", str(output_file), "-"],
        input=prompt,
        text=True,
        capture_output=True,
        check=False,
    )
    return result.returncode == 0 and output_file.exists(), result.stderr or result.stdout


def run_provider(provider: str, prompt: str, project_dir: Path, output_file: Path) -> tuple[bool, str]:
    if provider == "codex":
        return run_codex(prompt, project_dir, output_file)
    if provider == "manual":
        return False, "Manual mode selected: prompt is ready for copy/paste."
    return False, f"Provider adapter '{provider}' is not configured yet. Use manual prompt export or Codex CLI."
