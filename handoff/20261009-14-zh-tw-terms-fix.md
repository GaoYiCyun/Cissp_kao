# 14｜補修在地化用語：用戶端、乙太網路、協議、驗證碼

## 背景（Claude 抽查 10-fix1 與 13 時發現）
`handoff/10-zh-tw-glossary.md` 已經補上以下規則，請依照修正：

1. **「用戶端」被誤改成「使用者端」**：官方題本 Q2026，鴻鵠題庫 Q120、307、333、801、802、949、1652、1823、1835、1858。client 在台灣的正確說法就是「用戶端」，要改回「用戶端」（例如「用戶端驗證」「用戶端憑證」）。
2. **「以太網」應為「乙太網路」**：官方題本 17 題（319、328、333、342、371、375、377、378、379、384、397、645…，以全文搜尋為準），鴻鵠題庫 Q889。Q1222 的「千兆以太網路」改成「Gigabit 乙太網路」。
3. **「互助協定」應為「互助協議」**：官方題本 Q669、Q1141。
4. **Q324**：「數字密碼」應為「數字驗證碼」。原文是 "SMS messages to provide a numeric code"。

## 要修改的檔案（只能改中文欄位）
- 官方題本：`content/official_practice_tests_3rd_translated.json`（`*_zh`）、`content/official_bank_overrides.json`（`zh_fixes`、`scenarios[].zh`）
- 補充題：`content/supplemental_2024_questions.json`
- 鴻鵠題庫：`content/classic_honghu_questions.json`

每一處都要依上下文判斷，不可以整檔批次取代。每一處修改都記錄到 `handoff/work/14/changes.jsonl`。完成後執行 `python scripts/update_all_stores.py`。

## 不可以做的事
- 不可修改英文欄位、答案、題號，也不可修改 `content/supplemental_practice_questions.json`。這個檔案目前由另一個工作（11）處理中。
- **不可修改任何 `handoff/check_*.py`**。
- 一律用 Python 以 UTF-8 寫檔。暫存檔只能放在 `handoff/work/14/`。不可刪除檔案；不可 git commit / push / reset。

## 驗收條件
- [ ] 兩套題庫的中文欄位中，「使用者端」「以太網」「互助協定」「數字密碼」都出現 0 次
- [ ] `python handoff/check_10_localization.py` 與 `python handoff/check_13_classic.py` 中，除了「Q3044 存在…問題」之外，沒有新增其他問題（Q3044 屬於 11 處理的題目）
- [ ] `python scripts/update_all_stores.py --check` 通過
