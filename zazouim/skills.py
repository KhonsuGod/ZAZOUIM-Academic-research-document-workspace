from pathlib import Path

DEFAULT_SKILLS = ["research-core", "academic-writing", "citation-safety", "humanizer-id", "anti-ai-slop", "document-validation", "pdf-layout-validation", "human-review-gate"]
KEYWORDS = {
    "proposal": {"proposal", "sempro", "seminar proposal"}, "literature-review": {"literature", "tinjauan pustaka", "jurnal", "review"},
    "chapter-1": {"bab 1", "latar belakang", "rumusan masalah"}, "chapter-2": {"bab 2", "tinjauan pustaka", "landasan teori"},
    "chapter-3": {"bab 3", "metodologi", "metode penelitian"}, "latex": {"latex", "tex", "biblatex"}, "typst": {"typst"},
    "office-document": {"docx", "word", "excel", "pptx", "powerpoint"},
}

def load_sources(path: Path) -> list[dict]:
    rows = []
    if not path.exists(): return rows
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("-") and " | url: " in line:
            name, url = line[1:].split(" | url: ", 1)
            rows.append({"name": name.replace("name: ", "").strip(), "url": url.strip()})
    return rows

def suggest_skills(text: str) -> list[str]:
    lowered = text.lower(); found = list(DEFAULT_SKILLS)
    for skill, words in KEYWORDS.items():
        if any(word in lowered for word in words): found.append(skill)
    return list(dict.fromkeys(found))

def resolve_skills(mode: str, text: str, available: list[str], enabled=None, disabled=None) -> list[str]:
    enabled, disabled = set(enabled or []), set(disabled or [])
    active = set(available) if mode == "all" else enabled if mode == "manual" else set(suggest_skills(text))
    active |= enabled
    active -= disabled
    return sorted(active)
