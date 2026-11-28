"""Acceptance check for handoff 07. Run from repo root: python handoff/check_07_scenario_sets.py"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
errors = []
def err(m): errors.append(m)
def load(p): return json.loads((ROOT / p).read_text(encoding="utf-8"))
ov = load("content/official_bank_overrides.json")
q = {x["id"]: x for x in load("questions.json")}
before = ROOT / "scratch/backup_handoff_07/questions.json"
old = {x["id"]: x for x in json.loads(before.read_text(encoding="utf-8"))} if before.exists() else {}
members = set()
for s in ov["scenarios"]:
    ids = s["question_ids"]; g = f"S{ids[0]}"
    for n, i in enumerate(ids, 1):
        members.add(i)
        x = q.get(i)
        if not x: continue  # excluded from bank
        if x.get("scenario_group") != g: err(f"{i}: scenario_group {x.get('scenario_group')} != {g}")
        if x.get("scenario_index") != n: err(f"{i}: scenario_index {x.get('scenario_index')} != {n}")
        if x.get("scenario_size") != len(ids): err(f"{i}: scenario_size {x.get('scenario_size')} != {len(ids)}")
for i, x in q.items():
    if i not in members and any(k in x for k in ["scenario_group", "scenario_index", "scenario_size"]): err(f"{i}: has scenario fields but is not in a set")
    o = old.get(i)
    if o:
        changed = [k for k in set(o) | set(x) if o.get(k) != x.get(k) and k not in {"scenario_group", "scenario_index", "scenario_size", "content_hash"}]
        if changed: err(f"{i}: unexpected changes {changed}")
cq = load("questions-classic.json")
if any("scenario_group" in x for x in cq): err("classic bank must not get scenario fields")
core = (ROOT / "quiz-core.js").read_text(encoding="utf-8")
if "expandScenarioSets" not in core: err("quiz-core.js lacks expandScenarioSets")
if "expandScenarioSets" not in (ROOT / "script.js").read_text(encoding="utf-8"): err("script.js does not call expandScenarioSets")
if not (ROOT / "tests/scenario-sets.test.cjs").exists(): err("tests/scenario-sets.test.cjs missing")
for f in ["quiz-core.js", "script.js", "styles.css", "index.html", "questions.json", "bank-manifest.json"]:
    if (ROOT / f).read_bytes() != (ROOT / "dist_static" / f).read_bytes(): err(f"dist_static/{f} not synced")
t0 = ROOT / "scratch/backup_handoff_03/quiz-core.test.cjs"
if t0.exists() and t0.read_bytes() != (ROOT / "tests/quiz-core.test.cjs").read_bytes(): err("tests/quiz-core.test.cjs must not change")
print("set members published:", sum(1 for i in members if i in q))
if errors:
    print(f"{len(errors)} problem(s):"); [print(" -", e) for e in errors[:80]]; sys.exit(1)
print("ALL CHECKS PASSED")
