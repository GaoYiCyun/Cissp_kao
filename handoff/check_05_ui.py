"""Acceptance check for handoff 05. Run from repo root: python handoff/check_05_ui.py"""
import json, sys, hashlib, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
errors = []
def err(m): errors.append(m)
def load(p): return json.loads((ROOT / p).read_text(encoding="utf-8"))

# official bank must be unchanged
before = ROOT / "scratch/backup_handoff_05/questions.json"
if before.exists() and before.read_bytes() != (ROOT / "questions.json").read_bytes(): err("questions.json (official) changed")

src = load("content/classic_honghu_questions.json")
for name in ["questions-classic.json", "bank-manifest-classic.json"]:
    if not (ROOT / name).exists(): err(f"missing {name}")
    elif not (ROOT / "dist_static" / name).exists() or (ROOT / name).read_bytes() != (ROOT / "dist_static" / name).read_bytes(): err(f"dist_static/{name} missing or not synced")
if not errors:
    cq, cm = load("questions-classic.json"), load("bank-manifest-classic.json")
    if len(cq) != len(src): err(f"classic count {len(cq)} != source {len(src)}")
    s = {x["id"]: x for x in src}
    for x in cq:
        o = s.get(x["id"])
        if not o: err(f"{x['id']}: not in classic source"); continue
        for f in ["q", "q_en", "a", "b", "c", "d", "ans", "exp", "detailed_exp", "opt_a_exp", "opt_b_exp", "opt_c_exp", "opt_d_exp", "domain"]:
            if f in o and o[f] != x.get(f): err(f"{x['id']}: field {f} changed")
        if not re.fullmatch(r"[a-f0-9]{64}", str(x.get("content_hash", ""))): err(f"{x['id']}: bad content_hash")
        if cm.get("question_hashes", {}).get(str(x["id"])) != x.get("content_hash"): err(f"{x['id']}: manifest hash mismatch")
    if cm.get("published_questions") != len(cq): err("classic manifest published_questions mismatch")
    if not isinstance(cm.get("version"), str) or not isinstance(cm.get("aliases"), dict): err("classic manifest missing version/aliases")

for f in ["index.html", "script.js", "styles.css", "questions.json", "bank-manifest.json", "quiz-core.js"]:
    if (ROOT / f).read_bytes() != (ROOT / "dist_static" / f).read_bytes(): err(f"dist_static/{f} not synced")
if (ROOT / "scratch/backup_handoff_05/quiz-core.js").exists() and (ROOT / "scratch/backup_handoff_05/quiz-core.js").read_bytes() != (ROOT / "quiz-core.js").read_bytes(): err("quiz-core.js must not change")
html, js, css = [(ROOT / f).read_text(encoding="utf-8") for f in ["index.html", "script.js", "styles.css"]]
if 'id="setupBank"' not in html: err('index.html lacks id="setupBank"')
for needle in ["cissp_bank_source", "questions-classic.json", "bank-manifest-classic.json", "official_"]:
    if needle not in js: err(f"script.js lacks {needle}")
if "考綱 待定位" in js and "待定位" in js and not re.search(r"待定位[^\n]{0,80}(\?|&&|if)", js): pass
m = re.search(r"@media\s*\(max-width:\s*768px\)\s*\{(.*?)\n\}", css, re.S)
if not m or "quiz-floating-dock" not in css[css.find("@media (max-width: 768px)"):]: err("no mobile rule for .quiz-floating-dock inside a max-width:768px media query")
allowed = {"index.html", "script.js", "styles.css", "quiz-core.js", "questions.json", "bank-manifest.json", "questions-classic.json", "bank-manifest-classic.json", "review.html", "review.js", "review.css", "review-data.json"}
extra = [p.name for p in (ROOT / "dist_static").iterdir() if p.name not in allowed and p.name != ".assetsignore"]
if extra: err(f"unexpected files in dist_static: {extra}")
if errors:
    print(f"{len(errors)} problem(s):"); [print(" -", e) for e in errors[:80]]; sys.exit(1)
print("ALL CHECKS PASSED")
