# Zazouim Academic Workspace

![Zazouim Academic Workspace](assets/branding/cover-github.png)

Cross-platform academic research, writing, citation, and document-engineering workspace.

By Khonsu El Amun · An El Amun Family project.

Zazouim is a local application. You can run it from a terminal, open its GUI in a browser at `127.0.0.1`, or launch it from a Windows batch file. It exports prompts for Codex or another agent, and validates generated documents. AI providers are optional; project management and document checks do not require an API key.

The opening screen uses a locally bundled Lunar Sovereign animation. It is visual identity, not a loading screen. The application stays focused on collecting research material, choosing a workflow, and checking document output.

Project state is stored locally in SQLite. Zazouim keeps recent projects, checkpoints, activity history, and the last working step so closing the GUI does not reset the project. Research files remain in the project folder; generated database files and secrets are ignored by Git.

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
python -m zazouim telegram
```

`tui` membuka workspace terminal dengan ASCII banner, menu pembuatan proyek, pemeriksaan environment, dan daftar skill.

## Akun lokal dan resume

Saat GUI dibuka, tombol `START` membawa pengguna ke layar `Masuk` atau `Daftar`. Akun hanya berlaku di komputer tersebut; password disimpan sebagai hash PBKDF2 dan sesi lokal bertahan 30 hari. Setelah masuk, project dan checkpoint disimpan di database SQLite lokal sehingga pekerjaan dapat dilanjutkan setelah GUI ditutup.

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

## Telegram owner control

The local Telegram adapter only reads the bot token from `ZAZOUIM_TELEGRAM_BOT_TOKEN` or a token file and never writes it to the repository. Set the owner Telegram ID before starting:

```powershell
.\start-zazouim-telegram.ps1 -AdminIds "YOUR_TELEGRAM_ID"
```

Send `/whoami` to the bot to see the numeric ID. The owner bot supports `/status`, `/projects`, `/project <slug>`, `/resume <slug>`, and `/doctor`. It uses long polling for local use; webhook deployment is reserved for the online version.

## Project assets

- `assets/branding/cover-github.png` — repository cover.
- `assets/animation/zazouim-lunar-sovereign-preview.mp4` — animation preview.
- `zazouim/assets/zazouim-lunar-sovereign.html` — local animation component used by the GUI.
