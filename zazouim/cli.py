import argparse
import json
import os
import shutil
import sys
from pathlib import Path

from .branding import print_banner
from .config import SKILLS_FILE, default_projects_dir
from .convert import convert_to_pdf
from .project import create_project
from .prompting import build_prompt
from .providers import run_provider
from .skills import DEFAULT_SKILLS, load_sources
from .validate import validate_pdf


def parser():
    p = argparse.ArgumentParser(prog="zazouim"); sub = p.add_subparsers(dest="command")
    init = sub.add_parser("init"); init.add_argument("--title", required=True); init.add_argument("--workflow", default="general"); init.add_argument("--projects-dir", type=Path, default=default_projects_dir())
    sub.add_parser("gui"); sub.add_parser("tui"); sub.add_parser("doctor"); sub.add_parser("telegram")
    skills = sub.add_parser("skills"); skills.add_argument("action", choices=["list", "activate-all", "reset"])
    prompt = sub.add_parser("prompt"); prompt.add_argument("project", type=Path); prompt.add_argument("--brainstorm", type=Path); prompt.add_argument("--output", type=Path)
    run = sub.add_parser("run"); run.add_argument("project", type=Path); run.add_argument("--brainstorm", type=Path); run.add_argument("--provider", choices=["codex", "openai-api", "gemini-api", "anthropic-api", "manual"], default="manual"); run.add_argument("--output", type=Path)
    conv = sub.add_parser("convert"); conv.add_argument("source", type=Path); conv.add_argument("--to", choices=["pdf"], default="pdf"); conv.add_argument("--outdir", type=Path)
    val = sub.add_parser("validate"); val.add_argument("pdf", type=Path); val.add_argument("--report", type=Path)
    return p

def main(argv=None):
    args = parser().parse_args(argv)
    if args.command == "init": print(create_project(args.projects_dir, args.title, args.workflow)); return
    if args.command == "skills":
        names = list(dict.fromkeys(DEFAULT_SKILLS + [s["name"] for s in load_sources(SKILLS_FILE)]))
        print("\n".join(names) if args.action == "list" else json.dumps({"mode": "all" if args.action == "activate-all" else "hybrid", "skills": names if args.action == "activate-all" else DEFAULT_SKILLS}, indent=2)); return
    if args.command == "prompt":
        text = args.brainstorm.read_text(encoding="utf-8") if args.brainstorm else sys.stdin.read(); names = list(dict.fromkeys(DEFAULT_SKILLS + [s["name"] for s in load_sources(SKILLS_FILE)])); result = build_prompt(args.project, text, names)
        if args.output: args.output.write_text(result, encoding="utf-8")
        else: print(result)
        return
    if args.command == "run":
        text = args.brainstorm.read_text(encoding="utf-8") if args.brainstorm else (args.project / "brainstorm" / "raw.txt").read_text(encoding="utf-8")
        names = list(dict.fromkeys(DEFAULT_SKILLS + [s["name"] for s in load_sources(SKILLS_FILE)]))
        prompt_text = build_prompt(args.project, text, names)
        output = args.output or args.project / "output" / "agent-response.md"
        ok, detail = run_provider(args.provider, prompt_text, args.project, output)
        if not ok and args.provider == "manual": print(prompt_text)
        else: print(detail)
        raise SystemExit(0 if ok or args.provider == "manual" else 1)
    if args.command == "convert":
        ok, detail = convert_to_pdf(args.source, args.outdir or args.source.parent / "output"); print(detail); raise SystemExit(0 if ok else 1)
    if args.command == "validate":
        result = validate_pdf(args.pdf, args.report); print(json.dumps(result, indent=2)); raise SystemExit(0 if result["status"] == "PASS" else 1)
    if args.command == "doctor":
        if os.name == "nt":
            try:
                import winreg
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
                    user_path, _ = winreg.QueryValueEx(key, "Path")
                os.environ["PATH"] = user_path + os.pathsep + os.environ.get("PATH", "")
            except OSError:
                pass
        for name in ("python", "pandoc", "soffice", "pdflatex", "xelatex", "lualatex", "latexmk", "bibtex", "biber", "typst", "pdftoppm", "pdftotext", "pdfinfo", "dot", "codex"): print(f"{name}: {'PASS' if shutil.which(name) else 'NOT FOUND'}")
        return
    if args.command == "telegram":
        from .telegram_bot import run
        run()
        return
    if args.command == "tui":
        from .terminal import run_tui
        run_tui()
        return
    print_banner()
    from .gui import serve
    serve()
