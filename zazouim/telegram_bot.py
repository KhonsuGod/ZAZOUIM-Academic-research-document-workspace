"""Small, dependency-free Telegram control bot for the local Zazouim workspace."""

from __future__ import annotations

import json
import os
import re
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .config import default_projects_dir
from .database import recent_projects
from .project import open_project
from .providers import available_providers

TOKEN_PATTERN = re.compile(r"\b\d{8,12}:[A-Za-z0-9_-]{30,}\b")


def load_token() -> str:
    direct = os.environ.get("ZAZOUIM_TELEGRAM_BOT_TOKEN", "").strip()
    if direct:
        return direct
    configured = os.environ.get("ZAZOUIM_TELEGRAM_BOT_TOKEN_FILE", "").strip()
    candidates = [Path(configured)] if configured else []
    candidates.extend((Path.home() / "Downloads" / "zazouim-bot.txt", Path.home() / ".zazouim" / "zazouim-bot.txt"))
    for candidate in candidates:
        try:
            match = TOKEN_PATTERN.search(candidate.read_text(encoding="utf-8"))
        except (OSError, UnicodeError):
            continue
        if match:
            return match.group(0)
    raise RuntimeError("Telegram token tidak ditemukan. Set ZAZOUIM_TELEGRAM_BOT_TOKEN atau ZAZOUIM_TELEGRAM_BOT_TOKEN_FILE.")


def admin_ids() -> set[int]:
    raw = os.environ.get("ZAZOUIM_TELEGRAM_ADMIN_IDS", "")
    result: set[int] = set()
    for value in raw.split(","):
        try:
            if value.strip():
                result.add(int(value.strip()))
        except ValueError:
            continue
    return result


class TelegramAPI:
    def __init__(self, token: str):
        self.base = f"https://api.telegram.org/bot{token}/"

    def call(self, method: str, payload: dict | None = None) -> dict:
        body = json.dumps(payload or {}).encode("utf-8")
        request = urllib.request.Request(
            self.base + method,
            data=body,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=70) as response:
            result = json.loads(response.read().decode("utf-8"))
        if not result.get("ok"):
            raise RuntimeError(result.get("description", f"Telegram API error: {method}"))
        return result

    def send(self, chat_id: int, text: str) -> None:
        for start in range(0, len(text), 3800):
            self.call("sendMessage", {"chat_id": chat_id, "text": text[start : start + 3800]})


def project_path(slug: str) -> Path | None:
    base = default_projects_dir().resolve()
    candidate = (base / slug).resolve()
    if candidate.parent != base or not (candidate / "project.json").exists():
        return None
    return candidate


def project_list() -> str:
    rows = recent_projects(default_projects_dir(), limit=10)
    if not rows:
        return "Belum ada project lokal. Buat project lewat GUI dulu."
    lines = ["Project Zazouim:"]
    for index, row in enumerate(rows, 1):
        lines.append(f"{index}. {row['title']}\n   {row['slug']} · {row['current_step']} · {row['status']}\n   {row['last_action']}")
    return "\n".join(lines)


def project_detail(slug: str) -> str:
    path = project_path(slug)
    if not path:
        return "Project tidak ditemukan. Pakai /projects untuk melihat slug yang tersedia."
    rows = [row for row in recent_projects(default_projects_dir(), limit=100) if row["slug"] == slug]
    if not rows:
        return "Metadata project belum tersedia di database lokal."
    row = rows[0]
    return (
        f"{row['title']}\n\n"
        f"Workflow: {row['workflow']}\n"
        f"Step: {row['current_step']}\n"
        f"Status: {row['status']}\n"
        f"Terakhir: {row['last_action']}\n"
        f"Path: {row['path']}"
    )


def help_text(is_admin: bool) -> str:
    common = "/whoami\n/help"
    if not is_admin:
        return f"Bot Zazouim aktif.\n\nID Telegram kamu: gunakan /whoami\n\n{common}"
    return (
        "Zazouim owner control\n\n"
        "/status — ringkasan project\n"
        "/projects — daftar project\n"
        "/project <slug> — detail project\n"
        "/resume <slug> — tandai project dibuka\n"
        "/doctor — cek provider lokal\n"
        "/whoami — lihat Telegram ID\n"
        "/help"
    )


def handle_update(api: TelegramAPI, update: dict, allowed: set[int]) -> None:
    message = update.get("message") or {}
    chat = message.get("chat") or {}
    user = message.get("from") or {}
    text = (message.get("text") or "").strip()
    if not text or chat.get("type") != "private":
        return
    chat_id = int(chat["id"])
    is_admin = chat_id in allowed
    command, _, argument = text.partition(" ")
    command = command.split("@", 1)[0].lower()
    if command == "/whoami":
        api.send(chat_id, f"Telegram ID kamu: {chat_id}\nUsername: @{user.get('username', '-')}")
        return
    if command in {"/start", "/help"}:
        api.send(chat_id, help_text(is_admin))
        return
    if not is_admin:
        api.send(chat_id, "Akses owner belum aktif untuk akun ini. Kirim /whoami ke owner untuk didaftarkan.")
        return
    if command in {"/status", "/projects"}:
        api.send(chat_id, project_list())
    elif command == "/project":
        api.send(chat_id, project_detail(argument.strip()))
    elif command == "/resume":
        path = project_path(argument.strip())
        if not path:
            api.send(chat_id, "Project tidak ditemukan.")
            return
        project = open_project(default_projects_dir(), path)
        api.send(chat_id, f"Project dibuka: {project.title}\nStep: {project.current_step}\nStatus: {project.status}")
    elif command == "/doctor":
        providers = available_providers()
        lines = ["Zazouim doctor"] + [f"{name}: {'PASS' if ready else 'NOT READY'}" for name, ready in providers.items()]
        lines.append(f"python: {'PASS' if shutil.which('python') else 'NOT FOUND'}")
        api.send(chat_id, "\n".join(lines))
    else:
        api.send(chat_id, "Command belum tersedia. Pakai /help.")


def run() -> None:
    api = TelegramAPI(load_token())
    allowed = admin_ids()
    api.call("deleteWebhook", {"drop_pending_updates": False})
    offset = 0
    print("Zazouim Telegram bot aktif. Token tidak ditampilkan.")
    while True:
        try:
            result = api.call("getUpdates", {"offset": offset, "timeout": 50, "allowed_updates": ["message"]})
            for update in result.get("result", []):
                offset = max(offset, int(update["update_id"]) + 1)
                try:
                    handle_update(api, update, allowed)
                except (KeyError, RuntimeError, ValueError) as error:
                    message = update.get("message") or {}
                    if message.get("chat", {}).get("id"):
                        api.send(int(message["chat"]["id"]), f"Zazouim gagal memproses command: {error}")
        except (TimeoutError, urllib.error.URLError, RuntimeError) as error:
            print(f"Telegram polling error: {error}")
            time.sleep(5)

