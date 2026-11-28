# 07｜情境題組連續出題

## 目標
原書有 44 組「一段情境配 3–5 題」的題組，共 145 題。題組清單在 `content/official_bank_overrides.json` 的 `scenarios[].question_ids`（例如 47、48、49）。

目前網站隨機抽題，會把同一組的題目拆散：可能只抽到其中一題，也可能三題分散在測驗的不同位置。使用者希望同一組的題目**連續出現**，就像在書上作答一樣。

## 要做的修改

### 1. 建置流程（`scripts/update_all_stores.py`）
對每一組 `scenarios`，在組內每一題加上以下欄位：
- `scenario_group`：字串，用該組第一題的題號，例如 `"S47"`
- `scenario_index`：組內順序，從 1 開始
- `scenario_size`：組內題數

注意事項：
- 只有官方題庫要加；補充題與鴻鵠題庫不加。
- 題目內容不可改變。

### 2. 出題邏輯（寫成 `quiz-core.js` 的純函式，再由 `script.js` 呼叫）
新增函式 `expandScenarioSets(selected, pool, targetCount)`：
1. 先照現有方式抽題（依領域篩選、權重、隨機等，邏輯不變）。
2. 只要抽到的題目有 `scenario_group`，就把**同組的全部題目**依 `scenario_index` 排好，連續放在該組第一次出現的位置。同組其他題目原本被抽到的位置要移除，避免重複出現。
3. 加入整組後，總題數可能超過使用者選的題數。超出的部分，從**不屬於任何題組**的題目中，由後往前刪除，讓總題數盡量回到 `targetCount`。題組本身不可被拆開；如果只靠刪非題組題仍降不下來，可以超過 `targetCount`，但最多超出 4 題。
4. 同組題目若因篩選條件被排除，例如該題需要附圖但使用者選了「標準練習」，就把**整組**一起排除，不可以只出一部分。
5. 以下模式都要套用：一般練習、模擬考、Practice Test 篩選。錯題本、收藏題的複習模式**不要**套用，維持只出使用者存的那幾題。

### 3. 顯示（`script.js`、`styles.css`）
- 題組題的題目資訊列加上標籤「題組 2/3」，並使用不同顏色。
- 第 2 題之後：
  - 【情境】段落預設折疊，顯示「▶ 展開情境（同上一題）」，點擊可以展開。
  - 第 1 題的情境預設展開。
- 手機版的版面不可跑掉，也不可被浮動列遮住。

### 4. 測試
新增 `tests/scenario-sets.test.cjs`（使用 `node:test`），至少測以下四種情況：
- 抽到題組任一題時，整組題目會連續出現，且依序排列。
- 同一題不會重複出現。
- 總題數不超過 `targetCount + 4`。
- 組內有題目被篩選排除時，整組都不會出現。

## 不可以做的事
- 只可修改：`scripts/update_all_stores.py`、`quiz-core.js`、`script.js`、`styles.css`、`dist_static/` 內對應的檔案、新增的 `tests/scenario-sets.test.cjs`，以及重建時產生的題庫檔。
- 不可修改 `tests/quiz-core.test.cjs`、驗收腳本、題目內容與答案。
- 不可破壞以下既有功能：題庫切換、各題庫分開儲存紀錄、手機浮動列、原書附圖顯示。
- 暫存檔只能放在 `handoff/work/07/`。不可刪除檔案；不可 git commit / push / reset。

## 驗收條件
- [ ] `python handoff/check_07_scenario_sets.py` 顯示 `ALL CHECKS PASSED`
- [ ] `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs` 全部通過
- [ ] Claude 會在瀏覽器實測：選 Domain 1 出 25 題，若抽到題組，題組題要連續出現，並顯示「題組 x/n」標籤

## 完成後
把結果寫到 `handoff/20261008-07-scenario-sets.result.md`，內容包括：改了哪些檔案、出題邏輯的說明、測試輸出。

## Claude 驗收（2026-10-08，含 fix1）
結論：**通過，已部署**。

**檢查結果**
- `check_07`、`check_03`、`check_08` 都顯示 ALL CHECKS PASSED。
- 測試 16/16 通過（quiz-core 10 項＋題組 6 項）。

**瀏覽器實測（官方題庫，100 題）**
- 題組會連續出現，標籤依序顯示「題組 1/3 → 3/3」或「1/5 → 5/5」，第 2 題起有「展開情境」。
- 附圖只出現在對應的題目，沒有殘留上一題的圖。
- 手機版的圖片寬度不超出畫面。

**一併修正的兩個問題（見 08）**
- styles.css 中有一段 UTF-16 損壞，已移除。
- 原本會發生「新的 `script.js` 搭配快取裡舊的 `quiz-core.js`」，導致無法開始測驗；已改為資源加 `?v=` 版本號。

**部署後確認**
- 線上題庫共 1350 題：108 題附圖、145 題屬於題組。
- 線上 index.html 已帶版本號。
