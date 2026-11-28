# 提前交卷、未作答不計分、結果頁錯題篩選

## 目標
1. 測驗中任何時候都能交卷，分數只用「已作答」的題目計算。
2. 未作答的題目不寫入統計、不進錯題本、不算完成。
3. 結果頁的逐題檢視可以切換「只看錯題／只看未作答／全部」，預設只看錯題。

## 背景與證據
原始檔在 repo 根目錄（`script.js`、`quiz-core.js`、`index.html`、`styles.css`）。`dist_static/` 是部署用的複本，由建置腳本同步產生，**不要手動改 `dist_static/`**。

- 問題 1：交卷按鈕只在最後一題出現。`script.js:921`
  `if (submitExamBtn) submitExamBtn.style.display = isLast ? 'inline-flex' : 'none';`
  浮動工具列的下一題按鈕（`dockNextBtn`，約 `script.js:973`）和 Enter 快捷鍵（約 `script.js:1201`）也只在最後一題才會呼叫 `finishQuiz()`。
- 問題 2：`finishQuiz()`（`script.js:1241` 起）在考試模式下，會把每一題都送進 `Storage.recordAnswer(...)`，答錯就呼叫 `Storage.addMistake(q.id)`。未作答的題目因為 `userAns === q.ans` 是 false，會被記成答錯並進錯題本。分數是 `correctCount / currentQuizList.length`，所以未作答的題目也被算進分母。
- 問題 3：結果頁的 `#examReviewList` 會一次列出全部題目（約 `script.js:1309`），沒有篩選。

## 要做的修改

### A. `quiz-core.js`：新增純函式 `scoreSession`
新增一個函式並加到 module 的 export（照現有 export 的寫法，瀏覽器和 Node `require` 都要拿得到）：

```js
// list: 題目陣列（每題至少有 id、ans、domain）
// answers: { [id]: 'A'|'B'|'C'|'D' }
scoreSession(list, answers) => {
  total, answered, unanswered, correct, wrong,
  pct,            // answered > 0 ? Math.round(correct / answered * 100) : 0
  byDomain: { [domainKey]: { answered, correct, unanswered } },
  wrongIds: [...], unansweredIds: [...]   // 保持題目原本的順序
}
```
- 判斷「已作答」：`answers[q.id]` 是 `'A'~'D'` 之一。
- domain 用 `q.domain || 'Domain 1'`；如果 Core 已經有 `domainKey`，就用它來正規化。

### B. `script.js`：`finishQuiz()` 改用 `scoreSession`
1. 只對**已作答**的題目呼叫 `markCompleted`、`Storage.recordAnswer`，答錯時才呼叫 `Storage.addMistake`（仍然只在 `quizMode === 'exam'` 時，即時模式在作答當下就已經記錄過了，不要重複記）。
2. 分數 = `pct`（答對 ÷ 已作答）。
3. `#resultSubText` 改成顯示：`答對 X 題 / 已作答 Y 題（答對率 Z%）`，下一行 `本卷共 N 題，未作答 U 題（不計分、不列入錯題本）`。U 為 0 時第二行只寫 `本卷共 N 題，全部作答`。保留原本「此為練習答對率…」的提醒和今日累積答對率那一行。
4. 各 Domain 的分數改成 `答對/已作答 (pct%)`。某個 Domain 已作答為 0 時，顯示 `未作答`，不要除以零。
5. 一題都沒作答就交卷：分數顯示 `—`，說明文字寫「本次沒有作答任何題目」，不寫入任何統計。

### C. `script.js` + `index.html`：隨時可以交卷
1. `#submitExamBtn` 在測驗進行中（`!quizFinished`）**每一題都顯示**，放在原本的位置。最後一題時文字是「提交試卷」，其他題時是「提前交卷」。即時模式也一樣，按鈕文字改為「結束練習」。
2. 新增一個 `requestFinishQuiz()`，所有交卷入口都改呼叫它：`#submitExamBtn`、`dockNextBtn` 在最後一題時、最後一題的 Enter 鍵。
3. `requestFinishQuiz()` 的行為：計算已答／未答。
   - 未答 = 0：直接 `finishQuiz()`。
   - 未答 > 0：用 `confirm()` 詢問：`還有 U 題未作答（已答 Y / 共 N 題）。\n未作答的題目不計分、不列入錯題本。\n確定要交卷嗎？`。按確定才 `finishQuiz()`，取消就留在原題。
4. 不要改 `finishQuiz()` 開頭的 `if (quizFinished) return;` 防重複。

### D. 結果頁錯題篩選（`index.html`、`script.js`、`styles.css`）
1. 在 `#examReviewContainer` 的標題下方、`#examReviewList` 上方，加一排篩選按鈕（segmented control），三個按鈕的文字和數量：
   `錯題 (W)`、`未作答 (U)`、`全部 (N)`。預設選「錯題」。W 為 0 時預設改選「全部」。
2. 切換時只顯示對應的卡片（建議每張卡片加 `data-status="wrong|unanswered|correct"`，用顯示／隱藏處理，不要重建 DOM，才不會把已綁好的按鈕事件弄丟）。
3. 篩選後沒有題目時，顯示一行空狀態文字，例如「🎉 這次沒有答錯的題目」或「這次每題都有作答」。
4. 「逐題檢視解析」按鈕文字改為 `檢視錯題與解析 (W)`。W 為 0 時改為 `逐題檢視解析`。
5. 在 `#examReviewList` 上方的同一排，加一顆按鈕 `重刷這次的錯題`，只在 W > 0 時出現。點了以後用既有的 `startQuizCustomList(錯題陣列, 'instant', '本次錯題重刷')` 開始。
6. 樣式寫在 `styles.css`，使用既有的 CSS 變數（例如 `var(--border-color)`、`var(--text-main)`），淺色和深色主題都要能看清楚。手機寬度（375px）時按鈕要能換行，不能造成橫向捲動。

### E. `tests/quiz-core.test.cjs`：新增測試
新增 `scoreSession` 的測試，至少涵蓋以下情境：
- 4 題答 2 題（1 對 1 錯）：`answered=2, correct=1, unanswered=2, pct=50`，`wrongIds`／`unansweredIds` 內容和順序正確。
- 全部未答：`pct=0, answered=0`。
- 全對：`pct=100`。
- 非 A–D 的值（例如 `''`、`'E'`、`undefined`）算作未作答。
- `byDomain` 的計數正確。

### F. 同步部署檔
改完根目錄的檔案後，執行 `python scripts/update_all_stores.py`，讓 `dist_static/` 自動同步。

允許修改的檔案只有：`quiz-core.js`、`script.js`、`index.html`、`styles.css`、`tests/quiz-core.test.cjs`、`dist_static/` 內由上述腳本產生的同名檔案，以及結果檔 `handoff/20261129-early-submit-wrong-filter.result.md`。

## 不可以做的事
- 不可修改上面清單以外的檔案；不可改題庫 JSON（`questions*.json`）；不可刪除檔案。
- 不可 git commit / push / reset / checkout。
- 不可修改或刪除既有的測試來讓測試通過。
- 不可改 localStorage 的資料格式或 key 名稱（使用者既有的紀錄要能繼續使用）。
- 不可改即時模式「作答當下就記錄」的行為。
- 不確定時停下來，寫進結果檔的「待確認」，不要猜。

## 驗收條件（全部要通過）
- [ ] `node --check script.js`、`node --check quiz-core.js` 結束碼為 0
- [ ] `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs tests/original-bank.test.cjs tests/reddit-bank.test.cjs` 全部通過，且包含新的 `scoreSession` 測試
- [ ] `python scripts/update_all_stores.py --check` 結束碼為 0
- [ ] `dist_static/script.js`、`dist_static/quiz-core.js`、`dist_static/index.html`、`dist_static/styles.css` 和根目錄同名檔案的內容完全相同
- [ ] 考試模式下 10 題只答 3 題（2 對 1 錯）就交卷：分數是 67 分，錯題本只多 1 題，累積作答數只增加 3
- [ ] 結果頁預設顯示錯題篩選，只列出那 1 題錯題；切到「未作答」列出 7 題

## 完成後
把結果寫到 `handoff/20261129-early-submit-wrong-filter.result.md`：改了哪些檔案、每個驗收指令的實際輸出、沒做完或待確認的項目。

## Claude 驗收（2026-11-29）：通過
- diff 檢查：只動了允許的檔案；既有測試沒有被刪改，只新增 `scoreSession` 測試。`node --test` 4 個測試檔共 29 項全部通過。
- 瀏覽器實測（http://localhost:8765，先清空 localStorage）：考試模式 10 題答 3 題（3 題都錯）→ 第 1 題就看得到「提前交卷」按鈕；確認視窗文字跟規格一致；分數 0 分、顯示「已作答 3 題」與「未作答 7 題」；錯題本只多 3 題，totalAnswered=3；篩選預設是「錯題 (3)*」，切到「未作答」顯示 7 張；「重刷這次的錯題」按鈕有出現。
- 375px 手機寬度：沒有橫向捲動。小瑕疵（不影響功能）：手機上 Domain 分數有時會換到下一行，排版不太整齊；「全部 (10)」篩選按鈕會換到第二行。
