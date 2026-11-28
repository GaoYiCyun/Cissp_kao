"""Acceptance check for handoff 01. Run from repo root: python handoff/check_01_rewrites.py"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
errors = []
def err(msg): errors.append(msg)
items = json.loads((ROOT/"handoff/20261008-01-rewrite-excluded.items.json").read_text(encoding="utf-8"))
ids = [str(i["id"]) for i in items]
path = ROOT/"content/official_bank_rewrites.json"
if not path.exists():
    print("FAIL: content/official_bank_rewrites.json missing"); sys.exit(1)
rw = json.loads(path.read_text(encoding="utf-8"))
cjk = re.compile(r"[一-鿿]")
bad_phrase = re.compile(r"select all|all of the above|none of the above|both of the|choose (two|three)|\bmatch\b", re.I)
missing = [i for i in ids if i not in rw]
if missing: err(f"missing rewrites: {missing}")
for k, r in rw.items():
    if k not in ids: err(f"{k}: not in the handoff list"); continue
    for f in ["q_en","a_en","b_en","c_en","d_en","ans","exp_en","q_zh","a_zh","b_zh","c_zh","d_zh","exp_zh","rewrite_method","rewrite_note"]:
        if not str(r.get(f,"")).strip(): err(f"{k}: empty {f}")
    if r.get("ans") not in list("ABCD"): err(f"{k}: ans must be one of A-D")
    if r.get("rewrite_method") not in ["not_question","single_best","split_concept","matching_to_single"]: err(f"{k}: bad rewrite_method")
    opts = [r.get(x+"_en","").strip().lower() for x in "abcd"]
    if len(set(opts)) != 4: err(f"{k}: duplicate English options")
    if bad_phrase.search(" ".join([r.get("q_en","")]+opts)): err(f"{k}: contains multi-select / matching / all-of-the-above wording")
    for f in ["q_zh","a_zh","b_zh","c_zh","d_zh","exp_zh"]:
        if r.get(f) and not cjk.search(r[f]) and not re.fullmatch(r"[A-Za-z0-9 .,/()+\-]+", r[f]): err(f"{k}: {f} not Chinese")
    if not cjk.search(r.get("q_zh","")) or not cjk.search(r.get("exp_zh","")): err(f"{k}: q_zh/exp_zh must be Chinese")
    if len(r.get("exp_en","")) < 120: err(f"{k}: exp_en too short (explain correct + other options)")
    m = r.get("rewrite_method")
    if m == "not_question" and not re.search(r"\b(NOT|EXCEPT|LEAST)\b", r.get("q_en","")): err(f"{k}: not_question should use NOT/EXCEPT/LEAST in capitals")
lens = []
for k, r in rw.items():
    if r.get("ans") in list("ABCD"):
        L = [len(r[x+"_en"]) for x in "abcd"]; a = "ABCD".index(r["ans"])
        lens.append(L[a] > max(L[:a]+L[a+1:]))
if lens and sum(lens)/len(lens) > 0.45: err(f"correct answer is strictly the longest option in {sum(lens)}/{len(lens)} rewrites (>45%)")
q = json.loads((ROOT/"questions.json").read_text(encoding="utf-8"))
pub = {str(x["id"]): x for x in q}
for k in rw:
    x = pub.get(k)
    if not x: err(f"{k}: not published in questions.json"); continue
    if "rewritten_single_answer" not in x.get("quality_flags", []): err(f"{k}: missing quality flag rewritten_single_answer")
    if x["ans"] != rw[k]["ans"]: err(f"{k}: published answer differs from rewrite")
dist = json.loads((ROOT/"dist_static/questions.json").read_text(encoding="utf-8"))
if dist != q: err("dist_static/questions.json differs from questions.json")
rep = json.loads((ROOT/"content/official_bank_build_report.json").read_text(encoding="utf-8"))
left = [e["id"] for e in rep["excluded"]]
print(f"rewrites: {len(rw)}/62, still excluded: {left}")
if errors:
    print(f"{len(errors)} problem(s):"); [print(" -", e) for e in errors[:80]]; sys.exit(1)
print("ALL CHECKS PASSED")
