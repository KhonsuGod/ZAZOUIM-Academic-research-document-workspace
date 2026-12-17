from zazouim.brainstorm import analyze
from zazouim.project import create_project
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
