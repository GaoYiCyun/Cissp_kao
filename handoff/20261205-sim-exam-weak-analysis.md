# 仿真模考模式＋作答時間＋弱項分析

## 目標
1. 新增第三種模式「仿真模考」：
   - 倒數計時，時間到自動交卷。
   - 不能跳題、不能回頭。
   - 可以只顯示英文。
   - 結束時先顯示推估的通過傾向。
2. 所有模式都記錄每題的作答秒數，結果頁標出耗時的題目。
3. 保存每一場測驗的紀錄。分析頁加上歷次成績趨勢圖、依官方配分權重排序的弱項 Domain，並可一鍵針對弱項出題。

## 背景
- 原始檔在 repo 根目錄：`script.js`、`quiz-core.js`、`index.html`、`styles.css`。`dist_static/` 由 `python scripts/update_all_stores.py` 同步產生，**不要手動修改**。
- 現有模式（`quizMode`）：
  - `'instant'`：作答後立刻看解析。
  - `'exam'`：交卷後才看解析，可以前後移動、可以提前交卷。
  - 兩者都在 `index.html` 的 `input[name="answerMode"]`（大約第 113–131 行）。
- 相關程式位置：
  - `startQuiz()`（`script.js` 大約第 597 行）：模式為 `exam` 且篩選全部 Domain 時，用 `selectWeightedExamQuestions()` 依官方權重抽題（D1 16、D2 10、D3 13、D4 13、D5 13、D6 12、D7 13、D8 10）。
  - `startQuizCustomList()`（大約第 670 行）：碼表 `secondsElapsed` 目前是**往上數**。
  - `requestFinishQuiz()`／`finishQuiz()`：使用 `Core.scoreSession(list, answers)`，回傳 `{total, answered, unanswered, correct, wrong, pct, byDomain, wrongIds, unansweredIds}`。
  - 分析頁：`renderAnalyticsView()`（大約第 1731 行）和 `#domainsAnalyticsGrid`，資料來自 `Storage.getStats().domainStats`。
  - localStorage key 一律透過 `Storage.KEY_*`，名稱是 `${bankConfig.prefix}_xxx`，每個題庫各自獨立。
  - 備份：`Core.parseBackup()`（`quiz-core.js` 大約第 106 行）和匯出／匯入（`script.js` 大約第 1800–1835 行）。
- 正式 CISSP（英文版 CAT）的規格：100–150 題、3 小時、不能跳題、不能回頭、及格是 700／1000 量尺分數。本站做不出適性出題和量尺分數，所有分數相關的字樣都要寫明是「推估」，不能宣稱是官方分數。

## 要做的修改

### A. `quiz-core.js`：新增純函式並匯出（Node `require` 和瀏覽器都要能用）
1. `examTimeLimitSec(count)`：回傳 `Math.round(count * 72)`，也就是每題 72 秒（150 題剛好 180 分鐘）。
2. `passTendency(summary)`：輸入 `scoreSession` 的結果，回傳 `{ level, label }`：
   - 已作答數 `< 25`：`level: 'insufficient'`，`label: '作答題數不足，無法推估'`
   - 答對率 `pct >= 75`：`'likely'`，`'推估：通過傾向'`
   - `65 <= pct < 75`：`'borderline'`，`'推估：臨界，需加強'`
   - `pct < 65`：`'unlikely'`，`'推估：未達通過傾向'`
3. `timeInsights(list, answers, timesMs)`：`timesMs` 的格式是 `{[id]: 毫秒}`。回傳：
   - `avgSec`：已作答題目的平均秒數，四捨五入到整數
   - `slowIds`：已作答、秒數 `>= 120`、而且大於等於 `2 * avgSec` 的題目，依秒數由大到小排列
   - `rushedWrongIds`：答錯而且秒數 `< 20` 的題目，維持題目原本的順序
   - `totalSec`
4. `sessionRecord({mode, list, answers, timesMs, durationSec, timeLimitSec, timedOut, endedAt})`：回傳要存進歷史紀錄的物件：
   `{ endedAt, mode, total, answered, correct, pct, durationSec, timeLimitSec, timedOut, avgSec, byDomain: {[domainKey]: {answered, correct}} }`
   - 不存題目內容，只存統計數字。
5. `weakDomains(domainStats, weights)`：
   - `domainStats` 的格式跟現在 `stats.domainStats` 一樣，`{[domainKey]: {answered, correct}}`；`weights` 用上面的官方權重。
   - 每個 Domain 的 `accuracy` 是 `correct / answered`。
   - `answered < 10` 的 Domain 標記為 `insufficient: true`，排在最後。
   - 其他 Domain 計算 `priority = weight * (1 - accuracy)`，依 `priority` 由大到小排序。
   - 回傳陣列，每一項是 `{ domainKey, weight, answered, correct, accuracy, priority, insufficient }`。
6. `addSessionToHistory(history, record, max = 50)`：把新紀錄加在最前面，最多保留 50 筆。不可以修改傳進來的陣列，要回傳新陣列。
7. `parseBackup()`：接受選填的 `sessions` 欄位，用來還原歷次紀錄。
   - 每一筆都必須是物件，`total`、`answered`、`correct` 是非負整數，`correct <= answered <= total`，`endedAt` 是有限數字。
   - 驗證不通過就丟出錯誤。
   - 沒有 `sessions` 的舊備份要照常可以匯入（回傳結果不帶 `sessions`）。

### B. `index.html`：設定頁
1. 在 `answerMode` 的選項卡多加第三張 `value="sim"`：
   - 標題：`仿真模考（限時・不可回頭）`
   - 說明：`依官方權重抽題、每題 72 秒倒數、不能跳題也不能回上一題，時間到自動交卷。結果為推估，非 ISC2 量尺分數。`
2. 在題數選項 `#countOptions` 多加一顆 `data-count="150"`，文字是 `150 題（正式上限）`。
3. 在模式卡片下方新增一個區塊，只有選到 `sim` 時才顯示：勾選框 `#simEnglishOnly`，文字是 `只顯示英文（同正式考試）`，預設不勾。

### C. `script.js`：仿真模考
1. 選擇 `sim` 時：
   - 只有篩選全部 Domain 時，才用 `selectWeightedExamQuestions()` 抽題，跟 `exam` 一樣。
   - 開始前用 `confirm()` 提示：`仿真模考：N 題、限時 M 分鐘，開始後不能回上一題、不能跳題，時間到自動交卷。確定開始？`。按取消就不開始。
2. **倒數計時**：
   - 剩餘秒數是 `timeLimitSec - secondsElapsed`，計時器顯示成 `剩 mm:ss`，超過 60 分鐘時顯示 `剩 h:mm:ss`。
   - 剩 30 分鐘和剩 5 分鐘時各用 `showToast` 提醒一次。剩 5 分鐘起，計時器改成警示色（使用既有的 CSS 變數）。
   - 時間歸零時直接 `finishQuiz()`，不跳確認視窗，並把 `timedOut` 設為 `true`。
3. **不能回頭、不能跳題**：
   - 上一題的按鈕（`prevQuestionBtn`、`dockPrevBtn`）隱藏或停用，P 鍵和 ← 鍵也無效。
   - 本題還沒選答案時，下一題的按鈕（`nextQuestionBtn`、`dockNextBtn`）、N 鍵、→ 鍵、Enter 都無效，並提示 `請先作答再前往下一題`。
   - 選好答案後，**在前往下一題之前都還可以改**；一旦前往下一題，那一題就鎖定。
   - 「提前交卷」按鈕照常顯示，走 `requestFinishQuiz()` 的確認流程。仿真模考中途交卷時，未作答的題目一律不計分。
4. **只顯示英文**：勾選 `#simEnglishOnly` 時，題目和選項固定顯示英文（沿用現有切換英文的機制），並隱藏或停用切換按鈕與 E 鍵。如果題目沒有英文版，就照常顯示中文。
5. **作答中不洩漏答案**：跟 `exam` 一樣，作答中不顯示正確答案和解析；複製題目時也不附答案（參考 `isExamOngoing`，大約第 1134 行，`sim` 也要算在內）。
6. 中途離開頁面的防護：凡是 `exam` 有的離開提醒，`sim` 也要有。
7. **記錄方式**：比照 `exam`，交卷時才寫入統計、錯題本和逐題進度，而且只寫已作答的題目。
8. **結果頁**：
   - 先顯示一張「推估結果」卡片：`passTendency().label`、答對率、已作答／總題數、用時（`mm:ss`，時間到交卷時加上 `（時間到自動交卷）`）。
   - 下方一個按鈕 `查看各領域與詳解`，按下後才顯示原本的 Domain 分數、錯題篩選和詳解。
   - 卡片要附一行小字：`推估依答對率判斷，僅供參考，不代表 ISC2 量尺分數或通過機率。`
   - `instant` 和 `exam` 的結果頁維持現狀，不顯示這張卡片。

### D. `script.js`：每題作答時間（三種模式都要）
1. 用一個 `{[id]: 毫秒}` 物件記錄每題停留時間：
   - 載入一題時開始計時，離開那一題（換題或交卷）時把經過時間累加上去。
   - 頁面切到背景（`document.hidden`）時暫停計算，回到前景再繼續。
2. `instant` 模式在作答完成的那一刻就停止累計那一題。
3. 結果頁在 Domain 分數下方加一個「作答時間」區塊，用 `timeInsights()` 的結果顯示：
   - 平均每題秒數。
   - 「耗時題目」：最多 5 題，每題顯示題號和秒數。點一下就打開「全部」篩選並捲動到那張卡片。
   - 「秒答但答錯」：題號清單，點擊行為同上。
   - 兩個清單沒有題目時，就不顯示該清單。
4. 逐題詳解的卡片右上角顯示 `用時 Ns`。

### E. 歷次紀錄與弱項分析
1. 新增 localStorage key `Storage.KEY_SESSIONS` = `${prefix}_sessions`。
   - 每次 `finishQuiz()` 時，用 `sessionRecord()` 加 `addSessionToHistory()` 存起來。
   - 一題都沒作答的場次不存。
2. 備份：匯出時加上 `sessions`；匯入時用 `parseBackup()` 驗證，有 `sessions` 才寫入。
3. 分析頁 `#view-analytics`，在現有 `#domainsAnalyticsGrid` 的**上方**依序加入兩個區塊：
   - **成績趨勢**：最近 20 場的答對率折線圖。
     - 用 inline SVG 自己畫，不可以引入外部圖表套件。
     - X 軸是場次（由舊到新），Y 軸是 0–100%，在 70% 的位置畫一條虛線參考線，標示 `參考 70%`。
     - 每個點的顏色依模式區分（即時、考試、仿真），並附圖例。
     - 滑鼠停在點上要顯示日期、模式、分數（可用 SVG 的 `<title>`）。
     - 少於 2 場時，改顯示文字 `完成至少 2 場測驗後會顯示趨勢`。
     - 圖表下方列出最近 5 場的表格：日期、模式、答對/已作答、答對率、用時。
   - **弱項優先順序**：用 `weakDomains(stats.domainStats, 官方權重)` 列出各 Domain。
     - 每一列包含：Domain 名稱、權重、答對率、樣本數，以及一條長條（長度依 `priority` 比例）。
     - `insufficient` 的 Domain 顯示 `樣本不足（<10 題）`。
     - 前 3 名非 `insufficient` 的 Domain 各有一顆按鈕 `針對此領域練 25 題`，按下後呼叫 `startQuiz(該 Domain 的篩選值, 25, 'instant')`。篩選值要和設定頁 Domain 下拉選單的值相同，請對照 `index.html` 的 `<option value=...>`。
4. 所有顏色都使用 `styles.css` 的既有變數，淺色和深色主題都要看得清楚。375px 手機寬度下不能出現橫向捲動，SVG 寬度要用 `100%` 加上 `viewBox`。

### F. 測試 `tests/quiz-core.test.cjs`（新增，不可刪改既有測試）
- `examTimeLimitSec(150) === 10800`、`examTimeLimitSec(125) === 9000`
- `passTendency` 四種等級的邊界值：24 題、25 題、64%、65%、74%、75%
- `timeInsights`：給定一組秒數時，`avgSec`、`slowIds` 的排序、`rushedWrongIds`、未作答的題目不列入
- `weakDomains`：排序依 `priority`、`insufficient` 排在最後、權重正確代入
- `addSessionToHistory`：不修改原陣列、最多保留 50 筆、新紀錄在最前面
- `parseBackup`：有合法 `sessions` 時保留；不合法時丟出錯誤；沒有 `sessions` 的舊格式仍可匯入

### G. 同步
執行 `python scripts/update_all_stores.py`。

## 允許修改的檔案
- `quiz-core.js`、`script.js`、`index.html`、`styles.css`、`tests/quiz-core.test.cjs`
- 由建置腳本同步產生的 `dist_static/` 同名檔案，以及建置過程中被改寫的 `questions*.json`、`bank-manifest*.json`、`review-data*.json`（內容應該不會變）
- 結果檔 `handoff/20261205-sim-exam-weak-analysis.result.md`

## 不可以做的事
- 不可以改題庫內容（`content/`、`figures/`）。
- 不可以改既有 localStorage key 的名稱或格式。現有使用者的錯題本、收藏、統計、逐題進度都要能繼續使用。
- 不可以改變 `instant`、`exam` 現有的行為。唯一例外是 D 節的作答時間顯示，三種模式都要加。
- 不可以引入新的外部 JS 或 CSS 套件。
- 不可以刪除檔案；不可以 git commit、push、reset、checkout。
- 不可以刪改既有測試讓測試通過。
- 不確定的地方寫進結果檔的「待確認」，不要自己猜。

## 驗收條件
- [ ] `node --check script.js`、`node --check quiz-core.js` 結束碼為 0
- [ ] `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs tests/original-bank.test.cjs tests/reddit-bank.test.cjs` 全部通過，而且包含 F 節列出的新測試
- [ ] `python scripts/update_all_stores.py --check` 結束碼為 0；`dist_static/` 的四個前端檔案和根目錄同名檔案的內容完全相同
- [ ] 跟修改前相比，`questions.json` 的內容沒有變動
- [ ] 在本機瀏覽器（`python -m http.server 8765 --directory dist_static`）手動或用腳本走完以下流程，並把觀察結果寫進結果檔：
  - 選仿真模考、10 題：倒數顯示 `剩 12:00`；第 1 題沒作答時，按下一題無效；作答後可以前往下一題，但不能回上一題；答 3 題後提前交卷，結果頁先顯示推估卡片（3 題少於 25 題，所以顯示「作答題數不足」）。
  - 分析頁出現趨勢區塊（少於 2 場時顯示提示文字）和弱項優先順序。
  - 匯出備份檔裡包含 `sessions`。

## 完成後
寫 `handoff/20261205-sim-exam-weak-analysis.result.md`，內容包括：
- 改了哪些檔案、各新增了什麼
- 驗收指令的實際輸出
- 瀏覽器流程的觀察結果
- 待確認的項目

## Claude 驗收（2026-12-05）：通過
- 執行者：Codex `gpt-6.2-astra`（推理強度 high）。只改了允許的檔案，既有測試沒有被刪改，`questions.json` 沒有變動。node --test 36/36 通過，`update_all_stores --check` 通過，`dist_static/` 已同步。
- 瀏覽器實測（localhost:8765，先清空 localStorage）：
  - 仿真模考 10 題：確認視窗寫「10 題、限時 12 分鐘」；計時器從「剩 11:59」開始倒數；上一題按鈕停用。
  - 沒作答按 N 不會前進；作答後可以前進，按 P 回不去；「只顯示英文」生效。
  - 答 3 題後交卷：先出現推估卡片，顯示「作答題數不足，無法推估」，詳解區塊隱藏；寫入了一筆場次紀錄（sim，限時 720 秒）。
  - 把時鐘撥快：剩 00:58 時計時器變成警示狀態；超過時限後自動交卷，顯示「用時 12:00（時間到自動交卷）」。
  - 分析頁：趨勢圖、最近幾場的表格都有。灌入假統計後，弱項排序為 D1 > D3 > D7 > D8 > D6 > D4 > D2，D5（只有 5 題）標示樣本不足排在最後；按鈕有 3 顆，第一顆開始 25 題 Domain 1 練習。
  - 375px 手機寬度沒有橫向捲動。
- 小瑕疵（不影響功能）：手機上最近幾場的表格欄位太窄，日期和用時會斷行（例如「12:0 / 0」）；趨勢圖的軸標字很小。
- 待決定：「重設歷史統計」目前不會清掉場次紀錄。
