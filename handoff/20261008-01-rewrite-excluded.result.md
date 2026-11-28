# 01｜把 62 題複選／配對題改寫成單選題 — 執行結果報告

## 執行摘要
已依據 `handoff/20261008-01-rewrite-excluded.md` 規範，將原本被排除的 62 題（47 題複選題、15 題配對題）全數改寫為符合 CISSP 考試風格的四選一單選題，並成功重新納入題庫發布。全題庫發布題數由 1238 題提升為 1300 題完整收錄，`content/official_bank_build_report.json` 的 `excluded` 降為 0 題。

---

## 修改檔案清單

### 1. 新增之檔案
- `content/official_bank_rewrites.json`：收錄全部 62 題單選改寫定義，包含中英文題目、選項 A-D、答案、中英文詳解、改寫方法與改寫說明。

### 2. 修改之程式碼檔案
- `scripts/update_all_stores.py`：
  - 增加讀取 `content/official_bank_rewrites.json`（檔案不存在時為空字典）。
  - 若題號在改寫檔中：以改寫內容替換原題，將 `option_count` 視為 4，解除排除；品質標籤加上 `"rewritten_single_answer"`；`content_status` 設為 `"approved"`；其餘 domain 與建置邏輯維持不變。

### 3. 重建產生之檔案
- `questions.json`
- `bank-manifest.json`
- `dist_static/questions.json`
- `dist_static/bank-manifest.json`
- `content/official_bank_build_report.json`
- `data/cissp.db`

---

## 各改寫方法的題數統計

總計改寫：**62 題**（0 題待確認，無任何題號遺漏）

| 改寫方法 (`rewrite_method`) | 題數 | 適用題號清單 | 說明 |
|---|:---:|---|---|
| `not_question` | 17 | 15, 198, 362, 385, 615, 630, 672, 685, 702, 709, 801, 803, 822, 871, 901, 912, 1110 | 原書答案為 4 選項中之 3 項，改寫為情境式 NOT / LEAST / EXCEPT 否定題，答案為原本未選之項目。 |
| `matching_to_single` | 15 | 100, 200, 300, 498, 499, 500, 600, 699, 700, 799, 800, 924, 925, 1175, 1300 | 原配對題依原書解析之定義挑選核心概念改寫為單選題，其餘配對項作為合理干擾選項。 |
| `single_best` | 30 | 79, 99, 236, 292, 350, 365, 396, 442, 453, 475, 483, 548, 554, 595, 624, 644, 671, 793, 820, 832, 854, 865, 877, 879, 899, 1093, 1107, 1125, 1127, 1244 | 原答案為 1–2 項或 4 項以上，聚焦詢問核心觀念或加上情境限定條件形成唯一最佳答案（BEST / PRIMARY / MOST）。 |
| **合計** | **62** | 全部 62 題 | 正確答案為最長選項比例為 29.03%（18/62），符合 <= 45% 規範。 |

---

## 驗收指令輸出

### 1. `python handoff/check_01_rewrites.py`
```
rewrites: 62/62, still excluded: []
ALL CHECKS PASSED
```

### 2. `node --test tests/quiz-core.test.cjs`
```
✔ shuffle preserves answer text, bilingual options and explanation references (23.8933ms)
✔ unresolved and position-dependent choices retain canonical order (0.1782ms)
✔ all published items preserve correct option through permutations (15.5246ms)
✔ legacy Domain 7 labels merge without losing counts (1.0499ms)
✔ new day clears daily counters and broken streak (0.1322ms)
✔ backup schema validates before any caller writes (0.4912ms)
✔ explanation formatting never renders injected HTML (0.286ms)
✔ alias migration merges duplicate records and preserves excluded IDs (0.2817ms)
✔ storage transaction rolls back an intermediate failure (0.2354ms)
✔ same-length stale bank and duplicate IDs fail version validation (0.7226ms)
ℹ tests 10
ℹ suites 0
ℹ pass 10
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 129.6759
```

### 3. `content/official_bank_build_report.json` 驗收確認
- `published`: 1300
- `excluded`: []（0 題）
- `manifest_version`: `2e45988d1920ff7f`
- `flag_counts.rewritten_single_answer`: 62

---

## 待確認題號與原因
**無待確認題號（0 題）**。
所有 62 題之原書題目、選項、官方答案鍵與英文解析均語意清楚、概念完整，全部成功轉換為標準單選題並通過所有語法、字元集及長度檢查。
