from __future__ import annotations

import os
import shutil

from .branding import BANNER
from .config import SKILLS_FILE, default_projects_dir
from .project import create_project
from .skills import DEFAULT_SKILLS, load_sources

RESET = "\033[0m"
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
DIM = "\033[2m"


def color(text: str, code: str) -> str:
    return text if os.environ.get("NO_COLOR") else f"{code}{text}{RESET}"


def line(char="-", width=72) -> str:
    return char * width


def panel(title: str, rows: list[tuple[str, str]]) -> None:
    print(color(f"+{line('-')}+", CYAN))
    print(color(f"| {title:<70} |", CYAN))
    print(color(f"+{line('-')}+", CYAN))
    for key, value in rows:
        text = f"{key:<18} {value}"[:70]
        print(color(f"| {text:<70} |", CYAN))
    print(color(f"+{line('-')}+", CYAN))


def doctor_panel() -> None:
    if os.name == "nt":
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
                user_path, _ = winreg.QueryValueEx(key, "Path")
            current = [item for item in os.environ.get("PATH", "").split(os.pathsep) if item]
            os.environ["PATH"] = os.pathsep.join(dict.fromkeys(user_path.split(os.pathsep) + current))
        except OSError:
            pass
    names = ("python", "pandoc", "soffice", "pdflatex", "xelatex", "lualatex", "latexmk", "bibtex", "biber", "typst", "pdftoppm", "pdftotext", "pdfinfo", "dot", "codex")
    rows = []
    for name in names:
        ok = shutil.which(name) is not None
        rows.append((name, color("PASS", GREEN) if ok else color("NOT FOUND", RED)))
    panel("ZAZOUIM DOCTOR", rows)


def run_tui() -> None:
    print(BANNER)
    print(color("Terminal workspace untuk penelitian akademik", DIM))
    print()
    while True:
        print(color("[1] Buat proyek   [2] Cek environment   [3] Daftar skill   [4] Keluar", CYAN))
        choice = input("zazouim> ").strip()
        if choice == "1":
            title = input("Judul penelitian: ").strip() or "Research project"
            workflow = input("Workflow [sempro/proposal/chapter-1/chapter-2/chapter-3/journal]: ").strip() or "general"
            path = create_project(default_projects_dir(), title, workflow)
            print(color(f"\nProject dibuat: {path}", GREEN))
            print("Tempel brainstorming sekarang. Akhiri dengan baris kosong:")
            lines = []
            while True:
                value = input()
                if not value: break
                lines.append(value)
            raw = "\n".join(lines)
            (path / "brainstorm" / "raw.txt").write_text(raw, encoding="utf-8")
            panel("PROJECT READY", [("path", str(path)), ("workflow", workflow), ("next", "zazouim prompt <project>"), ("provider", "Codex CLI or manual export")])
        elif choice == "2":
            doctor_panel()
        elif choice == "3":
            names = list(dict.fromkeys(DEFAULT_SKILLS + [item["name"] for item in load_sources(SKILLS_FILE)]))
            panel("SKILL REGISTRY", [("count", str(len(names))), ("defaults", ", ".join(DEFAULT_SKILLS))])
            print("\n".join(f"  {index:02d}. {name}" for index, name in enumerate(names, 1)))
        elif choice == "4" or choice.lower() in {"q", "quit", "exit"}:
            print("Sampai jumpa.")
            return
        else:
            print(color("Pilih 1, 2, 3, atau 4.", YELLOW))
