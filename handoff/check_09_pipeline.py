"""Acceptance check for handoff 09. Run from repo root: python handoff/check_09_pipeline.py"""
import hashlib, json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.export_static_review import digest
errors = []
def err(m): errors.append(m)
def load(p): return json.loads((ROOT / p).read_text(encoding="utf-8"))
B = ROOT / "scratch/backup_handoff_09"
ADDED = {"image", "content_status", "quality_flags", "scenario_group", "scenario_index", "scenario_size"}

# A. sources restored
for p, is_list in [("content/static_questions_source.json", True), ("content/official_practice_tests_3rd_clean_en.json", True),
                   ("content/official_practice_tests_3rd_translated.json", True), ("content/editorial_revisions.json", False)]:
    d = load(p); items = d if is_list else list(d.values())
    leaked = sorted({k for x in items for k in x if k in ADDED})
    if leaked: err(f"{p}: still contains build-only fields {leaked}")
lr = load("content/legacy_review.json")
bad = [str(x["id"]) for x in load("content/static_questions_source.json") if lr.get(str(x["id"]), {}).get("source_hash") not in (None, digest(x))]
if bad: err(f"static_questions_source.json: {len(bad)} items do not match legacy source_hash: {bad[:20]}")

# B. build must not write sources; must be reproducible
src_files = sorted(p for p in (ROOT / "content").glob("*.json") if p.name != "official_bank_build_report.json")
before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in src_files}
outs = ["questions.json", "questions-classic.json", "bank-manifest.json", "bank-manifest-classic.json", "index.html"]
r1 = subprocess.run([sys.executable, "scripts/update_all_stores.py"], cwd=ROOT, capture_output=True, text=True)
if r1.returncode: err(f"build failed: {r1.stderr[-500:]}")
first = {o: (ROOT / o).read_bytes() for o in outs}
r2 = subprocess.run([sys.executable, "scripts/update_all_stores.py"], cwd=ROOT, capture_output=True, text=True)
second = {o: (ROOT / o).read_bytes() for o in outs}
for o in outs:
    if first[o] != second[o]: err(f"{o}: build is not reproducible (differs between two runs)")
after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in src_files}
changed = [n for n in before if before[n] != after.get(n)]
if changed: err(f"build modified source files: {changed}")
rc = subprocess.run([sys.executable, "scripts/update_all_stores.py", "--check"], cwd=ROOT, capture_output=True, text=True)
if rc.returncode: err(f"--check failed right after a build: {rc.stdout[-300:]} {rc.stderr[-300:]}")
if "handoff/work" in (ROOT / "scripts/update_all_stores.py").read_text(encoding="utf-8"): err("update_all_stores.py must not read handoff/work")

# compare with deployed baseline (ignoring content_hash)
for name in ["questions.json", "questions-classic.json"]:
    def norm(x, baseline=False):
        y = {k: v for k, v in x.items() if k != "content_hash"}
        flags = sorted(y.get("quality_flags", []))
        # accepted fix: these had figure_attached without an image in the deployed baseline
        if baseline and x["id"] in (737, 738, 924) and "figure_attached" in flags and not x.get("image"): flags.remove("figure_attached")
        y["quality_flags"] = flags
        return y
    new = {x["id"]: norm(x) for x in load(name)}
    old = {x["id"]: norm(x, True) for x in json.loads((B / name).read_text(encoding="utf-8"))}
    if set(new) != set(old): err(f"{name}: id set differs (+{sorted(set(new)-set(old))[:10]} -{sorted(set(old)-set(new))[:10]})")
    diffs = [(i, sorted(f for f in set(new[i]) | set(old[i]) if new[i].get(f) != old[i].get(f))) for i in new if i in old and new[i] != old[i]]
    if diffs: err(f"{name}: {len(diffs)} questions differ from the deployed baseline, e.g. {diffs[:8]}")
    for x in load(name):
        if x["content_hash"] != load("bank-manifest.json" if name == "questions.json" else "bank-manifest-classic.json")["question_hashes"][str(x["id"])]:
            err(f"{name}: manifest hash mismatch for {x['id']}"); break
for f in ["questions.json", "questions-classic.json", "bank-manifest.json", "bank-manifest-classic.json", "index.html"]:
    if (ROOT / f).read_bytes() != (ROOT / "dist_static" / f).read_bytes(): err(f"dist_static/{f} not synced")

# C/D. CI and README
ci = (ROOT / ".github/workflows/static-check.yml").read_text(encoding="utf-8")
for needle in ["update_all_stores.py --check", "scenario-sets.test.cjs", "test_update_all_stores"]:
    if needle not in ci: err(f"CI workflow lacks: {needle}")
if "build_static_question_bank.py --check" in ci: err("CI still runs build_static_question_bank.py --check")
readme = (ROOT / "README.md").read_text(encoding="utf-8")
for needle in ["update_all_stores.py", "wrangler deploy", "questions-classic.json", "figures/"]:
    if needle not in readme: err(f"README lacks: {needle}")
if not (ROOT / "tests/test_update_all_stores.py").exists(): err("tests/test_update_all_stores.py missing")
if errors:
    print(f"{len(errors)} problem(s):"); [print(" -", e) for e in errors[:60]]; sys.exit(1)
print("ALL CHECKS PASSED")
