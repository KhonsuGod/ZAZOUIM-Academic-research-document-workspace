"""Local account and session helpers for the Zazouim GUI."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .database import connect, utc_now

USERNAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_.-]{2,31}$")
PBKDF2_ITERATIONS = 240_000
SESSION_DAYS = 30


def normalize_username(value: str) -> str:
    return value.strip().lower()


def _password_hash(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def _password_matches(password: str, encoded: str) -> bool:
    try:
        algorithm, iterations, salt_hex, digest_hex = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        expected = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
        )
        return hmac.compare_digest(expected.hex(), digest_hex)
    except (TypeError, ValueError):
        return False


def register_user(projects_dir: Path, username: str, password: str) -> str:
    username = normalize_username(username)
    if not USERNAME_PATTERN.fullmatch(username):
        raise ValueError("Nama pengguna 3–32 karakter: huruf kecil, angka, titik, garis, atau underscore.")
    if len(password) < 8:
        raise ValueError("Password minimal 8 karakter.")
    now = utc_now()
    try:
        with connect(projects_dir) as connection:
            connection.execute(
                "INSERT INTO users (username, password_hash, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (username, _password_hash(password), now, now),
            )
    except Exception as error:
        if "UNIQUE" in str(error).upper() or "PRIMARY KEY" in str(error).upper():
            raise ValueError("Nama pengguna sudah dipakai di komputer ini.") from error
        raise
    return username


def authenticate_user(projects_dir: Path, username: str, password: str) -> str | None:
    username = normalize_username(username)
    with connect(projects_dir) as connection:
        row = connection.execute("SELECT password_hash FROM users WHERE username=?", (username,)).fetchone()
    if row and _password_matches(password, row["password_hash"]):
        return username
    return None


def create_session(projects_dir: Path, username: str) -> str:
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    expires = now + timedelta(days=SESSION_DAYS)
    with connect(projects_dir) as connection:
        connection.execute(
            "INSERT INTO sessions (token, username, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (token, username, now.isoformat(), expires.isoformat()),
        )
    return token


def session_user(projects_dir: Path, token: str | None) -> str | None:
    if not token:
        return None
    with connect(projects_dir) as connection:
        row = connection.execute(
            "SELECT username, expires_at FROM sessions WHERE token=?", (token,)
        ).fetchone()
    if not row:
        return None
    if row["expires_at"] <= utc_now():
        delete_session(projects_dir, token)
        return None
    return str(row["username"])


def delete_session(projects_dir: Path, token: str | None) -> None:
    if not token:
        return
    with connect(projects_dir) as connection:
        connection.execute("DELETE FROM sessions WHERE token=?", (token,))
