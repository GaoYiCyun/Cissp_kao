"""Acceptance check for handoff 08. Run from repo root: python handoff/check_08_assets.py"""
import hashlib, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
errors = []
def err(m): errors.append(m)
text_files = ["index.html", "script.js", "styles.css", "quiz-core.js", "review.html", "review.js", "review.css"]
for f in text_files:
    for base in ["", "dist_static/"]:
        p = ROOT / base / f
        if not p.exists(): continue
        b = p.read_bytes()
        if b"\x00" in b: err(f"{base}{f}: contains NUL bytes")
        if b.startswith(b"\xef\xbb\xbf") or b.startswith(b"\xff\xfe") or b.startswith(b"\xfe\xff"): err(f"{base}{f}: has a BOM")
        try: b.decode("utf-8")
        except UnicodeDecodeError: err(f"{base}{f}: not valid UTF-8")
css = (ROOT / "styles.css").read_text(encoding="utf-8", errors="replace")
old = ROOT / "scratch/backup_handoff_07/styles.css"
if old.exists():
    clean_old = old.read_bytes().decode("utf-8", errors="ignore").replace("\x00", "")
    sel = lambda s: set(re.findall(r"([.#][A-Za-z][\w-]*)\s*[{,]", s))
    missing = sorted(x for x in sel(clean_old) - sel(css) if x != ".")
    if missing: err(f"styles.css lost selectors: {missing[:15]}")
for needle in [".question-figure", "quiz-floating-dock", "@media (max-width: 768px)"]:
    if needle not in css: err(f"styles.css missing {needle}")
html = (ROOT / "index.html").read_text(encoding="utf-8")
for f in ["styles.css", "quiz-core.js", "script.js"]:
    h = hashlib.sha256((ROOT / f).read_bytes()).hexdigest()[:10]
    if f"{f}?v={h}" not in html: err(f"index.html must reference {f}?v={h}")
for f in ["index.html", "styles.css", "script.js", "quiz-core.js"]:
    if (ROOT / f).read_bytes() != (ROOT / "dist_static" / f).read_bytes(): err(f"dist_static/{f} not synced")
if errors:
    print(f"{len(errors)} problem(s):"); [print(" -", e) for e in errors[:50]]; sys.exit(1)
print("ALL CHECKS PASSED")
