"""Acceptance check for handoff 02. Run from repo root: python handoff/check_02_new_topics.py"""
import json, re, sys, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
errors = []
def err(m): errors.append(m)
QUOTA = {"SBOM":3,"Supply chain hardware (silicon root of trust / PUF)":2,"NIST CSF 2.0":3,"Cyber insurance":2,"AI risk":3,
 "FedRAMP":2,"SASE":2,"Zero trust":3,"OT/ICS":2,"Key rotation":2,"Quantum key distribution":2,"SD-WAN / VPC":3,
 "Passwordless / FIDO2":3,"PDP / PEP":2,"Service account management":2,"Red / blue / purple team":3,"MFA fatigue":2,
 "UEBA":2,"Cloud backup and DR communications":2,"SCA / IAST":3,"Scaled Agile (SAFe)":2}
DOMAIN = {"SBOM":1,"Supply chain hardware (silicon root of trust / PUF)":1,"NIST CSF 2.0":1,"Cyber insurance":1,"AI risk":1,"FedRAMP":1,
 "SASE":3,"Zero trust":3,"OT/ICS":3,"Key rotation":3,"Quantum key distribution":3,"SD-WAN / VPC":4,"Passwordless / FIDO2":5,
 "PDP / PEP":5,"Service account management":5,"Red / blue / purple team":6,"MFA fatigue":7,"UEBA":7,
 "Cloud backup and DR communications":7,"SCA / IAST":8,"Scaled Agile (SAFe)":8}
p = ROOT/"content/supplemental_2024_questions.json"
if not p.exists(): print("FAIL: content/supplemental_2024_questions.json missing"); sys.exit(1)
qs = json.loads(p.read_text(encoding="utf-8"))
cjk = re.compile(r"[一-鿿]")
if len(qs) != 50: err(f"expected 50 questions, got {len(qs)}")
if sorted(q.get("id") for q in qs) != list(range(2001, 2051)): err("ids must be exactly 2001..2050")
topics = collections.Counter(q.get("topic") for q in qs)
for t, n in QUOTA.items():
    if topics.get(t, 0) != n: err(f"topic '{t}': expected {n}, got {topics.get(t,0)}")
for t in topics:
    if t not in QUOTA: err(f"unknown topic '{t}'")
EN = ["q_en","a_en","b_en","c_en","d_en","exp_en","opt_a_exp_en","opt_b_exp_en","opt_c_exp_en","opt_d_exp_en"]
ZH = ["q","a","b","c","d","exp","opt_a_exp","opt_b_exp","opt_c_exp","opt_d_exp"]
longest = 0; stems = set()
for q in qs:
    i = q.get("id")
    for f in EN+ZH+["ans"]:
        if not str(q.get(f,"")).strip(): err(f"{i}: empty {f}")
    for f in ["q","exp","opt_a_exp"]:
        if q.get(f) and not cjk.search(q[f]): err(f"{i}: {f} must be Chinese")
    if q.get("ans") not in list("ABCD"): err(f"{i}: ans must be A-D")
    if DOMAIN.get(q.get("topic")) != q.get("domain_id"): err(f"{i}: domain_id should be {DOMAIN.get(q.get('topic'))}")
    s = q.get("q_en","")
    if len(s.split()) < 40: err(f"{i}: q_en has {len(s.split())} words (<40)")
    if not re.search(r"\b(BEST|MOST|FIRST|PRIMARY|PRIMARILY|LEAST|NOT|GREATEST)\b", s): err(f"{i}: q_en needs a capitalized BEST/MOST/FIRST/PRIMARY/LEAST/NOT")
    opts = [q.get(x+"_en","") for x in "abcd"]
    if len(set(o.strip().lower() for o in opts)) != 4: err(f"{i}: duplicate options")
    if re.search(r"all of the above|none of the above|both [a-d] and", " ".join(opts), re.I): err(f"{i}: forbidden option wording")
    if q.get("ans") in list("ABCD"):
        L = [len(o) for o in opts]; a = "ABCD".index(q["ans"])
        if L[a] > max(L[:a]+L[a+1:]): longest += 1
    refs = q.get("references") or []
    if not refs or not all(str(r).startswith("https://") for r in refs): err(f"{i}: references must be https URLs")
    key = re.sub(r"\W","",s.lower())[:80]
    if key in stems: err(f"{i}: duplicate stem"); stems.add(key)
    stems.add(key)
FILLER = re.compile(r"This is incorrect|This is a critical situation|What is the BEST answer\?|requires immediate and careful consideration", re.I)
LETTER_REF = re.compile(r"[(（]\s*[A-D]\s*[)）]|\b(option|choice|answer)s? [A-D]\b|選項\s*[A-D]", re.I)
HINT = re.compile(r"(^|[.?]\s+)Consider\b|,\s*considering\b|,\s*emphasizing\b", re.I)
for q in qs:
    if HINT.search(q.get("q_en", "")): err(f"{q.get('id')}: q_en contains a generic 'Consider…/considering…' hint clause")
ALLOWED = {u.strip() for u in (ROOT/"handoff/02-verified-urls.txt").read_text(encoding="utf-8").splitlines() if u.strip()}
for q in qs:
    i = q.get("id")
    for f in EN + ZH:
        if FILLER.search(str(q.get(f, ""))): err(f"{i}: filler/padding text in {f}")
    for f in ["exp", "exp_en"] + [f"opt_{k}_exp{s}" for k in "abcd" for s in ("", "_en")]:
        if LETTER_REF.search(str(q.get(f, ""))): err(f"{i}: {f} refers to an option by letter (breaks when options are shuffled)")
    for r in q.get("references") or []:
        if r not in ALLOWED: err(f"{i}: reference not in handoff/02-verified-urls.txt: {r}")
if longest > 50*0.35: err(f"correct answer is strictly the longest option in {longest}/50 (>35%)")
ans = collections.Counter(q.get("ans") for q in qs)
for L in "ABCD":
    if not 10 <= ans.get(L,0) <= 15: err(f"answer letter {L}: {ans.get(L,0)} (must be 10-15)")
pub = {x["id"]: x for x in json.loads((ROOT/"questions.json").read_text(encoding="utf-8"))}
for q in qs:
    x = pub.get(q.get("id"))
    if not x: err(f"{q.get('id')}: not published"); continue
    if x.get("source_bank") != "supplemental-2024-outline": err(f"{q['id']}: wrong source_bank")
    if x.get("ans") != q.get("ans"): err(f"{q['id']}: published ans differs")
    if not x.get("domain","").startswith(f"Domain {q.get('domain_id')}:"): err(f"{q['id']}: wrong domain string")
    if "ai_generated_2024_outline" not in x.get("quality_flags", []): err(f"{q['id']}: missing quality flag")
    if not all(x.get(f"opt_{k}_exp") for k in "abcd"): err(f"{q['id']}: published opt_x_exp empty")
if json.loads((ROOT/"dist_static/questions.json").read_text(encoding="utf-8")) != list(pub.values()): err("dist_static/questions.json differs")
js = (ROOT/"script.js").read_text(encoding="utf-8")
if "supplemental-2024-outline" not in js: err("script.js does not label supplemental questions")
if (ROOT/"dist_static/script.js").read_text(encoding="utf-8") != js: err("dist_static/script.js not synced")
print("topics:", dict(topics)); print("answer letters:", dict(ans), "| correct-is-longest:", longest)
if errors:
    print(f"{len(errors)} problem(s):"); [print(" -", e) for e in errors[:80]]; sys.exit(1)
print("ALL CHECKS PASSED")
