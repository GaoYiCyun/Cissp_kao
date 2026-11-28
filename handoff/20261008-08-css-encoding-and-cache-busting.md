# 08｜修復 styles.css 編碼損壞＋前端資源加版本號（避免快取）

## 背景（Claude 在瀏覽器實測時發現）
1. **`styles.css` 損壞**：檔案中段混入一段 UTF-16 文字，共 134 個 NUL 位元組。這段應該是上一次用 PowerShell `>>` 追加 `.question-figure` 規則時，以錯誤編碼寫進去的。
   - 結果：瀏覽器的 CSS 解析從這裡開始失效。手機上 `.question-figure` 的 `max-width` 沒有生效，圖片撐到 1002px，超出畫面。
   - 位置：第 1490 行附近。同一條規則前面有一段 UTF-16 的重複內容，後面才是正常的 UTF-8 版本。
2. **快取導致整個測驗無法開始**：`index.html` 用 `<script src="quiz-core.js">`、`<script src="script.js">`、`<link href="styles.css">` 載入資源，沒有版本號。
   - 瀏覽器會拿到新的 `script.js`，卻繼續用快取裡舊的 `quiz-core.js`，出現 `Core.expandScenarioSets is not a function`，按「開始練習」完全沒有反應。
   - Claude 在本機已經重現這個問題。正式網站上，曾經開過網站的使用者也會遇到。

## 要做的修改
1. **修復 `styles.css`**：刪除那段 UTF-16 內容，也就是所有 NUL 位元組所在的整段。
   - 保留正常的 UTF-8 規則：`.question-figure`、`.figure-zoom-overlay` 等。
   - 整個檔案存成 UTF-8（不加 BOM），不可以有任何 NUL。
   - 確認其他既有規則都沒有被刪掉，例如手機版浮動列、題組標籤。
   - **之後一律用 Python 以 `encoding="utf-8"` 寫檔，不要再用 PowerShell 的 `>>`、`Out-File`、`Add-Content`。**
2. **資源加版本號**：在 `scripts/update_all_stores.py` 的建置流程最後新增一個步驟：
   - 計算 `styles.css`、`quiz-core.js`、`script.js` 各自內容的 SHA-256，取前 10 碼。
   - 把根目錄 `index.html` 裡對應的引用改成 `styles.css?v=<hash>`、`quiz-core.js?v=<hash>`、`script.js?v=<hash>`。已經有 `?v=` 的就更新為新值。
   - 把 `index.html` 複製到 `dist_static/index.html`。
   - 這樣以後只要內容有改，版本號就會自動跟著改。
3. 執行 `python scripts/update_all_stores.py`，並同步 `dist_static/`。

## 不可以做的事
- 只可修改：`styles.css`、`index.html`、`scripts/update_all_stores.py`、`dist_static/` 中對應的檔案，以及重建時產生的題庫檔。
- 不可修改 CSS 規則的內容（只能移除損壞的那段）、JS 邏輯、題目、測試。
- 暫存檔只能放在 `handoff/work/08/`。不可刪除檔案；不可 git commit / push / reset。

## 驗收條件
- [ ] `python handoff/check_08_assets.py` 顯示 `ALL CHECKS PASSED`
- [ ] `python handoff/check_07_scenario_sets.py`、`python handoff/check_03_figures.py` 仍然顯示 `ALL CHECKS PASSED`
- [ ] `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs` 全部通過

## 完成後
寫 `handoff/20261008-08-css-encoding-and-cache-busting.result.md`。
