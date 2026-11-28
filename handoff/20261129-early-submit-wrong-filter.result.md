# 實作結果：提前交卷、未作答不計分、結果頁錯題篩選

## 修改的檔案
- `quiz-core.js`：新增純函式 `scoreSession(list, answers)` 並匯出至 `QuizCore` / `module.exports`。
- `script.js`：
  - `#submitExamBtn` 改為在測驗進行中（`!quizFinished`）每題顯示；考試模式最後一題顯示「提交試卷」、其餘題目顯示「提前交卷」；即時模式顯示「結束練習」。
  - 新增 `requestFinishQuiz()`，統一由 `#submitExamBtn`、`dockNextBtn`（最後一題）與 Enter 鍵（最後一題）呼叫；有未作答題目時以 `confirm()` 確認，未答為 0 時直接交卷。
  - `finishQuiz()` 改用 `Core.scoreSession()` 計算成績與各 Domain 統計；考試模式僅針對已作答題目寫入 `markCompleted`、`Storage.recordAnswer` 與錯題 `Storage.addMistake`；全未作答時分數顯示 `—` 並顯示「本次沒有作答任何題目」且不寫入統計；某 Domain 已作答為 0 時顯示「未作答」。
  - 結果頁新增 `applyExamReviewFilter()`、卡片 `data-status="wrong|unanswered|correct"` 顯示／隱藏切換（不重建 DOM）、空狀態提示、動態更新 `#reviewExamQuestionsBtn` 文字，以及 W > 0 時顯示「重刷這次的錯題」按鈕並以 `startQuizCustomList(..., 'instant', '本次錯題重刷')` 啟動。
- `index.html`：
  - 移除 `#submitExamBtn` 預設隱藏樣式（由 `script.js` 依 `!quizFinished` 控制）。
  - 在 `#examReviewContainer` 標題下方、`#examReviewList` 上方新增篩選工具列（`#examReviewToolbar`、`#examReviewFilterGroup` 三顆分段按鈕、`#retrySessionWrongBtn`）與空狀態容器 `#examReviewEmpty`。
  - 由 `scripts/update_all_stores.py` 更新 `styles.css`、`quiz-core.js`、`script.js` cache-busting query hash。
- `styles.css`：新增 `.exam-review-toolbar`、`.review-segmented`、`.review-seg-btn`、`.exam-review-empty`、`.result-breakdown-item` 樣式，並為 `.quiz-footer` 與 `.result-actions` 加入 `flex-wrap: wrap`，使用既有 CSS 變數並支援 375px 手機換行不橫向捲動。
- `tests/quiz-core.test.cjs`：新增 `scoreSession` 單元測試（4 題答 2 題含 `wrongIds`/`unansweredIds` 順序、全未答、全對、非 A–D 值 `''`/`'E'`/`undefined`、以及 `byDomain` 與預設 Domain 統計）。
- `dist_static/`（由 `python scripts/update_all_stores.py` 自動同步）：`dist_static/quiz-core.js`、`dist_static/script.js`、`dist_static/index.html`、`dist_static/styles.css`。

## 驗收指令與實際輸出

### 1. `node --check script.js` 與 `node --check quiz-core.js`
- `node --check script.js`：結束碼 `0`（無錯誤輸出）
- `node --check quiz-core.js`：結束碼 `0`（無錯誤輸出）

### 2. `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs tests/original-bank.test.cjs tests/reddit-bank.test.cjs`
結束碼 `0`（29/29 通過，包含新的 `scoreSession` 測試）：
```text
✔ bank configuration preserves legacy storage and isolates original progress (1.3888ms)
✔ bank-tagged backups cannot cross banks (0.8045ms)
✔ all original questions remain bilingual and correctly keyed after shuffling (6.227ms)
✔ editorial references escape content and reject non-HTTPS URLs (0.457ms)
✔ review report covers five complete batches and only new questions (1.4435ms)
✔ coverage exhausts a round before repeats and shares progress across filters (0.7832ms)
✔ coverage detects new/changed questions and stale submissions do not double-count (0.7638ms)
✔ partly completed scenarios retain remaining questions and context (0.261ms)
✔ shuffle preserves answer text, bilingual options and explanation references (0.3004ms)
✔ unresolved and position-dependent choices retain canonical order (0.161ms)
✔ all published items preserve correct option through permutations (64.8739ms)
✔ legacy Domain 7 labels merge without losing counts (0.3718ms)
✔ new day clears daily counters and broken streak (0.0802ms)
✔ backup schema validates before any caller writes (0.2405ms)
✔ explanation formatting never renders injected HTML (0.2198ms)
✔ alias migration merges duplicate records and preserves excluded IDs (0.2536ms)
✔ storage transaction rolls back an intermediate failure (0.1768ms)
✔ same-length stale bank and duplicate IDs fail version validation (0.2002ms)
✔ scoreSession scores answered questions only and tracks order and domains (0.3004ms)
✔ reddit bank config and backups are isolated from all existing banks (0.8ms)
✔ fifty questions preserve every bilingual choice and explanation through shuffling (6.5105ms)
✔ discussion provenance is labelled separately and safely escaped (3.3544ms)
✔ static pages expose the new bank and all deployment assets are synced (5.4731ms)
▶ expandScenarioSets
  ✔ 抽到題組任一題時，整組題目會連續出現，且依序排列 (0.7751ms)
  ✔ 同一題不會重複出現 (0.1451ms)
  ✔ 總題數不超過 targetCount + 4 (0.1162ms)
  ✔ 組內有題目被篩選排除時，整組都不會出現 (0.1002ms)
  ✔ 有題組被排除時，會從 pool 補足到 targetCount (2.0071ms)
✔ expandScenarioSets (3.3576ms)
ℹ tests 29
ℹ suites 0
ℹ pass 29
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
```

### 3. `python scripts/update_all_stores.py` 與 `python scripts/update_all_stores.py --check`
- `python scripts/update_all_stores.py`：結束碼 `0`
```text
original-2026 built: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
reddit-2026 built: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
Saved 1750 questions, excluded 0; manifest 876c28727a0e5641
Domains: {'1': 248, '2': 191, '3': 232, '4': 221, '5': 231, '6': 199, '7': 236, '8': 192} Status: {'approved': 1750, 'provisional': 0}
Classic: Saved 1319 questions; manifest 7d069f2e39159953
```
- `python scripts/update_all_stores.py --check`：結束碼 `0`
```text
original-2026 checked: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
reddit-2026 checked: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
All output files match. (Check mode passed)
```

### 4. `dist_static/` 與根目錄檔案比對
以 Python 位元組比對 `script.js`、`quiz-core.js`、`index.html`、`styles.css` 與 `dist_static/` 同名檔案：
```text
script.js MATCH
quiz-core.js MATCH
index.html MATCH
styles.css MATCH
```

### 5. 互動流程驗證（考試模式 10 題答 3 題：2 對 1 錯提前交卷、全未答、全對與錯題篩選／重刷）
在 Node VM 載入實際 `index.html`、`quiz-core.js`、`script.js` 與 `questions.json` 執行端對端驗證腳本（結束碼 `0`，輸出 `ALL E2E FLOW ASSERTIONS PASSED!`）：
- 考試模式第 1～3 題均顯示 `#submitExamBtn`（「提前交卷」）；答對 2 題、答錯 1 題後點擊交卷：
  - `confirm()` 訊息與規格完全一致；按取消留在原題且不寫入統計。
  - 按確定後：分數顯示 `67 分`、`#resultSubText` 顯示 `答對 2 題 / 已作答 3 題（答對率 67%）` 及 `本卷共 10 題，未作答 7 題（不計分、不列入錯題本）`；`localStorage` 錯題本僅增加該 1 題錯題、統計累積作答數僅增加 3、答對數增加 2、coverage 僅記錄已作答的 3 題。
  - `#reviewExamQuestionsBtn` 顯示 `檢視錯題與解析 (1)`；篩選按鈕顯示 `錯題 (1)`、`未作答 (7)`、`全部 (10)`；預設選中 `錯題` 且僅顯示該 1 張錯題卡片；切到 `未作答` 顯示 7 張；切到 `全部` 顯示 10 張。
  - 點擊 `重刷這次的錯題` 以 `instant` 模式開啟 1 題重刷，`#submitExamBtn` 顯示「結束練習」。
- 全未作答交卷：分數顯示 `—`、說明文字含「本次沒有作答任何題目」、不寫入任何統計、W=0 預設切至 `全部`、`#reviewExamQuestionsBtn` 顯示「逐題檢視解析」、隱藏重刷按鈕、切至 `錯題 (0)` 顯示空狀態文字。
- 全部作答交卷：不跳出 `confirm()` 直接交卷，第二行顯示「本卷共 10 題，全部作答」，切至 `未作答 (0)` 顯示空狀態文字。

## 未完成或待確認項目
- 無未完成項目。
- 本機環境未安裝 Playwright，因此 375px 手機寬度視覺換行與淺／深色對比為依 CSS 規則檢查（已使用既有 CSS 變數與 `flex-wrap: wrap`），建議於實際瀏覽器裝置模擬器做一次目視確認。
