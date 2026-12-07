#!/usr/bin/env python3
"""Pack one skill folder into a zip that claude.ai (Settings > Capabilities > Skills) accepts.
Usage: pack_skill.py SKILL_DIR OUT_ZIP
Takes git-tracked files under SKILL_DIR, skips repo-only files (dotfiles, README/SHIPPING/AGENTS.md,
tests, benchmarks, evals) and any prefix listed in SKILL_DIR/.skillzipignore.
The zip holds one folder named after the skill's `name:` with SKILL.md inside."""
import re, subprocess, sys, zipfile, pathlib
src, out = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2])
text = (src / "SKILL.md").read_text(encoding="utf-8")
fm = re.match(r"^---\n(.*?)\n---", text, re.S).group(1)
name = re.search(r"^name:\s*['\"]?([^'\"\n]+)", fm, re.M).group(1).strip()
desc = re.search(r"^description:\s*(.+)", fm, re.M).group(1).strip().strip('"\'')
assert re.fullmatch(r"[a-z0-9-]{1,64}", name), f"bad name {name}"
assert len(desc) <= 1024, f"description too long: {len(desc)} chars"
skip_top = {"README.md", "SHIPPING.md", "AGENTS.md", "tests", "Tests", "Benchmarks", "evals"}
ign = src / ".skillzipignore"
extra = [l.strip().rstrip("/") for l in ign.read_text().splitlines() if l.strip() and not l.startswith("#")] if ign.exists() else []
files = subprocess.run(["git", "ls-files", "-z", "."], cwd=src, capture_output=True, check=True).stdout.decode().split("\0")
keep = []
for f in filter(None, files):
    parts = f.split("/")
    if any(p.startswith(".") for p in parts) or parts[0] in skip_top: continue
    if any(f == e or f.startswith(e + "/") for e in extra): continue
    keep.append(f)
out.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(keep): z.write(src / f, f"{name}/{f}")
print(f"{out}: {name}, {len(keep)} files, {out.stat().st_size//1024} KB")
