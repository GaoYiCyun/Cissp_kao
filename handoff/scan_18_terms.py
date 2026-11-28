"""第二道防線：用固定詞表掃全部批次，列出「有命中，但 Gemini 沒有回報」的位置。

用法：python -I -X utf8 handoff/scan_18_terms.py
輸出：handoff/18-review/term-gaps.json，並在終端機印出彙總。
詞表只收不會誤判的詞；有例外的詞用 (詞, [例外詞...]) 表示，例外詞中的出現不算命中。
"""
import collections
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent / "18-review"
TERMS = [
    ("網絡", []), ("信息", []), ("用戶", ["用戶端"]), ("軟件", []), ("硬件", []), ("服務器", []),
    ("默認", []), ("缺省", []), ("視頻", []), ("鏈接", []), ("接口", []), ("質量", []), ("激活", []),
    ("登錄", ["登錄檔"]), ("調試", []), ("黑客", []), ("帶寬", []), ("內存", []), ("算法", ["演算法"]),
    ("知識產權", []), ("概率", []), ("篡改", []), ("審計", []), ("提供商", []), ("借記卡", []),
    ("創建", []), ("反饋", []), ("在線", []), ("網關", []), ("端口", []), ("緩存", []), ("文檔", []),
    ("操作系統", []), ("數據庫", []), ("源代碼", []), ("互聯網", []), ("局域網", []), ("芯片", []),
    ("硬盤", []), ("打印", []), ("應盡職責", []), ("版權", []), ("風險水平", []), ("計算資源", []),
    ("以太網", []), ("渗透", []), ("病毒庫", []), ("打補丁", []), ("註冊表", []),
    # 2026-10-20 複核 major 時發現的系統性誤譯
    ("妥協", []), ("捕獲門戶", []), ("擄客門戶", []), ("樹幹", []), ("重複器", []), ("未分類", []),
    ("消毒", []), ("去磁", []), ("擦除", []), ("淨除", []), ("__KEEP__", []), ("身體品質", []),
]


def hits(text, term, exceptions):
    for e in exceptions:
        text = text.replace(e, "＊" * len(e))
    return text.count(term)


def main():
    gaps, totals, covered = [], collections.Counter(), collections.Counter()
    for bpath in sorted((BASE / "batches").glob("batch-*.json")):
        nnn = bpath.stem.split("-")[1]
        batch = json.loads(bpath.read_text(encoding="utf-8"))
        fpath = BASE / "findings" / f"batch-{nnn}.findings.json"
        reported = collections.defaultdict(str)
        if fpath.exists():
            for it in json.loads(fpath.read_text(encoding="utf-8"))["items"]:
                for iss in it["issues"]:
                    reported[(it["id"], iss["field"])] += iss.get("current", "") + "\n"
        for it in batch["items"]:
            for field, v in it["fields"].items():
                zh = v["zh"]
                for term, exc in TERMS:
                    n = hits(zh, term, exc)
                    if not n:
                        continue
                    totals[term] += n
                    if term in reported[(it["id"], field)]:
                        covered[term] += n
                    else:
                        i = zh.find(term)
                        gaps.append({"batch": nnn, "id": it["id"], "field": field, "term": term,
                                     "context": zh[max(0, i - 25):i + 25]})
    (BASE / "term-gaps.json").write_text(json.dumps(gaps, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"詞表命中 {sum(totals.values())} 處；Gemini 已回報 {sum(covered.values())} 處；漏報 {len(gaps)} 處（寫入 term-gaps.json）")
    for term, n in totals.most_common():
        print(f"  {term}: 命中 {n}，已回報 {covered[term]}")


if __name__ == "__main__":
    main()
