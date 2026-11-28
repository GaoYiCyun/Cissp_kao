# 05｜手機版浮動答題列修正＋首頁可切換題庫來源

## 目標
1. 手機上答題時，底部浮動答題列不再擋住題目、選項與解析。
2. 首頁可以選擇題庫來源：「官方題本＋2024 補充題（1350 題）」或「鴻鵠精選題庫（1319 題）」。兩套題庫的錯題本、收藏、戰績分開記錄，互不干擾。

## 背景與證據
**手機版問題**（Claude 在 375×812 視窗實測）：
- `.quiz-floating-dock` 在手機上被擠成約 **241px 高**：「第 1/10 題」變成直排，蓋住選項 C、D 和解析。
- 整頁寬 382px，大於視窗的 375px，畫面會左右滑動。原因是 `@media (max-width:768px)` 裡的 `.pill-btn { white-space: nowrap; }` 讓題數按鈕列超出版面。
- 頁面底部沒有預留浮動列的高度，最後的解析和按鈕會被蓋住。
- 相關程式：`styles.css` 第 693–825 行（浮動列）與第 1441 行（手機版 media query）；`index.html` 第 251 行。

**題庫來源**：
- 目前網站只用 `questions.json`（官方題本 1300 題＋補充題 50 題）。
- 使用者要保留原本的鴻鵠題庫。Claude 已從 git HEAD 取出，存成 `content/classic_honghu_questions.json`（1319 題，id 5–1858）。
- 鴻鵠題庫的狀態：733 題 `approved`、586 題 `provisional`。大部分題目有 `opt_x_exp` 逐項解析。但缺少 `content_hash`、`a_en`–`d_en`、`practice_test` 等欄位。
- 兩套題庫的 id 範圍重疊，所以錯題本、收藏、戰績**必須分開儲存**。

## 要做的修改

### A. 建置流程：`scripts/update_all_stores.py`
1. 讀取 `content/classic_honghu_questions.json`，輸出 `questions-classic.json` 和 `bank-manifest-classic.json`，根目錄與 `dist_static/` 各一份。
   - manifest 的格式與 `bank-manifest.json` 相同，要能通過 `quiz-core.js` 的 `validateBank`（`version`、`published_questions`、`question_hashes`、`aliases`）。
2. 鴻鵠題目的處理：
   - **不改任何題目內容**：`q`、選項、`ans`、解析都不動。
   - 只補缺少的欄位：`a_en`–`d_en` 用空字串，`practice_test` 為 null，`source_reference` 為空字串。
   - `quality_flags` 保留原值；沒有這個欄位的就給空陣列。
   - `content_hash` 用既有的 `digest()` 計算。
   - `shuffle_safe` 的判斷規則與官方題相同：題目、選項或解析中有字母指稱或「以上皆是」的題目，設為 false。
3. 官方題庫的輸出（`questions.json`、`bank-manifest.json`）**內容必須與修改前完全相同**。

### B. 前端：`index.html`、`script.js`、`styles.css`（改完同步到 `dist_static/`）
1. **題庫來源選單**：
   - 在首頁「建立測驗」區塊最上方新增，`id="setupBank"`。
   - 選項 `official` 顯示「官方題本＋2024 補充題」，選項 `classic` 顯示「鴻鵠精選題庫」。
   - 選擇存在 localStorage 的 `cissp_bank_source`，預設為 `official`。
   - 切換時重新載入對應的題庫與 manifest，並更新標頭的「N 題可用題庫」與首頁統計。
2. **分開儲存**：
   - `classic` 沿用目前的 localStorage 鍵名，因為舊紀錄就是在舊題庫時期累積的。
   - `official` 的錯題、錯題紀錄、收藏、戰績、題庫版本，鍵名一律加上前綴 `official_`。
   - 切換題庫後，錯題本、收藏、戰績只顯示該題庫的資料。
3. **品質篩選依題庫不同**：
   - `official`：維持「標準練習：排除需要原書附圖的題目」／「完整練習」。
   - `classic`：恢復舊版的「嚴格模式：僅使用 QA 通過題目」（只用 `approved`）／「完整練習：包含尚待人工複核題目」。
4. **領域選單**：「Practice Test 1–4」只在 `official` 顯示。
5. **題目標籤**：
   - `classic`：`approved` 顯示「鴻鵠題庫・QA 通過」，其他顯示「鴻鵠題庫・待複核」。
   - `official`：維持現行的標籤。
6. **首頁說明文字**：把「AI 編修 1,287 題；完整練習 1,350 題…」改成依目前題庫正確計算。例如：
   - 官方：「官方題本 1,300 題（其中 N 題需原書附圖）＋ 2024 補充題 50 題」
   - 鴻鵠：「QA 通過 733 題；完整練習 1,319 題」
7. **答題畫面**：
   - 回饋標題「回答正確／錯誤」前只保留**一個**圖示，目前有兩個。
   - 題目資訊列不要顯示「考綱 待定位」：沒有細項考綱時，整段不顯示。

### C. 手機版浮動答題列：`styles.css`（必要時改 `index.html`／`script.js`）
1. 在 `@media (max-width: 768px)` 中：
   - 浮動列改成貼齊底部、滿版寬度：`left:0; right:0; bottom:0; transform:none; width:100%; border-radius` 只留上方圓角。
   - 加上 `padding-bottom: env(safe-area-inset-bottom)`。
   - 內容維持**單列**：`◀`、A B C D、`下一題`。「第 X / N 題」和對錯統計縮成一行小字；放不下就隱藏統計，只留「X/N」。
   - **整個浮動列高度不可超過 72px**。
   - 動畫 `floatUp` 在手機版改用不含 `translateX(-50%)` 的版本，或直接停用。
2. 答題畫面顯示時，頁面底部要留出浮動列的高度（例如 `.quiz-active` 加上 `padding-bottom: 96px`），捲到最底時，解析與卡片內的按鈕都不會被蓋住。
3. 修正手機版水平溢出：題數按鈕列改成自動換行（`flex-wrap: wrap`），或讓這一列自己左右捲動。整頁的 `scrollWidth` 不可大於視窗寬度。
4. 桌面版（寬度 > 768px）的外觀維持不變。

### D. 建置
執行 `python scripts/update_all_stores.py`。

## 不可以做的事
- 只可修改：
  - `scripts/update_all_stores.py`、`index.html`、`script.js`、`styles.css`
  - `dist_static/` 內對應的檔案
  - 新增的 `questions-classic.json`、`bank-manifest-classic.json`（根目錄與 `dist_static/` 各一份）
  - 重建產生的檔案
- 不可修改 `content/classic_honghu_questions.json`、`content/` 下的其他題目檔、`quiz-core.js`、測試、驗收腳本。
- 不可改變任何題目的內容或答案。
- 暫存檔只能放在 `handoff/work/`。不可刪除檔案；不可 git commit / push / reset。

## 驗收條件
- [ ] `python handoff/check_05_ui.py` 顯示 `ALL CHECKS PASSED`
- [ ] `node --check script.js` 與 `node --test tests/quiz-core.test.cjs` 通過
- [ ] Claude 會在瀏覽器以 375×812 與桌面尺寸實測：
  - 浮動列高度 ≤ 72px；捲到最底時解析不被遮住；整頁沒有水平溢出。
  - 兩套題庫都能切換、開始測驗、作答；兩邊的錯題本互不混用。

## 完成後
把結果寫到 `handoff/20261008-05-ui-mobile-and-bank-switch.result.md`，內容包括：
- 改了哪些檔案
- localStorage 鍵名對照表
- 驗收指令的輸出
- 待確認事項

## Claude 驗收（2026-10-08）
結論：**通過**。
- 第一次執行時，`index.html` 不在 agy 的寫入白名單，前端完全沒改。經使用者同意更新白名單後重跑，這次完成。
- 自動檢查：`check_05_ui.py` 顯示 ALL CHECKS PASSED；`node --check` 通過；quiz-core 測試 10/10 通過。官方 `questions.json` 沒有被改動。
- 鴻鵠題庫：1319 題，內容沒有被改動，hash 與 manifest 都正確。
- 瀏覽器實測（375×812）：
  - 浮動列變成貼底單列，高度 54–58px；捲到最底時，解析與卡片按鈕都完整露出。
  - 整頁寬度 = 視窗寬度，沒有水平溢出。
  - 回饋標題只剩一個圖示；「考綱 待定位」已不顯示。
  - 首頁說明文字改為「官方題本 1,300 題（其中 63 題需原書附圖）＋ 2024 補充題 50 題」。
- 題庫切換實測：
  - 官方題庫的錯題寫入 `official_cissp_mistakes`，鴻鵠題庫寫入 `cissp_mistakes`，兩邊互不顯示。
  - 鴻鵠題庫恢復「嚴格模式」篩選、「鴻鵠題庫・QA 通過」標籤和逐項剖析，Practice Test 選項已隱藏。
- 桌面版外觀維持原樣，console 沒有錯誤。
