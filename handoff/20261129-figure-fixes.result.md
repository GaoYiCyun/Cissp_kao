# 官方題庫附圖修正結果

已更新 75 題文字、重新裁切 30 張圖，並以 PDF 第 210 頁的原始 CryptoLocker 畫面替換 Q782。已逐張開啟這 31 個輸出 PNG，並比對建置前後全部 1,750 題的答案。三個驗收指令均通過。

## 裁切與逐圖目視檢查

頁碼從 0 起算。裁切框依序為左、上、右、下，單位為 PDF 點，表中最多列四位小數。一般裁切以每點 2 像素輸出；右邊界指定為 560 的圖由渲染器裁至頁邊 531。Q27、Q417、Q518、Q647 的舊框由原 PNG 與 PDF 頁面對位還原。Q782 的新圖框為原始嵌圖在頁面上的 (100.4486, 334.2455, 436.5926, 596.5895)，直接解碼可保留原生解析度。

| 題號 | PDF 頁 | 舊框 | 新框／來源 | 輸出像素 | 目視結果 |
| ---: | ---: | --- | --- | --- | --- |
| 27 | 28 | 195, 145, 300, 205 | 195, 145, 324, 205 | 258 × 120 | 右括號、上標 ² 和註冊商標完整。 |
| 62 | 35 | 30, 312.404, 560, 564.4279 | 30, 317.404, 560, 564.4279 | 1002 × 495 | 上緣內縮 10 px，圖內標籤完整。 |
| 81 | 39 | 30, 246.407, 560, 389.4961 | 30, 251.407, 560, 389.4961 | 1002 × 277 | 上緣內縮 10 px，圖內標籤完整。 |
| 85 | 40 | 30, 311.9039, 560, 569.0977 | 30, 316.9039, 560, 569.0977 | 1002 × 506 | 上緣內縮 10 px，圖內標籤完整。 |
| 88 | 42 | 30, 176.418, 560, 402.6305 | 30, 181.418, 560, 402.6305 | 1002 × 444 | 上緣內縮 10 px，圖內標籤完整。 |
| 166 | 61 | 30, 91.922, 560, 524.876 | 30, 96.922, 560, 524.876 | 1002 × 857 | 上緣內縮 10 px，圖內標籤完整。 |
| 173 | 63 | 30, 91.9221, 560, 315.878 | 30, 96.9221, 560, 315.878 | 1002 × 439 | 上緣內縮 10 px，圖內標籤完整。 |
| 212 | 73 | 30, 377.897, 560, 446.9216 | 30, 382.897, 560, 446.9216 | 1002 × 129 | 上緣內縮 10 px，圖內標籤完整。 |
| 226 | 76 | 30, 190.9169, 560, 270.9216 | 30, 195.9169, 560, 270.9216 | 1002 × 151 | 上緣內縮 10 px，圖內標籤完整。 |
| 234 | 78 | 30, 190.9169, 560, 265.9216 | 30, 195.9169, 560, 265.9216 | 1002 × 141 | 上緣內縮 10 px，圖內標籤完整。 |
| 245 | 80 | 30, 311.9039, 560, 537.0786 | 30, 316.9039, 560, 537.0786 | 1002 × 442 | 上緣內縮 10 px，圖內標籤完整。 |
| 275 | 87 | 30, 322.898, 560, 546.291 | 30, 327.898, 560, 546.291 | 1002 × 438 | 上緣內縮 10 px，圖內標籤完整。 |
| 389 | 113 | 30, 334.4, 560, 462.5059 | 30, 339.4, 560, 462.5059 | 1002 × 248 | 上緣內縮 10 px，圖內標籤完整。 |
| 414 | 121 | 30, 333.905, 560, 571.0645 | 30, 338.905, 560, 571.0645 | 1002 × 466 | 上緣內縮 10 px，圖內標籤完整。 |
| 417 | 122 | 135, 315, 395, 525 | 135, 315, 399, 531 | 528 × 432 | 最下方 Client Workstation 與右邊雲狀圖形完整。 |
| 434 | 126 | 30, 81.1259, 560, 170.1319 | 30, 86.1259, 560, 170.1319 | 1002 × 169 | 上緣內縮 10 px，圖內標籤完整。 |
| 490 | 138 | 30, 312.4079, 560, 388.3579 | 30, 317.4079, 560, 388.3579 | 1002 × 143 | 上緣內縮 10 px，圖內標籤完整。 |
| 492 | 139 | 30, 81.122, 560, 209.6853 | 30, 86.122, 560, 209.6853 | 1002 × 248 | 上緣內縮 10 px，圖內標籤完整。 |
| 518 | 146 | 85, 230, 390, 505 | 85, 230, 414, 497 | 658 × 534 | SIEM Appliance 和灰框完整，下緣停在 Jennifer 題幹之前。 |
| 544 | 152 | 30, 179.9189, 560, 410.3298 | 30, 184.9189, 560, 410.3298 | 1002 × 452 | 上緣內縮 10 px，圖內標籤完整。 |
| 551 | 154 | 30, 191.1149, 560, 490.6037 | 30, 196.1149, 560, 490.6037 | 1002 × 590 | 上緣內縮 10 px，圖內標籤完整。 |
| 631 | 173 | 30, 345.398, 560, 481.4196 | 30, 350.398, 560, 481.4196 | 1002 × 263 | 上緣內縮 10 px，圖內標籤完整。 |
| 647 | 176 | 125, 500, 415, 615 | 118, 493, 420, 628 | 604 × 270 | 頂端 SYN、Attacker、Victim 和兩端伺服器完整。 |
| 652 | 178 | 30, 81.1259, 560, 318.1907 | 30, 86.1259, 560, 318.1907 | 1002 × 465 | 上緣內縮 10 px，圖內標籤完整。 |
| 756 | 203 | 30, 458.9159, 560, 578.6565 | 30, 463.9159, 560, 578.6565 | 1002 × 231 | 上緣內縮 10 px，圖內標籤完整。 |
| 773 | 208 | 30, 91.9259, 560, 260.2722 | 30, 96.9259, 560, 260.2722 | 1002 × 328 | 上緣內縮 10 px，圖內標籤完整。 |
| 776 | 209 | 30, 81.122, 560, 269.4172 | 30, 86.122, 560, 269.4172 | 1002 × 367 | 上緣內縮 10 px，圖內標籤完整。 |
| 782 | 293 → 210 | 30, 91.922, 560, 372.7077 | 嵌圖 xref 644（整張） | 701 × 547 | 紅色 CryptoLocker 畫面含加密訊息、倒數和 Next 按鈕。 |
| 841 | 226 | 112.4702, 67.2502, 424.499, 274.5205 | 112.4702, 67.2502, 424.499, 297 | 625 × 460 | Active Directory、Employee Workstations 兩行均完整。 |
| 842 | 226 | 112.4702, 67.2502, 424.499, 274.5205 | 112.4702, 67.2502, 424.499, 297 | 625 × 460 | Active Directory、Employee Workstations 兩行均完整。 |
| 843 | 226 | 112.4702, 67.2502, 424.499, 274.5205 | 112.4702, 67.2502, 424.499, 297 | 625 × 460 | Active Directory、Employee Workstations 兩行均完整。 |

重做這批圖可執行 `python scripts/extract_figures.py --recrop`。Q417 與 Q518 的題組沿用原有共用圖路徑。Q841、Q842、Q843 三個獨立 PNG 均已開啟檢查。

## 覆寫來源與題號

| 檔案／欄位 | 變更題號 |
| --- | --- |
| `content/official_bank_overrides.json` · `en_fixes` | 173、400、586、1299 |
| 同檔 · `zh_fixes` | 152、166、174、175、212、234、247、256、275、313、329、389、417、434、445、584、585、586、612、631、708、710、749、770、773、909、914、915、953、965、1018、1043、1059、1182、1234、1285、1299 |
| 同檔 · `scenarios`（列出所有套用成員） | 174/175/176、313/314/315、329/330/331、417/418/419、518/519/520、584/585/586、841/842/843、880/881/882、914/915/916、963/964/965、1178/1179/1180、1232/1233/1234 |
| `content/official_bank_figure_text_fixes.json` | 62、81、87、88、152、166、173、247、474、492、544、612、631、710、749、756、770、773、776、828、909、1018、1070、1087、1182 |
| `content/official_bank_figures.json` | 0 筆；所有題目沿用原有圖片路徑。 |

Q1059 的選項和解析適用全部附圖題的「連接埠」規則。Q247、Q1087 中文題幹原有的「環保護模型」均改為「保護環模型」。Q492 的「域管理員」「用戶」出現在重貼的表格，已隨表格刪除；原解析已使用「使用者」。

## 建置與驗收指令實際輸出

完整建置在暫存目錄執行，以隔離腳本對前端及其他題庫的寫入。專案只接收允許範圍內有差異的建置產物。以下三個驗收指令皆在專案根目錄執行。

### `python scripts/update_all_stores.py`

結束碼 0。

```text
original-2026 built: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
reddit-2026 built: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
Saved 1750 questions, excluded 0; manifest 3fb2327f6af1c462
Domains: {'1': 248, '2': 191, '3': 232, '4': 221, '5': 231, '6': 199, '7': 236, '8': 192} Status: {'approved': 1750, 'provisional': 0}
Classic: Saved 1319 questions; manifest 7d069f2e39159953
```

### `python scripts/update_all_stores.py --check`

結束碼 0。

```text
original-2026 checked: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
reddit-2026 checked: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
All output files match. (Check mode passed)
```

### `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs tests/original-bank.test.cjs tests/reddit-bank.test.cjs`

結束碼 0。

```text
✔ bank configuration preserves legacy storage and isolates original progress (1.0273ms)
✔ bank-tagged backups cannot cross banks (0.3705ms)
✔ all original questions remain bilingual and correctly keyed after shuffling (6.0031ms)
✔ editorial references escape content and reject non-HTTPS URLs (0.4371ms)
✔ review report covers five complete batches and only new questions (0.404ms)
✔ coverage exhausts a round before repeats and shares progress across filters (1.012ms)
✔ coverage detects new/changed questions and stale submissions do not double-count (1.0435ms)
✔ partly completed scenarios retain remaining questions and context (0.3048ms)
✔ shuffle preserves answer text, bilingual options and explanation references (0.3156ms)
✔ unresolved and position-dependent choices retain canonical order (0.1585ms)
✔ all published items preserve correct option through permutations (20.3ms)
✔ legacy Domain 7 labels merge without losing counts (0.443ms)
✔ new day clears daily counters and broken streak (0.108ms)
✔ backup schema validates before any caller writes (0.3118ms)
✔ explanation formatting never renders injected HTML (0.246ms)
✔ alias migration merges duplicate records and preserves excluded IDs (0.2664ms)
✔ storage transaction rolls back an intermediate failure (0.1853ms)
✔ same-length stale bank and duplicate IDs fail version validation (0.2148ms)
✔ scoreSession scores answered questions only and tracks order and domains (0.3278ms)
✔ reddit bank config and backups are isolated from all existing banks (0.8332ms)
✔ fifty questions preserve every bilingual choice and explanation through shuffling (6.5483ms)
✔ discussion provenance is labelled separately and safely escaped (1.9876ms)
✔ static pages expose the new bank and all deployment assets are synced (2.3496ms)
▶ expandScenarioSets
  ✔ 抽到題組任一題時，整組題目會連續出現，且依序排列 (0.5525ms)
  ✔ 同一題不會重複出現 (0.1096ms)
  ✔ 總題數不超過 targetCount + 4 (0.1085ms)
  ✔ 組內有題目被篩選排除時，整組都不會出現 (0.1075ms)
  ✔ 有題組被排除時，會從 pool 補足到 targetCount (0.1092ms)
✔ expandScenarioSets (6.0354ms)
ℹ tests 29
ℹ suites 0
ℹ pass 29
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 162.055
```

### `python -m unittest discover -s tests -p test_update_all_stores.py`

結束碼 0。

```text
..
----------------------------------------------------------------------
Ran 2 tests in 0.459s

OK
```

### 發布資料比對

以建置前工作目錄中的 `questions.json` 為基準，逐題依 ID 比對 `ans` 和整筆資料。另檢查全部附圖題的中英題幹、中文欄位、根目錄與發布目錄的檔案內容，以及 Q782 解碼後的每個像素。檢查程式結束碼為 0。

```text
Answer keys: 1750 matched; 0 added, removed or changed.
Figure questions: 108 checked; 0 placeholder or terminology matches. Q631 forbidden phrase: 0.
Question records: 75 changed within scope; 1675 identical.
Static copies: 3 JSON files and 88 PNGs byte-identical. Q1132 SHA-256 matches the pre-edit file.
Q782: page 210, xref 644, native 701 x 547 pixels match the saved PNG.
```

## 待確認

- Q631 的指定解析末句含有驗收禁詞「增量備份」。本次採用「若改採增量方式，週三只會複製檔案 3 與 6。」保留兩種備份方式的差異，並通過禁詞檢查。
- Q389 已完成指定的裁切與選項 B 修正。中英文題幹末尾另有 ISP 連線、心跳連線與核心交換器的圖示文字；規格的題幹清除清單未列 Q389，留待確認是否另行清除。
