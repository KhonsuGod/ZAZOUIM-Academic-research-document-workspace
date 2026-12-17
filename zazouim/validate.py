import json
import shutil
import subprocess
from pathlib import Path


def validate_pdf(path: Path, report_path: Path | None = None) -> dict:
    report = {"file": str(path), "status": "FAIL", "checks": []}
    if not path.exists(): report["checks"].append({"name": "exists", "status": "FAIL"})
    else:
        report["checks"].append({"name": "exists", "status": "PASS", "bytes": path.stat().st_size})
        if shutil.which("pdfinfo"):
            r = subprocess.run(["pdfinfo", str(path)], check=False, capture_output=True, text=True)
            pages = next((x.split(":", 1)[1].strip() for x in r.stdout.splitlines() if x.startswith("Pages:")), None)
            size = next((x.split(":", 1)[1].strip() for x in r.stdout.splitlines() if x.startswith("Page size:")), None)
            report["checks"].append({"name": "pdfinfo", "status": "PASS" if r.returncode == 0 else "FAIL", "pages": pages, "page_size": size})
        if shutil.which("pdftotext"):
            txt = path.with_suffix(".extracted.txt"); r = subprocess.run(["pdftotext", str(path), str(txt)], check=False, capture_output=True, text=True)
            report["checks"].append({"name": "text-extraction", "status": "PASS" if r.returncode == 0 else "FAIL", "text_file": str(txt)})
        if shutil.which("pdftoppm"):
            prefix = path.with_suffix("")
            r = subprocess.run(["pdftoppm", "-png", "-f", "1", "-singlefile", str(path), str(prefix)], check=False, capture_output=True, text=True)
            rendered = prefix.with_suffix(".png")
            report["checks"].append({"name": "first-page-render", "status": "PASS" if r.returncode == 0 and rendered.exists() else "FAIL", "image": str(rendered)})
        report["status"] = "PASS" if all(c["status"] == "PASS" for c in report["checks"]) else "WARNING"
    if report_path:
        report_path.parent.mkdir(parents=True, exist_ok=True); report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report
