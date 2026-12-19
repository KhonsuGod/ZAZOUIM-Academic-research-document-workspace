from zazouim.auth import authenticate_user, create_session, register_user, session_user
from zazouim.brainstorm import analyze
from zazouim.database import recent_projects
from zazouim.gui import page
from zazouim.project import create_project, open_project, save_checkpoint
from zazouim.skills import resolve_skills
from zazouim.validate import validate_pdf


def test_project_and_brainstorm(tmp_path):
    path = create_project(tmp_path, "Pengaruh Media Sosial", "sempro")
    assert (path / "project.json").exists()
    assert "questions" in analyze("Judul: Pengaruh media sosial\nSaya belum tahu metode?\n")

def test_skill_disable_wins():
    assert resolve_skills("all", "", ["a", "b"], ["a"], ["a"]) == ["b"]

def test_pdf_report(tmp_path):
    assert validate_pdf(tmp_path / "missing.pdf")["status"] == "FAIL"


def test_local_resume_state_survives_reload(tmp_path):
    path = create_project(tmp_path, "Resume Research", "chapter-1")
    save_checkpoint(tmp_path, path, "bab-1-revisi", "waiting-review", "Menunggu revisi dosen", open_questions=2)
    reopened = open_project(tmp_path, path)
    rows = recent_projects(tmp_path)
    assert reopened.title == "Resume Research"
    assert rows[0]["slug"] == path.name
    assert rows[0]["current_step"] == "bab-1-revisi"
    assert rows[0]["status"] == "waiting-review"
    assert rows[0]["last_action"] == "Menunggu revisi dosen"


def test_resume_workspace_prefills_saved_project(tmp_path):
    path = create_project(tmp_path, "Saved Draft", "chapter-2")
    (path / "brainstorm" / "raw.txt").write_text("Catatan yang harus tetap ada", encoding="utf-8")
    project = open_project(tmp_path, path)
    rendered = page(screen="workspace", resumed_project=project, resumed_path=path)
    assert 'value="Saved Draft"' in rendered
    assert "Catatan yang harus tetap ada" in rendered
    assert 'value="update"' in rendered


def test_local_account_registration_and_session(tmp_path):
    username = register_user(tmp_path, "naya", "password-rahasia")
    assert username == "naya"
    assert authenticate_user(tmp_path, "naya", "password-rahasia") == "naya"
    assert authenticate_user(tmp_path, "naya", "salah") is None
    token = create_session(tmp_path, username)
    assert session_user(tmp_path, token) == "naya"


def test_landing_requires_account_before_workspace():
    rendered = page()
    assert "Buat akun lokal" in rendered
    assert "Masuk ke workspace" in rendered
    assert "const signedIn = false" in rendered
