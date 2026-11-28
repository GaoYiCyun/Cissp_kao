"""Acceptance check for handoff 11. Usage: python handoff/check_11_practice.py <domain 1-8 | all>"""
import collections, difflib, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
errors = []
def err(m): errors.append(m)
def load(p): return json.loads((ROOT / p).read_text(encoding="utf-8"))
SUB = {1: 13, 2: 6, 3: 10, 4: 3, 5: 6, 6: 5, 7: 15, 8: 5}
arg = sys.argv[1] if len(sys.argv) > 1 else "all"
domains = list(range(1, 9)) if arg == "all" else [int(arg)]
p = ROOT / "content/supplemental_practice_questions.json"
if not p.exists(): print("FAIL: content/supplemental_practice_questions.json missing"); sys.exit(1)
qs = load("content/supplemental_practice_questions.json")
ids = [q.get("id") for q in qs]
if len(ids) != len(set(ids)): err("duplicate ids")
allowed = {u.strip() for u in (ROOT / "handoff/02-verified-urls.txt").read_text(encoding="utf-8").splitlines() if u.strip()}
EN = ["q_en", "a_en", "b_en", "c_en", "d_en", "exp_en", "opt_a_exp_en", "opt_b_exp_en", "opt_c_exp_en", "opt_d_exp_en"]
ZHF = ["q", "a", "b", "c", "d", "exp", "opt_a_exp", "opt_b_exp", "opt_c_exp", "opt_d_exp"]
FILLER = re.compile(r"This is incorrect|This is a critical situation|requires immediate and careful consideration|What is the BEST answer\?", re.I)
HINT = re.compile(r"(^|[.?]\s+)Consider\b|,\s*considering\b|,\s*emphasizing\b", re.I)
LETTER = re.compile(r"[(（]\s*[A-D]\s*[)）]|\b(option|choice|answer)s? [A-D]\b|選項\s*[A-D]", re.I)
MAINLAND = re.compile(r"網絡|信息|數據|用戶(?!端)|軟件|硬件|服務器|默認|視頻|鏈接|接口|質量|(?<!演)算法|演演|(?<!程式)代碼|操作系統|存在.{0,10}問題")
cjk = re.compile(r"[一-鿿]")
existing = [x["q_en"] for x in load("questions.json") if x.get("source_bank") != "supplemental-ai-practice"] + \
           [x.get("q_en", "") for x in load("questions-classic.json")]
existing_norm = [re.sub(r"\W+", " ", e.lower())[:300] for e in existing if e]
for d in domains:
    lo = 3001 + (d - 1) * 50
    dq = [q for q in qs if lo <= q.get("id", 0) < lo + 50]
    if sorted(q["id"] for q in dq) != list(range(lo, lo + 50)): err(f"D{d}: ids must be exactly {lo}-{lo + 49} (have {len(dq)})")
    subs = collections.Counter(str(q.get("outline", "")) for q in dq)
    for s in range(1, SUB[d] + 1):
        if subs.get(f"{d}.{s}", 0) < 2: err(f"D{d}: outline {d}.{s} has {subs.get(f'{d}.{s}', 0)} questions (need >= 2)")
    for k in subs:
        if not re.fullmatch(rf"{d}\.(\d+)", k) or int(k.split(".")[1]) > SUB[d]: err(f"D{d}: invalid outline value '{k}'")
    letters = collections.Counter(q.get("ans") for q in dq)
    for L in "ABCD":
        if not 11 <= letters.get(L, 0) <= 14: err(f"D{d}: answer {L} appears {letters.get(L, 0)} times (need 11-14)")
    longest = 0; scen = 0
    for q in dq:
        i = q.get("id")
        if q.get("domain_id") != d: err(f"{i}: domain_id must be {d}")
        for f in EN + ZHF + ["ans"]:
            if not str(q.get(f, "")).strip(): err(f"{i}: empty {f}")
        if q.get("ans") not in list("ABCD"): err(f"{i}: bad ans"); continue
        s = q.get("q_en", "")
        if s.count("?") != 1: err(f"{i}: q_en must contain exactly one question mark")
        if len(s.split()) >= 40: scen += 1
        opts = [q.get(x + "_en", "") for x in "abcd"]
        if len({o.strip().lower() for o in opts}) != 4: err(f"{i}: duplicate options")
        if re.search(r"all of the above|none of the above|both [a-d] and", " ".join(opts), re.I): err(f"{i}: forbidden option wording")
        L = [len(o) for o in opts]; a = "ABCD".index(q["ans"])
        if L[a] > max(L[:a] + L[a + 1:]): longest += 1
        blob = " ".join(str(q.get(f, "")) for f in EN + ZHF)
        if FILLER.search(blob): err(f"{i}: filler text")
        if HINT.search(s): err(f"{i}: hint clause in stem")
        for f in ["exp", "exp_en"] + [f"opt_{k}_exp{x}" for k in "abcd" for x in ("", "_en")]:
            if LETTER.search(str(q.get(f, ""))): err(f"{i}: {f} refers to an option by letter"); break
        for f in ["q", "exp", "opt_a_exp"]:
            if not cjk.search(str(q.get(f, ""))): err(f"{i}: {f} must be Chinese")
        if re.search(r"\b(BEST|MOST|PRIMARY|PRIMARILY|FIRST|LEAST|NOT|GREATEST)\b", str(q.get("q", ""))):
            err(f"{i}: Chinese stem contains an English keyword (use 最佳／最主要／首先／最不 etc.)")
        if re.search(r"\b(implement|use|apply|address|adopt|choose|select|recommend|deploy|consider|do)\s+PRIMARY\?", s):
            err(f"{i}: grammar – use PRIMARILY (adverb) here")
        if len(q.get("exp_en", "")) < 150 or len(q.get("exp", "")) < 60:
            err(f"{i}: exp_en/exp too short – explain why the answer is best and why the others are weaker")
        m = MAINLAND.search(" ".join(str(q.get(f, "")) for f in ZHF))
        if m: err(f"{i}: mainland term '{m.group()}' in Chinese text")
        refs = q.get("references") or []
        if not refs or any(r not in allowed for r in refs): err(f"{i}: references must come from handoff/02-verified-urls.txt")
        norm = re.sub(r"\W+", " ", s.lower())[:300]
        best = max((difflib.SequenceMatcher(None, norm, e).ratio() for e in existing_norm if abs(len(e) - len(norm)) < 120), default=0)
        if best > 0.75: err(f"{i}: stem is too similar ({best:.2f}) to an existing book/bank question")
    if longest > 50 * 0.35: err(f"D{d}: correct answer is strictly the longest in {longest}/50 (> 35%)")
    if scen < 25: err(f"D{d}: only {scen}/50 scenario stems with >= 40 words (need about 60%, at least 25)")
    print(f"D{d}: {len(dq)} questions | outline {dict(sorted(subs.items()))} | answers {dict(letters)} | longest {longest} | scenario {scen}")
# bank-wide boilerplate / padding detection
sent_count = collections.Counter(); sent_dom = collections.defaultdict(set)
for q in qs:
    for f in EN:
        for sn in re.split(r"(?<=[.?!])\s+", str(q.get(f, ""))):
            sn = sn.strip()
            if len(sn) > 30 and not re.fullmatch(r"[A-Z][A-Za-z ()/-]{0,60}\.?", sn):
                sent_count[sn] += 1; sent_dom[sn].add((q["id"] - 3001) // 50 + 1)
for sn, n in sent_count.items():
    if n > 3 and set(domains) & sent_dom[sn]: err(f"boilerplate sentence repeated in {n} questions: '{sn[:70]}'")
PAD = re.compile(r"which might be suitable for other scenarios|This is the correct answer\.|While the correct answer is the best choice|other options have significant drawbacks", re.I)
for q in qs:
    if (q["id"] - 3001) // 50 + 1 not in domains: continue
    blob = json.dumps(q, ensure_ascii=False)
    if re.search(r"<[A-Za-z/][^>]*>", blob): err(f"{q['id']}: HTML/markup tag in text")
    if PAD.search(blob): err(f"{q['id']}: padding/boilerplate phrase")
# padding / templating detection (round 2)
ZW = re.compile("[​‌‍⁠﻿]")
PAREN = re.compile(r"\((which|though|although|but|assuming|commonly|often|especially|typically|this)\b[^)]*\)", re.I)
TAIL = re.compile(r"\.\s+(which|while|assuming|to ensure|focusing|especially|often|specifically|given|provided|keeping|in the current scope|although|though|but)\b[^.]*\.?$|\.\s+(This approach|It focuses|This is)\b", re.I)
prefix = collections.Counter(" ".join(q.get("q_en", "").split()[:10]).lower() for q in qs)
for q in qs:
    d0 = (q["id"] - 3001) // 50 + 1
    if d0 not in domains: continue
    i = q["id"]; blob = json.dumps(q, ensure_ascii=False)
    if ZW.search(blob): err(f"{i}: zero-width characters")
    if re.search(r"Corp_[0-9a-f]{4,}", blob): err(f"{i}: generated placeholder organization name")
    if prefix[" ".join(q.get("q_en", "").split()[:10]).lower()] > 3: err(f"{i}: stem opening shared by more than 3 questions (templated)")
    for k in "abcd":
        o = str(q.get(k + "_en", ""))
        if PAREN.search(o) or TAIL.search(o) or len(re.findall(r"[.!?]\s+[A-Z][a-z]+ [a-z]+", o)) >= 1: err(f"{i}: option {k.upper()} carries an appended clause/commentary: '{o[-60:]}'")
    if re.search(r"(In the financial industry|The organization operates|Due to (strict )?(budget|regulatory)|The enterprise operates within)[^?]*\.\s*$", q.get("q_en", "")): err(f"{i}: stem ends with a generic appended context sentence")
pub = {x["id"]: x for x in load("questions.json")}
for q in qs:
    if (q["id"] - 3001) // 50 + 1 not in domains: continue
    x = pub.get(q["id"])
    if not x: err(f"{q['id']}: not published"); continue
    if x.get("source_bank") != "supplemental-ai-practice": err(f"{q['id']}: wrong source_bank")
    if x.get("ans") != q["ans"]: err(f"{q['id']}: published answer differs")
if "supplemental-ai-practice" not in (ROOT / "script.js").read_text(encoding="utf-8"): err("script.js lacks the AI practice label")
if errors:
    print(f"{len(errors)} problem(s):"); [print(" -", e) for e in errors[:80]]; sys.exit(1)
print("ALL CHECKS PASSED")
