# 10-fix1｜修正整批取代造成的錯誤，並補完剩下的大陸用語

## 背景（Claude 驗收 10 的結果）
574 題的中文已經在地化，大部分用語都改對了，英文、答案、題號也沒有被動到。但 `python handoff/check_10_localization.py` 還有 7 類問題沒過：

| 問題 | 次數 | 原因與正確做法 |
|---|---|---|
| 「演演算法」 | 42 | 把「算法」整批取代成「演算法」，連原本已經是「演算法」的地方也被取代了，應為「演算法」 |
| 服務水準／等級「協定」 | 17 | 依用語表，SLA 要保留「協議」，正確寫法是「服務水準協議」或「服務等級協議」 |
| 「資資訊」等重複字 | 6 | 同樣是重複取代造成，也要檢查「使使用者」「透透過」「存存取」 |
| 代碼 | 190 | 指程式時改為「程式碼」；錯誤代碼、狀態代碼、代碼簽章等專有名詞，依台灣慣用說法判斷，例如「錯誤碼」「狀態碼」「程式碼簽章」 |
| 操作系統 | 10 | 作業系統 |
| 字段 | 6 | 欄位 |
| 字元串／字符串 | 6 | 字串 |

**這些錯誤就是整批取代造成的**。規格明文禁止這種做法，這次務必逐處依上下文判斷。

## 要做的修改
1. 在 `handoff/20261008-10-zh-tw-localization.md` 列出的中文欄位中，修正上表所有問題。
2. 每一處修改都要依上下文判斷，並記錄到 `handoff/work/10/changes-fix1.jsonl`，每一行的格式固定為 `{"id":..., "field":..., "before":..., "after":...}`。
3. 執行 `python scripts/update_all_stores.py`。

## 不可以做的事
- 同 10 的規格。
- 不可以用 `str.replace` 或正規表示式對整個檔案批次取代。可以用程式找出候選位置，但寫入時要逐處決定。
- 不可修改 `content/supplemental_practice_questions.json`、`scripts/update_all_stores.py`、`script.js`，這些屬於另一個工作（11）。

## 驗收條件
- [ ] `python handoff/check_10_localization.py` 顯示 `ALL CHECKS PASSED`
- [ ] `python scripts/update_all_stores.py --check` 通過
- [ ] `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs` 通過
