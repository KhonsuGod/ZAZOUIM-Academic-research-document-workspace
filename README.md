# Zazouim Academic Workspace

![Zazouim Academic Workspace](assets/branding/cover-github.png)

Cross-platform academic research, writing, citation, and document-engineering workspace.

By Khonsu El Amun · An El Amun Family project.

Zazouim is a local application. You can run it from a terminal, open its GUI in a browser at `127.0.0.1`, or launch it from a Windows batch file. It exports prompts for Codex or another agent, and validates generated documents. AI providers are optional; project management and document checks do not require an API key.

The opening screen uses a locally bundled Lunar Sovereign animation. It is visual identity, not a loading screen. The application stays focused on collecting research material, choosing a workflow, and checking document output.

## Quick start

Windows:

```powershell
.\install.ps1
.\start-zazouim.ps1 gui
```

Linux/macOS:

```bash
bash ./install.sh
./start-zazouim.sh gui
```

From a Python environment:

```bash
python -m zazouim init --title "Judul penelitian" --workflow sempro
python -m zazouim gui
python -m zazouim tui
python -m zazouim skills list
```

`tui` membuka workspace terminal dengan ASCII banner, menu pembuatan proyek, pemeriksaan environment, dan daftar skill.

External skill repositories are tracked in `skills/sources.yaml`. Use `scripts/sync_skills.py` to clone them into the ignored `vendor/skills` directory after reviewing licenses. Zazouim does not silently execute third-party scripts.

## Skill modes

- `auto`: infer relevant skills from workflow and brainstorming.
- `all`: activate every registered skill.
- `manual`: activate only explicitly selected skills.
- `hybrid`: defaults plus workflow suggestions, with explicit user disables winning.

## Document conversion

```bash
zazouim convert input.docx --to pdf
zazouim validate input.pdf
```

On Windows, Word COM export can be preferred for DOCX when available; LibreOffice is the cross-platform fallback. Every export should be followed by validation.

## Project assets

- `assets/branding/cover-github.png` — repository cover.
- `assets/animation/zazouim-lunar-sovereign-preview.mp4` — animation preview.
- `zazouim/assets/zazouim-lunar-sovereign.html` — local animation component used by the GUI.
