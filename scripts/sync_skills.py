import subprocess
import sys

from zazouim.config import ROOT, SKILLS_FILE
from zazouim.skills import load_sources

vendor = ROOT / "vendor" / "skills"; vendor.mkdir(parents=True, exist_ok=True)
for row in load_sources(SKILLS_FILE):
    name, url = row.get("name"), row.get("url")
    if not name or not url: continue
    target = vendor / name
    if target.exists(): print(f"SKIP {name}: already exists"); continue
    print(f"CLONE {name} <- {url}")
    result = subprocess.run(["git", "clone", "--depth", "1", url, str(target)], check=False)
    if result.returncode: print(f"FAIL {name}", file=sys.stderr)
