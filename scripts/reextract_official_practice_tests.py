"""
Re-extract the CISSP Official (ISC)2 Practice Tests (3rd ed) question bank from the PDF text layer.

Requires poppler's pdftotext. Run from the repo root:
    pdftotext      "CISSP/<book>.pdf" build/opt.txt
    pdftotext -layout "CISSP/<book>.pdf" build/opt_layout.txt
    python scripts/reextract_official_practice_tests.py build

Writes build/clean_en.json; scripts/update_all_stores.py consumes the converted
content/official_practice_tests_3rd_clean_en.json. The previous pypdf-based extractor
split words ("WP A2", "organiza - tion"), dropped options that were laid out inline,
glued scenario text onto the previous question's option D, and misaligned three
answers at chapter boundaries; this version anchors each chapter on the existing
English stems and parses answers sequentially.
"""
import os, sys
os.chdir(sys.argv[1] if len(sys.argv) > 1 else ".")
EN_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "content", "official_practice_tests_3rd_en.json")

# ---- answers
import re,json
L=open("opt.txt",encoding="utf-8").read().split("\n")
txt="\n".join(L)
# answer section starts at line 29123
lines=txt.split("\n")
ans_start=sum(len(l)+1 for l in lines[:29122])
A=txt[ans_start:]
heads=[r"Chapter 1: Security and Risk\s*\nManagement",r"Chapter 2: Asset Security \(Domain 2\)",r"Chapter 3: Security Architecture and\s*\nEngineering",r"Chapter 4: Communication and Network\s*\nSecurity",r"Chapter 5: Identity and Access\s*\nManagement",r"Chapter 6: Security Assessment and\s*\nTesting",r"Chapter 7: Security Operations",r"Chapter 8: Software Development\s*\nSecurity",r"Chapter 9: Practice Test 1",r"Chapter 10: Practice Test 2",r"Chapter 11: Practice Test 3",r"Chapter 12: Practice Test 4"]
pos=[]
for h in heads:
    m=None
    for mm in re.finditer(h,A):
        if re.match(r"[^\n]*(\n[^\n]*)?\n\s*1\.", A[mm.end():mm.end()+120]) or re.match(r"\s*\n?\s*1\.",A[mm.end():]) :
            m=mm;break
    if not m: print("miss",h); pos.append(None); continue
    pos.append(m.start())
print(pos)
pos.append(len(A))
counts=[100]*8+[125]*4
ans={}
for ci in range(12):
    seg=A[pos[ci]:pos[ci+1]]
    p=0; N=counts[ci]
    for n in range(1,N+1):
        m=re.compile(rf"(?m)^\s*{n}\.\s*\n?\s*").search(seg,p)
        if not m: print("ch",ci+1,"miss",n); continue
        # next
        nxt=re.compile(rf"(?m)^\s*{n+1}\.\s").search(seg,m.end()) if n<N else None
        body=seg[m.end(): nxt.start() if nxt else len(seg)]
        km=re.match(r"\s*([A-H](?:\s*,\s*[A-H])*)\.\s",body)
        key=km.group(1).replace(" ","") if km else ""
        ans[(ci+1,n)]=dict(key=key,body=re.sub(r"\s+"," ",body).strip())
        p=m.end()
json.dump({f"{k[0]}-{k[1]}":v for k,v in ans.items()},open("ans_pdftotext.json","w"),ensure_ascii=False)
print(len(ans))

# ---- questions
import re,json
L=open("opt_layout.txt",encoding="utf-8").read().split("\n")
L=L[420:13328]
foot=re.compile(r"(■|^\s*\d{1,3}\s*$|^\s*Chapter\s+\d+\s*$|^\s*\d{1,3}\s+Chapter)")
EN={(x['chapter'],x['question_number']):x['q_en'] for x in json.load(open(EN_JSON))}
norm=lambda t: re.sub(r'[^a-z0-9]','',t.lower())
counts=[100]*8+[125]*4
starts=[]; i=0
firstfoot={}
for idx,l in enumerate(L):
    m=re.search(r"Chapter\s+(\d+)\s+■",l)
    if m: firstfoot.setdefault(int(m.group(1)),idx)
for ci,N in enumerate(counts):
    if ci>0:
        anchor=norm(EN[(ci+1,1)])[:25]
        j=i
        while not (re.match(r"^\s{0,30}1\.\s+",L[j]) and norm(L[j]).startswith("1"+anchor[:12])): j+=1
        i=j
    for n in range(1,N+1):
        pat=re.compile(rf"^\s{{0,30}}{n}\.\s+[A-Z“\"‘(0-9a-z]")
        while i<len(L) and not pat.match(L[i]): i+=1
        if i>=len(L): print("miss",ci+1,n); break
        starts.append((ci+1,n,i)); i+=1
print(len(starts))
out={}
for k,(ch,n,s) in enumerate(starts):
    e=starts[k+1][2] if k+1<len(starts) else len(L)
    block=[l for l in L[s:e] if not foot.search(l)]
    text="\n".join(block)
    text=re.sub(rf"^\s*{n}\.\s+","",text)
    parts=re.split(r"\n\s*([A-H])\.\s+",text)
    stem=parts[0]; opts={}
    for j in range(1,len(parts)-1,2): opts[parts[j]]=parts[j+1]
    clean=lambda t: re.sub(r"\s+"," ",t.replace("\xad","")).strip()
    out[f"{ch}-{n}"]=dict(stem=clean(stem),opts={k:clean(v) for k,v in opts.items()})
json.dump(out,open("q_layout.json","w"),ensure_ascii=False,indent=0)
import collections
print(collections.Counter(len(v["opts"]) for v in out.values()))

# ---- merge & clean
import json,re
ql=json.load(open("q_layout.json"))
ans=json.load(open("ans_pdftotext.json"))
en=json.load(open(EN_JSON))
JUNK=[r"Chapple\d+_\w+\.indd\s*\d*\s*(\d\d-\d\d-\d{4}\s*\d\d:\d\d:\d\d)?", r"\bChapter Practice Test \d\b.*$", r"\s+Chapter\s*$"]
def dejunk(s):
    for j in JUNK: s=re.sub(j,"",s)
    return re.sub(r"\s+"," ",s).strip()
SC_START=[r"For questions? \d+\s*[–-]\s*\d+", r"Using the following table and your knowledge", r"Use your knowledge of Kerberos authentication", r"Ben['’]s organization is adopting biometric"]
scen={}  # (ch, qnum) -> text
out={}
for x in en:
    ch,n=x["chapter"],x["question_number"]; k=f"{ch}-{n}"
    p=ql[k]; opts={kk:dejunk(v) for kk,v in p["opts"].items()}
    stem=dejunk(p["stem"])
    if opts:
        lk=sorted(opts)[-1]; last=opts[lk]
        for sp in SC_START:
            m=re.search(sp,last)
            if m:
                text=last[m.start():].strip(); opts[lk]=last[:m.start()].strip()
                r=re.search(r"(\d+)\s*[–-]\s*(\d+)",text)
                a,b=int(r.group(1)),int(r.group(2))
                for qn in range(a,b+1): scen[(ch,qn)]=text
                break
    out[k]=dict(stem=stem,opts=opts)
# answers
def clean_exp(b):
    b=re.sub(r"\d{3}\s+Appendix\s*■?\s*Answers","",b)
    b=re.sub(r"Appendix\s+\d{3}\s*■\s*Answers","",b)
    b=re.sub(r"Chapter \d+: [A-Za-z ,]+\(Domain \d\)\s*$","",b)
    b=re.sub(r"Appendix\s*■\s*Answers\s*\d{0,3}","",b)
    b=re.sub(r"Chapter \d+: [A-Z][A-Za-z ,]+?(\(Domain \d\))?\s+\d{3}\b","",b)
    b=re.sub(r"Chapter \d+: Practice Test \d\s+\d{3}\b","",b)
    b=b.replace("\xad","").replace("■■","•")
    return re.sub(r"\s+"," ",b).strip()
res=[]
for x in en:
    ch,n=x["chapter"],x["question_number"]; k=f"{ch}-{n}"
    a=ans[k]; key=a["key"] or ("B" if k=="3-31" else "")
    body=re.sub(r"^[A-H](\s*,\s*[A-H])*\.\s*","",a["body"])
    body=re.split(r"\bIndex\b\s+(Numbers|A\b|access)",body)[0] if k=="12-125" else body
    o=out[k]
    res.append(dict(id=x["id"],chapter=ch,question_number=n,stem=o["stem"],opts=o["opts"],key=key,exp=clean_exp(body),scenario=scen.get((ch,n),"")))
json.dump(res,open("clean_en.json","w"),ensure_ascii=False,indent=1)
print(len(res),"scenario qs",sum(1 for r in res if r["scenario"]),"sets",len(set(scen.values())))
# --- dehyphenate line-break hyphens
T=open("opt.txt",encoding="utf-8").read().replace("\xad","")
vocab=set(w.lower() for w in re.findall(r"[A-Za-z]+",re.sub(r"\w+-\s*\n\s*\w+"," ",T)))
hyph=set(w.lower() for w in re.findall(r"[A-Za-z]+-[A-Za-z]+",T))
stats={"join":0,"keep":0}
def dh(s):
    def f(m):
        a,b=m.group(1),m.group(2)
        if (a+b).lower() in vocab: stats["join"]+=1; return a+b
        if f"{a}-{b}".lower() in hyph: stats["keep"]+=1; return f"{a}-{b}"
        stats["join"]+=1; return a+b
    s=re.sub(r"([A-Za-z]+)- ([a-z]+)",f,s)
    s=re.sub(r"(\d+)- (\d+)",r"\1-\2",s).replace("Bit- Locker","BitLocker")
    return s
for x in res:
    x["stem"]=dh(x["stem"]); x["exp"]=dh(x["exp"]); x["scenario"]=dh(x["scenario"])
    x["opts"]={k:dh(v) for k,v in x["opts"].items()}
json.dump(res,open("clean_en.json","w"),ensure_ascii=False,indent=1)
print(stats)
