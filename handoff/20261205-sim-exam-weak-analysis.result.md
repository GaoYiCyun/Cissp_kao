# 仿真模考、作答時間與弱項分析驗收結果

四個指定測試檔共 36 項測試通過。Chrome 已在本機 `dist_static/` 完成指定流程，包括下載並讀取備份 JSON。根目錄 `questions.json` 修改前後的 SHA-256 相同。

## 修改檔案

| 檔案 | 變更 |
| --- | --- |
| `quiz-core.js` | 新增限時、通過傾向、作答時間分析、場次摘要、弱項排序及歷史保留上限等純函式。備份支援選填的 `sessions`，模式統計可保留仿真作答。 |
| `index.html` | 加入仿真模式卡、150 題選項、英文限定勾選框、推估結果卡、作答時間、成績趨勢與弱項區塊。 |
| `script.js` | 實作仿真抽題與確認、倒數與自動交卷、單向作答、英文顯示、離開提醒，以及三種模式的前景停留計時。串接推估結果、逐題用時、近 50 場分題庫儲存、備份還原、近 20 場 SVG 趨勢、近 5 場表格與弱項練習。 |
| `styles.css` | 新增倒數警示、時間連結、圖表、表格、優先順序長條及手機排版。提示訊息出現時，浮動作答按鈕仍可點擊。 |
| `tests/quiz-core.test.cjs` | 在既有測試後附加 7 項測試，涵蓋規格 F 及場次摘要欄位。 |
| `dist_static/index.html`、`dist_static/quiz-core.js`、`dist_static/script.js`、`dist_static/styles.css` | 取自建置腳本的同步輸出，四檔均與根目錄逐位元組相同。 |
| `handoff/20261205-sim-exam-weak-analysis.result.md` | 本次驗收紀錄。 |

## 驗收指令與實際輸出

### 語法

| 指令 | 結束碼 | 輸出 |
| --- | --- | --- |
| `node --check script.js` | 0 | 無輸出 |
| `node --check quiz-core.js` | 0 | 無輸出 |

### 建置同步

`python scripts/update_all_stores.py` 結束碼為 0。腳本也會寫入 `content/official_bank_build_report.json` 等允許清單外的檔案，因此在暫存建置目錄執行相同腳本，只將允許的前端產物同步回工作區。各題庫產生的 questions、manifest 與 review-data JSON 都與工作區檔案逐位元組相同。

```text
original-2026 built: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
reddit-2026 built: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
Saved 1750 questions, excluded 0; manifest bff3f4858007d0c1
Domains: {'1': 248, '2': 191, '3': 232, '4': 221, '5': 231, '6': 199, '7': 236, '8': 192} Status: {'approved': 1750, 'provisional': 0}
Classic: Saved 1319 questions; manifest 7d069f2e39159953
```

### Node 測試

`node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs tests/original-bank.test.cjs tests/reddit-bank.test.cjs` 結束碼為 0。

```text
✔ bank configuration preserves legacy storage and isolates original progress (3.6424ms)
✔ bank-tagged backups cannot cross banks (1.5227ms)
✔ all original questions remain bilingual and correctly keyed after shuffling (15.916ms)
✔ editorial references escape content and reject non-HTTPS URLs (1.3181ms)
✔ review report covers five complete batches and only new questions (1.3362ms)
✔ coverage exhausts a round before repeats and shares progress across filters (2.926ms)
✔ coverage detects new/changed questions and stale submissions do not double-count (2.6426ms)
✔ partly completed scenarios retain remaining questions and context (0.8293ms)
✔ shuffle preserves answer text, bilingual options and explanation references (1.1003ms)
✔ unresolved and position-dependent choices retain canonical order (0.424ms)
✔ all published items preserve correct option through permutations (46.5715ms)
✔ legacy Domain 7 labels merge without losing counts (0.9596ms)
✔ new day clears daily counters and broken streak (0.4045ms)
✔ backup schema validates before any caller writes (1.603ms)
✔ explanation formatting never renders injected HTML (0.7248ms)
✔ alias migration merges duplicate records and preserves excluded IDs (0.8867ms)
✔ storage transaction rolls back an intermediate failure (0.4852ms)
✔ same-length stale bank and duplicate IDs fail version validation (0.6816ms)
✔ scoreSession scores answered questions only and tracks order and domains (0.6098ms)
✔ simulation time limit scales at 72 seconds per question (0.2182ms)
✔ pass tendency checks sample size before accuracy thresholds (0.3511ms)
✔ timing excludes unanswered items, ranks slow responses and keeps fast mistakes in quiz order (0.4034ms)
✔ session records contain only aggregate results and timing (0.3108ms)
✔ weak domains use official weights and rank small samples last (0.3095ms)
✔ history prepends the new record and keeps 50 without mutating input (0.2389ms)
✔ backup supports optional session history and rejects invalid records (0.5514ms)
✔ reddit bank config and backups are isolated from all existing banks (4.3621ms)
✔ fifty questions preserve every bilingual choice and explanation through shuffling (15.7232ms)
✔ discussion provenance is labelled separately and safely escaped (4.6896ms)
✔ static pages expose the new bank and all deployment assets are synced (116.053ms)
▶ expandScenarioSets
  ✔ 抽到題組任一題時，整組題目會連續出現，且依序排列 (1.4417ms)
  ✔ 同一題不會重複出現 (0.2031ms)
  ✔ 總題數不超過 targetCount + 4 (0.1529ms)
  ✔ 組內有題目被篩選排除時，整組都不會出現 (0.2242ms)
  ✔ 有題組被排除時，會從 pool 補足到 targetCount (0.283ms)
✔ expandScenarioSets (6.5681ms)
ℹ tests 36
ℹ suites 0
ℹ pass 36
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 393.1371
```

### 工作區建置檢查

`python scripts/update_all_stores.py --check` 結束碼為 0。

```text
original-2026 checked: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
reddit-2026 checked: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
All output files match. (Check mode passed)
```

### 檔案內容比對

使用 Python `Path.read_bytes()` 逐檔比對根目錄與部署目錄，並以 `hashlib.sha256` 比對開工前記下的 `questions.json` 雜湊。結束碼為 0。

```text
{'index.html': True, 'script.js': True, 'quiz-core.js': True, 'styles.css': True}
questions.json SHA-256: e81dccb1943c6ee8b054c8c10faad15c9c58a26018f56ed0807b0c5dad96fd54
```

## 瀏覽器流程

使用 `python -m http.server 8765 --directory dist_static` 啟動本機站台。Selenium 以獨立的 Chrome 158 瀏覽器設定檔開啟 `http://127.0.0.1:8765/`。

1. 選仿真、10 題。英文限定預設未勾。先取消開始確認，仍在設定頁；再次確認開始後立即顯示 `剩 12:00`。勾選英文限定時，比對題庫的英文題幹和四個選項皆相符，英文切換按鈕停用，E 鍵無法切換。
2. 第 1 題未答時，頁面下一題、浮動下一題、N、→、Enter 都停在第 1 題，顯示「請先作答再前往下一題」。先選 A 再改 B 可以成功前進。第 2 題的兩個上一題按鈕都停用，P 和 ← 均無法回頭。作答中解析隱藏，複製內容只有題目和選項。
3. 答 3 題後按「提前交卷」，確認框顯示已答 3 題、未答 7 題。最後一次驗收顯示「作答題數不足，無法推估」，答對率 0%、已作答 3 / 10 題、用時 00:01。「查看各領域與詳解」會展開領域分數、時間區、篩選和逐題卡。統計及逐題進度均只記入 3 題。
4. 分析頁顯示「完成至少 2 場測驗後會顯示趨勢」、最近 1 場表格及全部 8 個弱項列。再完成一場 Domain 1 考試，折線圖出現兩個點及「參考 70%」。點弱項練習後進入 Domain 1 的 25 題即時練習。
5. 實際下載 `cissp_official_backup_2026-12-05.json` 並解析。其 `sessions` 與瀏覽器儲存值一致，該場 `mode=sim`、`total=10`、`answered=3`、`timeLimitSec=720`、`timedOut=false`。另以檔案匯入驗證空陣列、完整紀錄、無 `sessions` 的舊備份及不合法計數四種情形。舊備份保留既有場次，不合法備份顯示錯誤並保留資料。

### 補充瀏覽器檢查

以下長時間案例使用瀏覽器測試時鐘加速。切換前景與背景使用兩個實際分頁。

- 150 題起始顯示 `剩 3:00:00`。剩 30 和 5 分鐘各出現一次提示，5 分鐘時套用警示色。越過截止時間後自動交卷，記錄 `timedOut=true` 與 10800 秒，畫面顯示「180:00（時間到自動交卷）」。
- 即時模式中，第 1 題前景停留 8 秒，切到其他分頁 100 秒，再回來作答 4 秒。作答後閱讀解析 30 秒，該題詳解顯示「用時 12s」。
- 考試模式兩次停留同一題分別為 90 秒和 60 秒，結果連結顯示 150 秒。點連結後切到「全部」並定位正確詳解卡。空白交卷未增加歷史筆數。
- 在 375px 寬度下，設定、測驗、結果和分析頁的文件寬度與視窗寬度皆為 375px。有趨勢圖時亦相同。在 Chrome 的淺色與深色偏好下都測過；現有站台在兩種偏好下沿用同一組配色變數。

## 待確認

指定驗收項目均已完成。規格未定義「重設歷史統計」是否也應清除新增的場次紀錄，目前該按鈕沿用原有累計統計重設行為，歷次測驗可繼續查閱。
