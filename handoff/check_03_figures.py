"""Acceptance check for handoff 03 (v2). Run from repo root: python handoff/check_03_figures.py"""
import json, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
errors = []
def err(m): errors.append(m)
def load(p, default=None):
    f = ROOT / p
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else default
def png_size(p):
    b = p.read_bytes()[:24]
    if b[:8] != b"\x89PNG\r\n\x1a\n": return None
    return struct.unpack(">II", b[16:24])

items = load("handoff/20261008-03-figures.items.json")
original = {str(q) for it in items for q in it["scenario_question_ids"]}
cands = {l.strip() for l in (ROOT / "handoff/03-figure-candidates.txt").read_text(encoding="utf-8").splitlines() if l.strip()}
fig = load("content/official_bank_figures.json")
if fig is None: print("FAIL: content/official_bank_figures.json missing"); sys.exit(1)
skipped = load("content/official_bank_figures_skipped.json", {})
fixes = load("content/official_bank_figure_text_fixes.json", {})

for qid in sorted(original | cands, key=int):
    if qid not in fig and qid not in skipped: err(f"{qid}: neither attached nor explained in official_bank_figures_skipped.json")
    if qid in fig and qid in skipped: err(f"{qid}: both attached and skipped")
for qid, why in skipped.items():
    if not str(why).strip(): err(f"{qid}: empty skip reason")
from collections import Counter
for why, n in Counter(str(w).strip() for w in skipped.values()).items():
    if n > 3: err(f"skip reason used {n} times (must be specific per question): {why[:60]}")

for path in set(fig.values()):
    for base in ["", "dist_static/"]:
        p = ROOT / base / path
        if not p.exists(): err(f"missing {base}{path}"); continue
        s = png_size(p)
        if not s: err(f"{base}{path}: not a PNG"); continue
        if s[0] > 1200: err(f"{base}{path}: width {s[0]} > 1200")
        if s[0] < 200 or s[1] < 60: err(f"{base}{path}: suspiciously small {s}")
        if p.stat().st_size > 400 * 1024: err(f"{base}{path}: {p.stat().st_size // 1024} KB > 400 KB")
        if base == "" and (ROOT / "dist_static" / path).exists() and p.read_bytes() != (ROOT / "dist_static" / path).read_bytes(): err(f"{path}: dist copy differs")

q = {str(x["id"]): x for x in load("questions.json")}
old = {str(x["id"]): x for x in load("scratch/backup_handoff_03/questions.json", [])}
for qid, path in fig.items():
    x = q.get(qid)
    if not x: err(f"{qid}: not published"); continue
    if x.get("image") != path: err(f"{qid}: image field {x.get('image')}")
    if x.get("content_status") != "approved": err(f"{qid}: content_status should be approved")
    fl = x.get("quality_flags", [])
    if "figure_missing" in fl or "figure_attached" not in fl: err(f"{qid}: flags {fl}")
for qid, x in q.items():
    if x.get("image") and qid not in fig: err(f"{qid}: has image but not in mapping")
for qid, fx in fixes.items():
    if qid not in fig: err(f"{qid}: text fix without an attached figure")
    x, o = q.get(qid), old.get(qid)
    if not x or not o: continue
    for f in ["a", "b", "c", "d", "a_en", "b_en", "c_en", "d_en", "ans"]:
        if x.get(f) != o.get(f): err(f"{qid}: {f} changed by text fix")
    for f in ["q_en", "q"]:
        if f in fx:
            if x.get(f) != fx[f]: err(f"{qid}: published {f} != fix")
            if len(fx[f]) < 0.4 * len(o.get(f, "")): err(f"{qid}: {f} shrank too much ({len(o.get(f,''))}->{len(fx[f])}); only label residue may be removed")
if old:
    for qid, o in old.items():
        if qid in fig or qid in fixes: continue
        x = q.get(qid, {})
        for f in ["q", "q_en", "a", "b", "c", "d", "ans", "exp", "exp_en"]:
            if x.get(f) != o.get(f): err(f"{qid}: {f} changed but question is not in figure mapping"); break

if load("dist_static/questions.json") != list(q.values()): err("dist_static/questions.json differs")
classic_before = ROOT / "scratch/backup_handoff_05/dist_static/questions-classic.json"
js = (ROOT / "script.js").read_text(encoding="utf-8")
if "question-figure" not in js or ".image" not in js: err("script.js does not render q.image")
if "${q.image}" in js or "+ q.image" in js and "innerHTML" in js: err("script.js must build the image with createElement/setAttribute")
for needle in ["setupBank", "official_"]:
    if needle not in js: err(f"script.js lost bank-switch code ({needle})")
for f in ["script.js", "styles.css", "index.html"]:
    if (ROOT / "dist_static" / f).read_bytes() != (ROOT / f).read_bytes(): err(f"dist_static/{f} not synced")
css = (ROOT / "styles.css").read_text(encoding="utf-8")
if ".question-figure" not in css: err("styles.css missing .question-figure")
if "quiz-floating-dock" not in css[css.find("@media (max-width: 768px)"):]: err("mobile floating-dock rule removed")
print(f"attached questions: {len(fig)} | images: {len(set(fig.values()))} | skipped: {len(skipped)} | text fixes: {len(fixes)}")
if errors:
    print(f"{len(errors)} problem(s):"); [print(" -", e) for e in errors[:80]]; sys.exit(1)
print("ALL CHECKS PASSED")
