"""Acceptance check for handoff 04. Run from repo root: python handoff/check_04_currency_audit.py"""
import json, re, sys, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
errors = []
def err(m): errors.append(m)
p = ROOT / "content/currency_audit.json"
if not p.exists(): print("FAIL: content/currency_audit.json missing"); sys.exit(1)
audit = json.loads(p.read_text(encoding="utf-8"))
bank = {x["id"] for x in json.loads((ROOT / "questions.json").read_text(encoding="utf-8"))}
reviewed = audit.get("reviewed_ids", [])
if set(reviewed) != bank: err(f"reviewed_ids must cover all {len(bank)} ids exactly (missing {len(bank - set(reviewed))}, extra {len(set(reviewed) - bank)})")
SEV = {"answer_wrong_now", "outdated_detail", "out_of_outline", "minor"}
cjk = re.compile(r"[一-鿿]")
seen = set()
for it in audit.get("items", []):
    i = it.get("id")
    if i not in bank: err(f"{i}: not a published id"); continue
    if i in seen: err(f"{i}: duplicate item")
    seen.add(i)
    sev = it.get("severity")
    if sev not in SEV: err(f"{i}: bad severity {sev}")
    for f in ["topic", "issue_en", "issue_zh"]:
        if not str(it.get(f, "")).strip(): err(f"{i}: empty {f}")
    if sev != "minor":
        if not str(it.get("note_en", "")).startswith("2024 update:"): err(f"{i}: note_en must start with '2024 update:'")
        if not str(it.get("note_zh", "")).startswith("2024 補充："): err(f"{i}: note_zh must start with '2024 補充：'")
        if not cjk.search(it.get("note_zh", "")): err(f"{i}: note_zh must be Chinese")
    if not isinstance(it.get("book_answer_still_correct"), bool): err(f"{i}: book_answer_still_correct must be true/false")
    if sev == "answer_wrong_now" and it.get("book_answer_still_correct"): err(f"{i}: answer_wrong_now but book_answer_still_correct is true")
    if re.search(r"This is incorrect|requires immediate and careful consideration", json.dumps(it, ensure_ascii=False), re.I): err(f"{i}: filler text")
c = collections.Counter(it.get("severity") for it in audit.get("items", []))
print("reviewed:", len(set(reviewed)), "/", len(bank), "| severities:", dict(c))
if errors:
    print(f"{len(errors)} problem(s):"); [print(" -", e) for e in errors[:80]]; sys.exit(1)
print("ALL CHECKS PASSED")
