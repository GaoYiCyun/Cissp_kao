# 12-fix1｜補上可選取文字，並修正複製功能的兩個問題

## 背景（Claude 驗收 12 的結果）
Ctrl／⌘／Alt 修飾鍵排除、選字時不作答、「複製題目」按鈕與格式都已完成。但還有以下問題：

1. **`styles.css` 完全沒有修改**：選項仍然是 `user-select: none`（約第 878–884 行，`.option-item, .option-btn` 規則），滑鼠無法反白選項文字。規格第 2 點沒有完成。
2. **複製功能用 `innerHTML` 去除標籤**：`stripHtml()` 把題目文字設給 `tmp.innerHTML`。即使是不在畫面上的元素，`<img onerror>` 這類內容仍然會被執行，違反本專案「不渲染注入 HTML」的原則（見 `tests/quiz-core.test.cjs` 的 "explanation formatting never renders injected HTML"）。題庫文字本身就是純文字，不需要解析 HTML。
3. **`keydown` 中的 `Y` 快捷鍵處理重複寫了兩次**。

## 要做的修改
1. **`styles.css`**
   - 把選項上的 `user-select: none` 改為 `user-select: text`，並加上 `-webkit-user-select: text`。
   - 對以下元素加上 `user-select: text; -webkit-user-select: text;`：題幹 `#questionPrompt`、`#questionEnPrompt`、選項文字 `.option-item .opt-text`、回饋與解析區（`#feedbackBox`，或實際使用的 id／class，以及其中的解析與逐項解析元素）。
   - `cursor` 維持 pointer，不要影響點選作答的外觀。
2. **`script.js` 的 `stripHtml()`**：改成不使用 `innerHTML`。只要把 `<br>` 換成換行，再用正規表示式移除 `<...>` 標籤即可，例如 `text.replace(/<br\s*\/?>/gi, '\n').replace(/<[^>]*>/g, '')`。
3. **`script.js`**：刪除重複的 `Y` 快捷鍵區塊，只保留一個。
4. 執行 `python scripts/update_all_stores.py`，更新版本號並同步到 `dist_static/`。

## 不可以做的事
- 同 12。只可修改 `styles.css`、`script.js`，以及建置時產生的檔案。
- 一律用 Python 以 UTF-8 寫檔。暫存檔只能放在 `handoff/work/12/`。

## 驗收條件
- [ ] `node --check script.js`、`node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs` 通過
- [ ] `python handoff/check_08_assets.py`、`python scripts/update_all_stores.py --check` 通過
- [ ] `script.js` 的複製相關程式碼中沒有出現 `innerHTML`
- [ ] `styles.css` 中選項規則不再是 `user-select: none`
