# 16｜首頁題庫說明文字與清單標籤修正

## 背景
1. `script.js` 第 340 行，官方題庫的首頁說明文字把數字寫死了：
   `官方題本 1,300 題（其中 ${missingCount} 題需原書附圖）＋ 2024 補充題 50 題`
   目前題庫實際有 1750 題，其中 400 題「補充題・AI 模擬題」（`source_bank === 'supplemental-ai-practice'`）沒有算進去。
2. `script.js` 第 1281 行附近，錯題本與收藏清單的標籤，官方題庫一律顯示「AI 編修・非獨立驗證」或「補充題・待查證」，這是舊題庫時代的文字，與答題畫面的標籤（`currentQualityTag` 的邏輯）不一致。

## 要做的修改（只改 `script.js`，改完執行 `python scripts/update_all_stores.py` 以更新版本號並同步到 `dist_static/`）
1. **首頁說明文字（官方題庫）**：依 `allQuestions` 的 `source_bank` **實際計算**各類題數，不可以寫死任何數字。格式如下：
   `官方題本 {官方題數} 題（其中 {缺圖題數} 題需原書附圖）＋ 2024 補充題 {補充題數} 題 ＋ AI 模擬題 {模擬題數} 題`
   - 數字用 `toLocaleString('zh-TW')` 格式化。
   - 缺圖題數為 0 時，省略「（其中 0 題需原書附圖）」這一段。
   - 某一類題數為 0 時，省略該段。
2. **錯題本與收藏清單的標籤**：抽出一個共用函式，例如 `qualityTagFor(q)`，讓答題畫面與清單共用同一套規則：
   - 官方題本：`官方題本`、`官方題本・Practice Test N`、`官方題本・附原書圖`、`原書附圖題・本站未附圖`
   - 2024 補充題：`補充題・2024 新考點（AI 撰寫）`
   - AI 模擬題：`補充題・AI 模擬題`
   - 鴻鵠題庫：`鴻鵠題庫・QA 通過`、`鴻鵠題庫・待複核`
   
   `is-provisional` 樣式的判斷維持原本的邏輯。
3. 標籤文字要用 `textContent` 或既有的 `escape()` 函式輸出，不可以把未跳脫的資料放進 `innerHTML`。

## 不可以做的事
- 只可修改 `script.js`，以及建置時產生的 `index.html` 和 `dist_static/` 內的檔案。
- **不可修改任何 `handoff/check_*.py`**、測試或題庫。
- 一律用 Python 以 UTF-8 寫檔。暫存檔只能放在 `handoff/work/16/`。不可刪除檔案；不可 git commit / push / reset。

## 驗收條件
- [ ] `node --check script.js`、`node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs` 通過
- [ ] `python handoff/check_08_assets.py`、`python scripts/update_all_stores.py --check` 通過
- [ ] `script.js` 中不再出現寫死的「1,300 題」或「50 題」
- [ ] Claude 會在瀏覽器實測首頁說明文字，以及錯題本、收藏清單的標籤
