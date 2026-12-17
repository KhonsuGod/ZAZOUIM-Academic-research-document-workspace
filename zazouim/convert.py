import os
import shutil
import subprocess
from pathlib import Path


def convert_docx_with_word(source: Path, output: Path) -> tuple[bool, str]:
    if os.name != "nt":
        return False, "Word COM is Windows-only"
    source_ps = str(source).replace("'", "''")
    output_ps = str(output).replace("'", "''")
    script = (
        "$ErrorActionPreference='Stop';"
        "$word=New-Object -ComObject Word.Application;"
        "$word.Visible=$false;"
        f"$doc=$word.Documents.Open('{source_ps}',$false,$true);"
        f"$doc.ExportAsFixedFormat('{output_ps}',17);"
        "$doc.Close($false);$word.Quit();"
    )
    result = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script], check=False, capture_output=True, text=True)
    return output.exists() and result.returncode == 0, result.stderr or result.stdout


def convert_to_pdf(source: Path, out_dir: Path) -> tuple[bool, str]:
    out_dir.mkdir(parents=True, exist_ok=True); suffix = source.suffix.lower(); output = out_dir / f"{source.stem}.pdf"
    if suffix == ".docx" and os.name == "nt":
        ok, _detail = convert_docx_with_word(source, output)
        if ok:
            return True, "Microsoft Word COM export"
    if suffix == ".docx" and shutil.which("soffice"):
        result = subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(out_dir), str(source)], check=False, capture_output=True, text=True)
    elif suffix in (".md", ".markdown") and shutil.which("pandoc"):
        result = subprocess.run(["pandoc", str(source), "-o", str(output)], check=False, capture_output=True, text=True)
    elif suffix == ".typ" and shutil.which("typst"):
        result = subprocess.run(["typst", "compile", str(source), str(output)], check=False, capture_output=True, text=True)
    else: return False, f"No compatible converter found for {suffix}"
    return output.exists() and result.returncode == 0, result.stderr or result.stdout
