"""驗證 19 雙模型審核結果檔的格式與可套用性。

用法：
  python -I -X utf8 handoff/check_19_findings.py gpt 007    # 驗一批（reviewer 為 gpt 或 gemini）
  python -I -X utf8 handoff/check_19_findings.py gpt --all  # 驗全部已產出的批次，並印出彙總
結束碼：0 全部通過；1 有錯誤。
"""
import collections
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent / "19-review"
SEVERITY = {
    "meaning": "major", "negation": "major", "omission": "major", "distinction": "major",
    "answer_mismatch": "major", "term_error": "major",
    "mainland_term": "minor", "terminology": "minor", "fluency": "minor", "untranslated": "minor",
    "source_note": "minor",
    "ambiguity": "major", "figure": "major",
}
RANK = {"ok": 0, "minor": 1, "major": 2}


def check(reviewer, nnn, stats):
    errors = []
    batch = json.loads((BASE / "batches" / f"batch-{nnn}.json").read_text(encoding="utf-8"))
    fpath = BASE / "findings" / reviewer / f"batch-{nnn}.findings.json"
    if not fpath.exists():
        return [f"缺少 {fpath.name}"]
    try:
        found = json.loads(fpath.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"{fpath.name} 不是合法 JSON：{e}"]
    src = {it["id"]: it for it in batch["items"]}
    got = [it.get("id") for it in found.get("items", [])]
    if got != [it["id"] for it in batch["items"]]:
        missing = sorted(set(src) - set(got))
        extra = sorted(set(got) - set(src))
        errors.append(f"題號不符或順序不同；缺 {missing[:10]} 多 {extra[:10]}")
    for it in found.get("items", []):
        qid = it.get("id")
        if qid not in src:
            continue
        fields = src[qid]["fields"]
        issues = it.get("issues")
        if not isinstance(issues, list):
            errors.append(f"id={qid} issues 不是陣列")
            continue
        worst = "ok"
        spans = collections.defaultdict(list)
        for k, iss in enumerate(issues):
            tag = f"id={qid} issue#{k}"
            f, t, sev = iss.get("field"), iss.get("type"), iss.get("severity")
            if t == "figure" and f == "image":
                if "image" not in src[qid]:
                    errors.append(f"{tag} 本題沒有圖片，不能回報 figure")
                if not (iss.get("reason") or "").strip():
                    errors.append(f"{tag} 缺少 reason")
                stats["type:figure"] += 1
                worst = "major"
                continue
            if f not in fields:
                errors.append(f"{tag} field={f!r} 不在本題欄位中")
                continue
            if t not in SEVERITY:
                errors.append(f"{tag} type={t!r} 不合法")
                continue
            if sev != SEVERITY[t]:
                errors.append(f"{tag} type={t} 的 severity 應為 {SEVERITY[t]}")
            if not (iss.get("reason") or "").strip():
                errors.append(f"{tag} 缺少 reason")
            stats["type:" + t] += 1
            worst = max(worst, sev if sev in RANK else "ok", key=RANK.get)
            if t == "source_note" or (t == "figure" and not iss.get("current")):
                continue
            cur, rep = iss.get("current", ""), iss.get("replacement", "")
            zh = fields[f]["zh"]
            n = zh.count(cur) if cur else 0
            if n != 1:
                errors.append(f"{tag} current 在 {f} 中出現 {n} 次（必須剛好 1 次）：{cur[:40]!r}")
                continue
            if not rep or rep == cur:
                errors.append(f"{tag} replacement 為空或與 current 相同")
            start = zh.index(cur)
            for s, e in spans[f]:
                if start < e and s < start + len(cur):
                    errors.append(f"{tag} 與同欄位另一筆 issue 的 current 重疊")
            spans[f].append((start, start + len(cur)))
        if it.get("verdict") != worst:
            errors.append(f"id={qid} verdict={it.get('verdict')!r}，依 issues 應為 {worst!r}")
        stats["verdict:" + worst] += 1
    return errors


def main():
    args = sys.argv[1:]
    if len(args) < 2 or args[0] not in ("gpt", "gemini"):
        print(__doc__)
        return 1
    reviewer, args = args[0], args[1:]
    if args[0] == "--all":
        nnns = sorted(p.stem.split("-")[1].split(".")[0] for p in (BASE / "findings" / reviewer).glob("batch-*.findings.json"))
    else:
        nnns = [a.zfill(3) for a in args]
    stats = collections.Counter()
    bad = 0
    for nnn in nnns:
        errs = check(reviewer, nnn, stats)
        if errs:
            bad += 1
            print(f"✗ batch-{nnn}：{len(errs)} 個錯誤")
            for e in errs[:30]:
                print("   ", e)
        else:
            print(f"✓ batch-{nnn}")
    total = len(list((BASE / "batches").glob("batch-*.json")))
    print(f"\n已審 {len(nnns)}/{total} 批，失敗 {bad} 批")
    for k, v in sorted(stats.items()):
        print(f"  {k}: {v}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
