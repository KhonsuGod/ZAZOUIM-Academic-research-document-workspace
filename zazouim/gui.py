from __future__ import annotations

import cgi
import html
import json
import re
import threading
import webbrowser
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .auth import (
    authenticate_user,
    create_session,
    delete_session,
    register_user,
    session_user,
)
from .brainstorm import analyze
from .config import SKILLS_FILE, default_projects_dir
from .database import recent_projects
from .project import (
    Project,
    create_project,
    load_project,
    open_project,
    save_checkpoint,
)
from .providers import available_providers
from .skills import DEFAULT_SKILLS, load_sources

LUNAR_ASSET = Path(__file__).resolve().parent / "assets" / "zazouim-lunar-sovereign.html"


def lunar_fragment() -> str:
    """Load the user-provided animation without importing its preview shell."""
    try:
        source = LUNAR_ASSET.read_text(encoding="utf-8")
        element = re.search(r"<zazouim-lunar-sovereign\b.*?</zazouim-lunar-sovereign>", source, re.DOTALL)
        script = re.search(r"<script>\s*\(\(\) =>.*?</script>", source, re.DOTALL)
        if element and script:
            return element.group(0) + script.group(0)
    except (OSError, UnicodeError):
        pass
    return '<div class="lunar-fallback" role="img" aria-label="Animasi Lunar Sovereign tidak tersedia"><span></span></div>'


def skill_catalog() -> list[str]:
    return list(dict.fromkeys(DEFAULT_SKILLS + [item["name"] for item in load_sources(SKILLS_FILE)]))


def skill_boxes(skills: list[str]) -> str:
    return "".join(
        f'<label class="skill"><input type="checkbox" name="skill" value="{html.escape(skill)}" checked>'
        f'<span>{html.escape(skill)}</span><span class="hint">aturan tersedia</span></label>'
        for skill in skills
    )


def provider_options() -> str:
    return "".join(
        f'<option value="{html.escape(name)}" {"" if ready else "disabled"}>'
        f'{html.escape(name)}{" / siap" if ready else " / belum disiapkan"}</option>'
        for name, ready in available_providers().items()
    )


def resume_cards() -> str:
    projects = recent_projects(default_projects_dir())
    if not projects:
        return ""
    cards = "".join(
        f'''<article class="resume-item">
          <div><h3>{html.escape(item["title"])}</h3><p>{html.escape(item["workflow"])} · {html.escape(item["current_step"])} · {html.escape(item["last_action"])}</p></div>
          <form method="post" action="/run"><input type="hidden" name="action" value="resume"><input type="hidden" name="project_slug" value="{html.escape(item["slug"])}"><button class="resume-open" type="submit">Lanjutkan</button></form>
        </article>'''
        for item in projects
    )
    return f'<section class="resume-panel"><div class="panel-index">Project terakhir</div><h2>Lanjutkan pekerjaan</h2><div class="resume-list">{cards}</div></section>'


def page(
    message: str = "",
    screen: str = "welcome",
    resumed_project: Project | None = None,
    resumed_path: Path | None = None,
    username: str | None = None,
) -> str:
    skills = skill_catalog()
    resumes = resume_cards() if username else ""
    resume_title = html.escape(resumed_project.title) if resumed_project else ""
    resume_workflow = resumed_project.workflow if resumed_project else "general"
    workflow_values = ("sempro", "proposal", "chapter-1", "chapter-2", "chapter-3", "journal", "general")
    workflow_options = "".join(
        f'<option {"selected" if value == resume_workflow else ""}>{value}</option>' for value in workflow_values
    )
    resume_brainstorm = ""
    if resumed_path:
        try:
            resume_brainstorm = html.escape((resumed_path / "brainstorm" / "raw.txt").read_text(encoding="utf-8"))
        except OSError:
            resume_brainstorm = ""
    form_action = "update" if resumed_project else "create"
    submit_label = "Simpan checkpoint" if resumed_project else "Buat proyek"
    welcome_hidden = " hidden" if screen in {"auth", "workspace"} else ""
    auth_hidden = "" if screen == "auth" else " hidden"
    workspace_hidden = "" if screen == "workspace" and username else " hidden"
    account_label = html.escape(username) if username else "belum masuk"
    return f'''<!doctype html>
<html lang="id">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#0b0d0f">
  <meta name="description" content="Ruang kerja lokal untuk menata bahan penelitian dan dokumen akademik.">
  <title>Zazouim / Academic Workspace</title>
  <style>
    /* Hallmark v2.0.0 | custom editorial research desk | one job per screen */
    /* Critique: paper and ink carry the interface; motion marks entry, not decoration. */
    :root {{
      --paper: #0b0d0f;
      --paper-deep: #171b1e;
      --ink: #f4f0e6;
      --muted: #a8aaa5;
      --line: #3a3f42;
      --accent: #d98a4a;
      --accent-dark: #f0a260;
      --signal: #d8e879;
      --white: #f8f5ed;
      --panel: #15191c;
      --field: #0d1012;
      --code: #050607;
      --lunar-night: #090b0d;
      --lunar-paper: #f5f0e4;
      --lunar-silver: #c8c5bd;
      --lunar-shadow: #535860;
      --lunar-line: #657078;
      --mono: "Cascadia Mono", "SFMono-Regular", Consolas, monospace;
      --serif: Georgia, "Times New Roman", serif;
      --sans: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }}
    * {{ box-sizing: border-box; }}
    html {{ overflow-x: clip; background: var(--paper); }}
    body {{ overflow-x: clip; margin: 0; color: var(--ink); background: var(--paper); font-family: var(--sans); }}
    button, input, textarea, select {{ font: inherit; }}
    button {{ cursor: pointer; }}
    button:active {{ transform: translateY(1px); }}
    button:disabled {{ cursor: not-allowed; opacity: .45; }}
    [hidden] {{ display: none !important; }}
    :focus-visible {{ outline: 3px solid var(--signal); outline-offset: 4px; }}
    .shell {{ width: min(1240px, calc(100% - 48px)); margin: 0 auto; }}
    .topline {{ display: flex; justify-content: space-between; align-items: center; padding: 24px 0; border-bottom: 1px solid var(--line); font-size: 12px; }}
    .wordmark {{ font-weight: 800; letter-spacing: .18em; }}
    .edition {{ color: var(--muted); }}
    .welcome {{ min-height: 100vh; position: relative; overflow: clip; background: var(--paper); }}
    .welcome-stage {{ position: relative; display: grid; place-items: center; min-height: 100vh; padding: 0; }}
    h1, h2, h3, p {{ margin-top: 0; }}
    h1, h2, h3 {{ text-wrap: balance; }}
    .lunar-wrap {{ position: relative; width: min(72vw, 720px); aspect-ratio: 1; margin: 0 auto; overflow: visible; }}
    zazouim-lunar-sovereign {{ position: absolute; inset: 0; display: block; overflow: hidden; isolation: isolate; background: var(--lunar-night); contain: layout paint; box-shadow: 0 0 0 1px var(--lunar-line); }}
    zazouim-lunar-sovereign .zls-layer {{ position: absolute; display: block; height: auto; max-width: none; pointer-events: none; user-select: none; -webkit-user-drag: none; }}
    zazouim-lunar-sovereign .zls-moon {{ left: 3.4%; top: 5.4%; width: 72%; }}
    zazouim-lunar-sovereign .zls-queen {{ left: 35.7%; top: 5.9%; width: 61.1%; }}
    zazouim-lunar-sovereign canvas {{ position: absolute; inset: 0; display: block; width: 100%; height: 100%; pointer-events: none; opacity: 0; }}
    zazouim-lunar-sovereign[data-renderer="webgl"] canvas {{ opacity: 1; }}
    zazouim-lunar-sovereign[data-renderer="webgl"] .zls-layer {{ visibility: hidden; }}
    zazouim-lunar-sovereign[data-renderer="warming"] .zls-queen {{ opacity: .03; }}
    .lunar-fallback {{ position: absolute; inset: 0; background: var(--lunar-night); }}
    .lunar-fallback span {{ position: absolute; width: 46%; aspect-ratio: 1; left: 12%; top: 14%; border-radius: 50%; background: var(--lunar-silver); box-shadow: 0 0 0 18px var(--lunar-shadow); }}
    .start-center {{ position: absolute; z-index: 4; inset: 0; display: grid; place-items: center; }}
    .start {{ display: inline-flex; align-items: center; justify-content: center; min-width: 142px; border: 1px solid var(--lunar-paper); border-radius: 999px; padding: 16px 24px; color: var(--lunar-night); background: var(--lunar-paper); font-weight: 800; letter-spacing: .08em; transition: transform 160ms ease-out, background 160ms ease-out, color 160ms ease-out; }}
    .start:hover {{ transform: translateY(-3px); color: var(--code); background: var(--lunar-paper); }}
    .start:focus-visible {{ outline-color: var(--signal); }}
    .auth {{ min-height: 100vh; padding: 28px 0 64px; background: var(--paper); }}
    .auth-topline {{ display: flex; justify-content: space-between; align-items: center; padding: 0 0 22px; border-bottom: 1px solid var(--line); font-size: 12px; }}
    .auth-layout {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(340px, 420px); gap: clamp(56px, 10vw, 160px); align-items: center; min-height: calc(100vh - 150px); }}
    .auth-intro {{ max-width: 600px; }}
    .auth-intro h1 {{ max-width: 9ch; margin: 0 0 24px; font: 500 clamp(52px, 7vw, 104px)/.88 var(--serif); letter-spacing: -.07em; overflow-wrap: break-word; }}
    .auth-intro p {{ max-width: 38ch; margin: 0; color: var(--muted); font-size: 17px; line-height: 1.6; }}
    .auth-trace {{ display: grid; gap: 10px; margin-top: 52px; border-top: 1px solid var(--line); padding-top: 16px; color: var(--accent); font: 11px var(--mono); }}
    .auth-trace span:last-child {{ color: var(--muted); }}
    .auth-panel {{ border-top: 1px solid var(--ink); background: var(--panel); padding: 28px 28px 24px; }}
    .auth-panel h2 {{ margin: 12px 0 8px; font: 500 34px var(--serif); letter-spacing: -.04em; }}
    .auth-panel p {{ margin-bottom: 0; color: var(--muted); line-height: 1.55; }}
    .auth-panel form {{ display: block; }}
    .auth-panel input[type=password] {{ width: 100%; margin-top: 8px; border: 1px solid var(--line); border-radius: 0; padding: 14px 16px; color: var(--ink); background: var(--field); }}
    .auth-submit {{ width: 100%; margin-top: 24px; border: 1px solid var(--accent); padding: 15px 18px; color: var(--code); background: var(--accent); font-weight: 750; }}
    .auth-submit:hover {{ background: var(--accent-dark); }}
    .auth-register {{ margin-top: 28px; border-top: 1px solid var(--line); padding-top: 18px; }}
    .auth-register summary {{ cursor: pointer; color: var(--accent); font-size: 13px; }}
    .auth-register form {{ padding-top: 8px; }}
    .auth-layout .notice {{ grid-column: 1 / -1; }}
    .account {{ display: inline-flex; align-items: center; gap: 12px; color: var(--muted); }}
    .logout {{ border: 0; padding: 0; color: var(--accent); background: transparent; font-size: 12px; }}
    .workspace {{ min-height: 100vh; padding-bottom: 72px; background: var(--paper); }}
    .workspace-head {{ display: flex; justify-content: space-between; gap: 32px; align-items: end; padding: 56px 0 32px; border-bottom: 1px solid var(--line); }}
    .workspace h1 {{ margin: 12px 0 0; font: 500 clamp(42px, 6vw, 78px)/.95 var(--serif); letter-spacing: -.06em; }}
    .workspace-intro {{ max-width: 350px; color: var(--muted); line-height: 1.55; }}
    .resume-panel {{ margin: 28px 0 16px; border: 1px solid var(--line); color: var(--ink); background: var(--panel); padding: 24px 32px; }}
    .resume-panel h2 {{ margin: 8px 0 16px; font: 500 30px var(--serif); letter-spacing: -.04em; }}
    .resume-list {{ display: grid; gap: 8px; }}
    .resume-item {{ display: flex; justify-content: space-between; align-items: center; gap: 20px; border-top: 1px solid var(--line); padding: 16px 0 8px; }}
    .resume-item h3 {{ margin: 0 0 4px; font-size: 16px; }}
    .resume-item p {{ margin: 0; color: var(--muted); font-size: 13px; }}
    .resume-item form {{ display: block; }}
    .resume-open {{ border: 1px solid var(--accent); padding: 12px 16px; color: var(--code); background: var(--accent); font-weight: 700; }}
    .resume-open:hover {{ background: var(--accent-dark); }}
    .back {{ border: 0; padding: 0; color: var(--accent); background: transparent; font-size: 12px; }}
    form {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(300px, .62fr); gap: 16px; align-items: start; }}
    .panel {{ border: 1px solid var(--line); color: var(--ink); background: var(--panel); padding: clamp(24px, 3vw, 32px); }}
    .panel.full {{ grid-column: 1 / -1; }}
    .panel-index {{ color: var(--accent); font-size: 12px; }}
    .panel h2 {{ margin: 12px 0 8px; font: 500 30px var(--serif); letter-spacing: -.04em; }}
    .panel p {{ color: var(--muted); line-height: 1.55; }}
    .field {{ display: block; margin-top: 20px; font-weight: 700; font-size: 13px; }}
    .field small {{ display: block; margin-top: 4px; color: var(--muted); font-weight: 400; }}
    textarea, input[type=text], select {{ width: 100%; margin-top: 8px; border: 1px solid var(--line); border-radius: 0; padding: 12px 16px; color: var(--ink); background: var(--field); }}
    textarea {{ min-height: 210px; resize: vertical; line-height: 1.55; }}
    input[type=file] {{ width: 100%; margin-top: 8px; padding: 12px; border: 1px dashed var(--line); background: var(--field); color: var(--muted); }}
    .skill-grid {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 20px 0 4px; }}
    .skill {{ display: inline-flex; align-items: center; gap: 8px; border: 1px solid var(--line); padding: 8px 12px; color: var(--ink); background: var(--field); font-size: 12px; }}
    .skill:has(input:checked) {{ border-color: var(--ink); box-shadow: 3px 3px 0 var(--signal); }}
    .skill input {{ accent-color: var(--accent); }}
    .hint {{ color: var(--muted); font: 10px var(--mono); }}
    .submit {{ display: inline-flex; align-items: center; gap: 16px; margin-top: 24px; border: 1px solid var(--accent); border-radius: 0; padding: 16px 20px; color: var(--code); background: var(--accent); font-weight: 750; }}
    .submit:hover {{ color: var(--code); background: var(--accent-dark); }}
    .skill-details {{ margin-top: 20px; border-top: 1px solid var(--line); }}
    .skill-details summary {{ cursor: pointer; padding: 16px 0; color: var(--accent); }}
    .skill-summary {{ color: var(--muted); line-height: 1.55; }}
    .notice {{ grid-column: 1 / -1; border: 1px solid var(--line); padding: 20px; background: var(--panel); }}
    .notice h2 {{ margin-top: 0; }}
    pre {{ overflow: auto; padding: 16px; color: var(--signal); background: var(--code); font: 12px/1.55 var(--mono); }}
    @media (max-width: 780px) {{ .shell {{ width: min(100% - 32px, 620px); }} .topline, .auth-topline {{ padding: 16px 0; }} .lunar-wrap {{ width: min(88vw, 520px); }} .auth {{ padding-top: 0; }} .auth-layout {{ display: block; min-height: 0; padding: 64px 0 24px; }} .auth-intro h1 {{ max-width: 10ch; font-size: clamp(48px, 15vw, 76px); }} .auth-intro p {{ font-size: 16px; }} .auth-trace {{ margin-top: 32px; }} .auth-panel {{ margin-top: 56px; padding: 24px 20px 20px; }} .workspace-head {{ display: block; padding-top: 40px; }} .workspace-intro {{ margin-top: 24px; }} form {{ display: block; }} .panel {{ margin-bottom: 16px; }} }}
    @media (prefers-reduced-motion: reduce) {{ *, *::before, *::after {{ animation-duration: .01ms !important; animation-iteration-count: 1 !important; scroll-behavior: auto !important; transition-duration: .01ms !important; }} }}
  </style>
</head>
<body>
  <section class="welcome" id="welcome"{welcome_hidden}>
    <div class="welcome-stage">
      <div class="lunar-wrap">
        {lunar_fragment()}
        <div class="start-center"><button class="start" id="start" type="button">START</button></div>
      </div>
    </div>
  </section>

  <section class="auth" id="auth"{auth_hidden}>
    <div class="shell">
      <div class="auth-topline"><span class="wordmark">ZAZOUIM</span><span class="edition">Akun lokal / {account_label}</span></div>
      <div class="auth-layout">
        <div class="auth-intro"><h1>Risetmu punya tempat untuk pulang.</h1><p>Masuk dari perangkat ini untuk melanjutkan draft, sumber, dan revisi dari titik terakhir.</p><div class="auth-trace"><span>ruang kerja lokal</span><span>draft tetap di perangkat ini</span></div></div>
        <section class="auth-panel"><div class="panel-index">Akun lokal</div><h2>Masuk ke Zazouim</h2><p>Gunakan akun yang sudah tersimpan di komputer ini.</p><form method="post" action="/auth"><input type="hidden" name="action" value="auth"><input type="hidden" name="auth_action" value="login"><label class="field">Nama pengguna<input type="text" name="username" autocomplete="username" required></label><label class="field">Password<input type="password" name="password" autocomplete="current-password" required></label><button class="auth-submit" type="submit">Masuk ke workspace</button></form><div class="auth-register"><details><summary>Belum punya akun? Daftar</summary><form method="post" action="/auth"><input type="hidden" name="action" value="auth"><input type="hidden" name="auth_action" value="register"><label class="field">Nama pengguna<input type="text" name="username" autocomplete="username" pattern="[a-z0-9][a-z0-9_.-]{2,31}" required></label><label class="field">Password<input type="password" name="password" autocomplete="new-password" minlength="8" required><small>Minimal 8 karakter.</small></label><button class="auth-submit" type="submit">Buat akun lokal</button></form></details></div></section>
        {message}
      </div>
    </div>
  </section>

  <main class="workspace" id="workspace"{workspace_hidden}>
    <div class="shell">
      <header class="topline"><button class="back" id="back" type="button">← Halaman awal</button><span class="edition">Workspace / Setup penelitian</span><span class="account">{account_label}{'<form method="post" action="/auth"><input type="hidden" name="action" value="auth"><input type="hidden" name="auth_action" value="logout"><button class="logout" type="submit">Keluar</button></form>' if username else ''}</span></header>
      <div class="workspace-head"><div><h1>Masukannya dulu.<br>Strukturnya menyusul.</h1></div><p class="workspace-intro">Isi bahan yang sudah ada. Bagian yang belum jelas akan ditandai untuk ditinjau.</p></div>
      {resumes}
      <form method="post" action="/run" enctype="multipart/form-data">
        <input type="hidden" name="action" value="{form_action}">
        {f'<input type="hidden" name="project_slug" value="{html.escape(resumed_project.slug)}">' if resumed_project else ""}
        <section class="panel"><div class="panel-index">Bagian 1 / Proyek</div><h2>Mulai proyek</h2><p>Identitas kerja untuk folder, prompt, dan keluaran dokumen.</p>
          <label class="field">Judul penelitian<input type="text" name="title" autocomplete="off" value="{resume_title}" placeholder="Contoh: Pengaruh media sosial terhadap konsentrasi belajar" required></label>
          <label class="field">Tahap kerja<select name="workflow">{workflow_options}</select></label>
          <label class="field">Pemroses<select name="provider">{provider_options()}</select><small>Codex bisa dipakai kalau CLI-nya tersedia; manual tetap menghasilkan prompt.</small></label>
          <label class="field">Mode skill<select name="mode"><option value="hybrid">Hybrid / bawaan + saran</option><option value="all">Semua skill terdaftar</option><option value="manual">Manual / pilihan saya</option></select></label>
        </section>
        <section class="panel"><div class="panel-index">Bagian 2 / Bahan</div><h2>Masukkan bahan</h2><p>Catatan mentah boleh berantakan. Jangan poles dulu; konteksnya lebih penting.</p>
          <label class="field">Brainstorming<textarea name="brainstorm" placeholder="Tempel hasil diskusi dari GPT, Gemini, dosen, atau catatanmu sendiri.">{resume_brainstorm}</textarea></label>
          <label class="field">Sumber atau pedoman kampus<input type="file" name="source_file" accept=".pdf,.docx,.bib,.md,.markdown"><small>PDF, DOCX, BIB, dan Markdown.</small></label>
        </section>
        <section class="panel full"><div class="panel-index">Bagian 3 / Aturan kerja</div><h2>Skill aktif</h2><p>Aturan bawaan menjaga sitasi, sumber, dan hasil dokumen tetap bisa ditinjau.</p><p class="skill-summary">Bawaan aktif: research core, academic writing, citation safety, human review, dan validasi dokumen.</p><details class="skill-details"><summary>Atur skill manual</summary><div class="skill-grid">{skill_boxes(skills)}</div></details><button class="submit" type="submit">{submit_label}</button></section>
        {message}
      </form>
    </div>
  </main>
  <script>
    const welcome = document.getElementById('welcome');
    const auth = document.getElementById('auth');
    const workspace = document.getElementById('workspace');
    const start = document.getElementById('start');
    const back = document.getElementById('back');
    const lunar = document.querySelector('zazouim-lunar-sovereign');
    const signedIn = {str(bool(username)).lower()};
    function showWorkspace() {{ welcome.classList.add('is-leaving'); lunar?.pause(); setTimeout(() => {{ welcome.hidden = true; welcome.classList.remove('is-leaving'); if (signedIn) {{ workspace.hidden = false; document.querySelector('input[name=title]').focus(); }} else {{ auth.hidden = false; document.querySelector('#auth input[name=username]').focus(); }} window.scrollTo({{ top: 0, behavior: 'smooth' }}); }}, 240); }}
    function showWelcome() {{ workspace.hidden = true; auth.hidden = true; welcome.hidden = false; lunar?.play(); window.scrollTo({{ top: 0, behavior: 'smooth' }}); }}
    start.addEventListener('click', showWorkspace);
    back.addEventListener('click', showWelcome);
    document.addEventListener('keydown', (event) => {{ if (!welcome.hidden && event.key === 'Enter' && event.target === document.body) showWorkspace(); }});
  </script>
</body>
</html>'''


def fields(request: BaseHTTPRequestHandler) -> tuple[dict[str, str], list[str], bytes | None, str | None]:
    content_type = request.headers.get("Content-Type", "")
    if content_type.startswith("multipart/"):
        form = cgi.FieldStorage(fp=request.rfile, headers=request.headers, environ={"REQUEST_METHOD": "POST", "CONTENT_TYPE": content_type, "CONTENT_LENGTH": request.headers.get("Content-Length", "0")})
        data: dict[str, str] = {}
        selected: list[str] = []
        file_bytes = None
        filename = None
        for key in form:
            item = form[key]
            items = item if isinstance(item, list) else [item]
            for value in items:
                if key == "skill":
                    selected.append(value.value)
                elif key == "source_file" and getattr(value, "filename", None):
                    filename = Path(value.filename).name
                    file_bytes = value.file.read()
                else:
                    data[key] = value.value
        return data, selected, file_bytes, filename
    length = int(request.headers.get("Content-Length", 0))
    from urllib.parse import parse_qs

    parsed = parse_qs(request.rfile.read(length).decode())
    return {key: values[0] for key, values in parsed.items()}, parsed.get("skill", []), None, None


def request_session(request: BaseHTTPRequestHandler) -> str | None:
    cookies = SimpleCookie(request.headers.get("Cookie", ""))
    item = cookies.get("zazouim_session")
    return item.value if item else None


def send_html(request: BaseHTTPRequestHandler, body: str, *, set_cookie: str | None = None, clear_cookie: bool = False) -> None:
    encoded = body.encode("utf-8")
    request.send_response(200)
    request.send_header("Content-Type", "text/html; charset=utf-8")
    request.send_header("Content-Length", str(len(encoded)))
    if set_cookie:
        request.send_header("Set-Cookie", set_cookie)
    if clear_cookie:
        request.send_header("Set-Cookie", "zazouim_session=; Max-Age=0; Path=/; HttpOnly; SameSite=Lax")
    request.end_headers()
    request.wfile.write(encoded)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        projects_dir = default_projects_dir()
        username = session_user(projects_dir, request_session(self))
        screen = "auth" if self.path.rstrip("/") == "/auth" else "welcome"
        send_html(self, page(screen=screen, username=username))

    def do_POST(self):
        data, selected, file_bytes, filename = fields(self)
        projects_dir = default_projects_dir()
        action = data.get("action", "")
        current_token = request_session(self)
        current_user = session_user(projects_dir, current_token)
        if action == "auth":
            auth_action = data.get("auth_action", "")
            if auth_action == "logout":
                delete_session(projects_dir, current_token)
                send_html(self, page(message='<section class="notice"><h2>Sesi ditutup</h2><p>Project tetap tersimpan di komputer ini.</p></section>', screen="auth"), clear_cookie=True)
                return
            username = data.get("username", "")
            password = data.get("password", "")
            try:
                if auth_action == "register":
                    user = register_user(projects_dir, username, password)
                elif auth_action == "login":
                    user = authenticate_user(projects_dir, username, password)
                    if not user:
                        raise ValueError("Nama pengguna atau password tidak cocok.")
                else:
                    raise ValueError("Aksi akun tidak dikenali.")
                token = create_session(projects_dir, user)
                message = f'<section class="notice"><h2>Selamat datang, {html.escape(user)}</h2><p>Sesi lokal aktif. Project berikutnya akan tersimpan untuk akun ini.</p></section>'
                send_html(self, page(message=message, screen="workspace", username=user), set_cookie=f"zazouim_session={token}; Max-Age=2592000; Path=/; HttpOnly; SameSite=Lax")
            except ValueError as error:
                message = f'<section class="notice"><h2>Akun belum aktif</h2><p>{html.escape(str(error))}</p></section>'
                send_html(self, page(message=message, screen="auth"))
            return
        if not current_user:
            message = '<section class="notice"><h2>Masuk diperlukan</h2><p>Buat akun lokal atau masuk sebelum membuka workspace.</p></section>'
            send_html(self, page(message=message, screen="auth"))
            return
        if data.get("action") == "resume":
            slug = data.get("project_slug", "")
            candidate = (projects_dir / slug).resolve()
            if candidate.parent != projects_dir.resolve() or not (candidate / "project.json").exists():
                message = '<section class="notice"><h2>Project tidak ditemukan</h2><p>Resume dibatalkan karena project tersebut tidak tersedia.</p></section>'
            else:
                project = open_project(projects_dir, candidate)
                message = f'<section class="notice"><h2>Project dilanjutkan</h2><p>{html.escape(project.title)}</p><p>Posisi terakhir: {html.escape(project.current_step)} · {html.escape(project.last_action)}</p></section>'
            body = page(message, screen="workspace", resumed_project=project if candidate.exists() else None, resumed_path=candidate if candidate.exists() else None, username=current_user)
            send_html(self, body)
            return
        if data.get("action") == "update":
            slug = data.get("project_slug", "")
            candidate = (projects_dir / slug).resolve()
            if candidate.parent != projects_dir.resolve() or not (candidate / "project.json").exists():
                message = '<section class="notice"><h2>Project tidak ditemukan</h2><p>Checkpoint tidak disimpan karena project tersebut tidak tersedia.</p></section>'
                body = page(message, screen="workspace", username=current_user)
            else:
                project = load_project(candidate)
                brainstorm = data.get("brainstorm", "")
                (candidate / "brainstorm" / "raw.txt").write_text(brainstorm, encoding="utf-8")
                project.title = data.get("title", project.title)
                project.workflow = data.get("workflow", project.workflow)
                (candidate / "project.json").write_text(json.dumps(project.__dict__, indent=2, ensure_ascii=False), encoding="utf-8")
                save_checkpoint(projects_dir, candidate, "draft", "active", "Checkpoint disimpan", brainstorm_chars=len(brainstorm))
                project = load_project(candidate)
                message = f'<section class="notice"><h2>Checkpoint tersimpan</h2><p>{html.escape(project.title)}</p><p>Draft terakhir aman di {html.escape(project.current_step)}.</p></section>'
                body = page(message, screen="workspace", resumed_project=project, resumed_path=candidate, username=current_user)
            send_html(self, body)
            return
        title = data.get("title", "Untitled research")
        workflow = data.get("workflow", "general")
        brainstorm = data.get("brainstorm", "")
        mode = data.get("mode", "hybrid")
        provider = data.get("provider", "manual")
        path = create_project(projects_dir, title, workflow)
        (path / "brainstorm" / "raw.txt").write_text(brainstorm, encoding="utf-8")
        if file_bytes is not None and filename:
            (path / "sources" / filename).write_bytes(file_bytes)
        project = load_project(path)
        all_skills = skill_catalog()
        project.skill_mode = mode
        project.provider = provider
        project.enabled_skills = selected
        project.disabled_skills = [skill for skill in all_skills if skill not in selected]
        (path / "project.json").write_text(json.dumps(project.__dict__, indent=2, ensure_ascii=False), encoding="utf-8")
        save_checkpoint(projects_dir, path, "intake", "active", "Bahan awal disimpan", provider=provider, skill_mode=mode)
        message = f'<section class="notice"><h2>Proyek siap ditinjau</h2><p>{html.escape(str(path))}</p><p>Pemroses: {html.escape(provider)} · Mode: {html.escape(mode)} · Skill aktif: {len(selected)} · Dimatikan: {len(project.disabled_skills)}</p><h3>Yang terbaca dari masukan</h3><pre>{html.escape(json.dumps(analyze(brainstorm), indent=2, ensure_ascii=False))}</pre></section>'
        send_html(self, page(message, screen="workspace", username=current_user))

    def log_message(self, *_):
        pass


def serve(host="127.0.0.1", port=8765):
    server = ThreadingHTTPServer((host, port), Handler)
    url = f"http://{host}:{port}"
    threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    print(f"Zazouim GUI: {url} (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
