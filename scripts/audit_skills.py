import json

from zazouim.config import ROOT
from zazouim.skills import load_sources

vendor = ROOT / "vendor" / "skills"
rows = []
for source in load_sources(ROOT / "skills" / "sources.yaml"):
    path = vendor / source["name"]
    licenses = []
    if path.exists():
        for candidate in path.iterdir():
            if candidate.name.lower().startswith(("license", "copying", "notice")):
                licenses.append(candidate.name)
    status = "NOT_SYNCED"
    if path.exists(): status = "LICENSE_FILE_FOUND" if licenses else "REVIEW_REQUIRED"
    rows.append({"name": source["name"], "url": source["url"], "present": path.exists(), "license_files": licenses, "status": status})
out = ROOT / "skills" / "skill-audit.json"
out.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps({"sources": len(rows), "present": sum(x["present"] for x in rows), "license_review_required": sum(x["status"] == "REVIEW_REQUIRED" for x in rows), "output": str(out)}, indent=2))
