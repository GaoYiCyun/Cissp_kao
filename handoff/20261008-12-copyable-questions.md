# 12｜題目、選項、解析可複製，以及「複製題目」按鈕

## 背景（Claude 查到的原因）
1. **Ctrl+C 會被當成選答案 C（bug）**：`script.js` 約第 1008 行的全域 `keydown` 快捷鍵，沒有排除 Ctrl／⌘／Alt。按 Ctrl+C 時，會觸發 `keyMap['c']` 選取 C，並且 `preventDefault()`，所以複製被擋掉，答案也被誤選。Ctrl+A、Ctrl+B、Ctrl+D 也有同樣問題。
2. **選項文字無法選取**：選項是 `<button class="option-item">`，`styles.css` 約第 878–884 行對選項設了 `user-select: none`。拖曳選字時，也會被當成點選作答。

## 要做的修改（只改 `script.js`、`styles.css`，必要時改 `index.html`）
1. **快捷鍵**：在全域 `keydown` 處理函式的最前面加上判斷：
   - 只要 `e.ctrlKey || e.metaKey || e.altKey`，就直接 `return`，不攔截任何系統快捷鍵。
   - 目前有選取文字時（`window.getSelection().toString().trim()` 不是空字串），A–D、1–4 不觸發作答。
2. **可選取**：
   - 題幹（中、英）、選項文字、回饋區、解析、逐項解析，都設為 `user-select: text`。
   - 選項按鈕仍然可以點選作答。但如果點擊當下有選取文字，而且選取範圍在選項內，就視為「選字」，不作答。
   - 手機長按選字時，也不可以觸發作答。
3. **「複製題目」按鈕**：
   - 放在題目資訊列，與「英文原題」「收藏」並列。顯示圖示加上「複製」，快捷鍵為 `C` 以外、未使用的鍵，例如 `Y`；沒有適合的鍵也可以不設快捷鍵。
   - 點擊後，用 `navigator.clipboard.writeText` 複製純文字。瀏覽器不支援時，改用暫時的 `<textarea>` 搭配 `document.execCommand('copy')`。
   - 複製格式如下。「中文題幹」與「英文題幹」的位置換成實際內容：選項使用**目前畫面顯示的字母與順序**（選項已被打亂）。
     ```
     【CISSP 題目】題號 308（Domain 4：通訊與網路安全・官方題本）
     中文題幹
     (A) …  (B) …  (C) …  (D) …

     English:
     英文題幹
     (A) …  (B) …  (C) …  (D) …
     ```
   - 若這題已作答（即時對答模式），再附上：
     ```
     你的答案：B　正確答案：B
     解析：…
     ```
   - 模擬考模式在交卷前**不可**附上答案與解析。
   - 有附圖的題目加上一行「（本題附原書圖片）」。
   - 情境題組要包含情境文字。
   - 複製成功時，用既有的 `showToast` 顯示「已複製題目」。
4. 執行 `python scripts/update_all_stores.py`，更新 `index.html` 的版本號，並同步到 `dist_static/`。

## 不可以做的事
- 不可修改題庫、`quiz-core.js`、測試、驗收腳本、`content/`。
- 不可破壞既有功能：題庫切換、各題庫分開儲存紀錄、手機浮動列、附圖、題組、既有快捷鍵（A–D、N／P、E、S）。
- 一律用 Python 以 UTF-8 寫檔。暫存檔只能放在 `handoff/work/12/`。不可刪除檔案；不可 git commit / push / reset。

## 驗收條件
- [ ] `node --check script.js`，以及 `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs` 通過
- [ ] `python handoff/check_08_assets.py` 與 `python scripts/update_all_stores.py --check` 通過
- [ ] Claude 會在瀏覽器實測：
  - Ctrl+C 不會選到 C。
  - 可以反白選取題幹與選項。
  - 「複製題目」複製出的格式正確，選項字母與畫面一致。
  - 作答前後、模擬考交卷前，複製的內容都符合上面的規則。

## 完成後
寫 `handoff/20261008-12-copyable-questions.result.md`。

## Claude 驗收（2026-10-08，含 fix1）
結論：**通過，已部署**。

**第一輪不通過的原因**
- `styles.css` 沒有任何修改，選項文字仍然無法選取。
- 複製功能用 `innerHTML` 去除標籤。
- `Y` 快捷鍵重複寫了兩次。

fix1 已全部修正。

**自動檢查**
- `node --check` 通過。
- 測試 16/16 通過。
- `check_08`、`update_all_stores --check` 通過。

**瀏覽器實測**
- 按 Ctrl+C 不會選到答案。
- 題幹與選項可以反白（`user-select: text`）；有選取文字時點選項不會作答。
- 「複製題目」：
  - 作答前只複製題目和選項；作答後附上你的答案、正確答案與解析。
  - 模擬考交卷前不附答案。
  - 選項字母與畫面一致。

**部署方式**
- 只上線前端：題庫檔沿用線上的 `00a1c077`。10、11 還沒通過驗收，所以這次不上線。
- 線上已確認有 Ctrl 防護、複製按鈕、`user-select: text`，題庫版本維持 `00a1c077`／1350 題。
