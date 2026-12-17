import re


def analyze(text: str) -> dict:
    lower = text.lower()
    questions = [line.strip(" -*") for line in text.splitlines() if "?" in line]
    urls = re.findall(r"https?://\S+", text)
    signals = [key for key in ("variabel", "metode", "hipotesis", "sampel", "masalah", "tujuan", "jurnal") if key in lower]
    missing = []
    if not any(k in lower for k in ("judul", "title")): missing.append("judul penelitian")
    if "metode" not in signals: missing.append("metode penelitian")
    if not urls: missing.append("sumber jurnal/DOI atau file sumber")
    return {"title_candidates": [line.strip() for line in text.splitlines() if any(k in lower for k in ("judul", "title")) and ":" in line], "questions": questions, "urls": urls, "research_signals": signals, "needs_confirmation": missing}
