"""Acceptance check for handoff 06. Run from repo root: python handoff/check_06_currency_notes.py"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
errors = []
def err(m): errors.append(m)
def load(p): return json.loads((ROOT / p).read_text(encoding="utf-8"))
audit = load("content/currency_audit.json")
items = {it["id"]: it for it in audit["items"]}
for i in [215, 278, 337, 406, 417, 453, 2015]:
    if i in items: err(f"{i}: should have been removed from items")
if 993 not in items: err("993: missing item")
elif "800-63" not in items[993].get("note_en", ""): err("993: note_en should cite NIST SP 800-63B")
for i in [354, 664, 1155, 1156, 1224]:
    it = items.get(i)
    if not it: err(f"{i}: item missing"); continue
    for f in ["note_en", "note_zh", "issue_en", "issue_zh"]:
        if re.search(r"SSL[^.。]{0,60}RFC ?8996|RFC ?8996[^.。]{0,40}SSL", it.get(f, "")) and "7568" not in it.get(f, ""):
            err(f"{i}: {f} still attributes SSL deprecation to RFC 8996")
    if "7568" not in it.get("note_en", ""): err(f"{i}: note_en should cite RFC 7568 for SSL 3.0")

q = {x["id"]: x for x in load("questions.json")}
before = ROOT / "scratch/backup_handoff_06/questions.json"
old = {x["id"]: x for x in json.loads(before.read_text(encoding="utf-8"))} if before.exists() else None
noted = {i for i, it in items.items() if it.get("note_zh", "").strip()}
for i in noted:
    x = q.get(i)
    if not x: err(f"{i}: not published"); continue
    if not x["exp"].rstrip().endswith(items[i]["note_zh"].strip()): err(f"{i}: exp does not end with note_zh")
    if not x["exp_en"].rstrip().endswith(items[i]["note_en"].strip()): err(f"{i}: exp_en does not end with note_en")
    if "currency_note_2024" not in x.get("quality_flags", []): err(f"{i}: missing quality flag")
if old is not None:
    if set(old) != set(q): err("published id set changed")
    for i in old:
        if i == 2015: continue
        a, b = old[i], q[i]
        allowed = {"exp", "exp_en", "detailed_exp", "quality_flags", "content_hash"} if i in noted else {"content_hash"}
        diff = [f for f in set(a) | set(b) if a.get(f) != b.get(f) and f not in allowed]
        if diff: err(f"{i}: unexpected field changes {diff}")
s = {x["id"]: x for x in load("content/supplemental_2024_questions.json")}[2015]
blob = json.dumps(s, ensure_ascii=False)
if re.search(r"\bJAB\b|Joint Authorization Board|P-ATO|聯合授權委員會", blob): err("2015: still mentions JAB / P-ATO")
if s["ans"] != "C": err("2015: ans must remain C")
for name in ["questions.json", "bank-manifest.json", "questions-classic.json", "bank-manifest-classic.json"]:
    if (ROOT / name).exists() and (ROOT / name).read_bytes() != (ROOT / "dist_static" / name).read_bytes(): err(f"dist_static/{name} not synced")
cq = load("questions-classic.json")
if any("currency_note_2024" in x.get("quality_flags", []) for x in cq): err("classic bank must not get currency notes")
print("annotated:", len(noted))
if errors:
    print(f"{len(errors)} problem(s):"); [print(" -", e) for e in errors[:80]]; sys.exit(1)
print("ALL CHECKS PASSED")
