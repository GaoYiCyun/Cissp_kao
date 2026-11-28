# 17 本機模型翻譯審核工具（只產報告，不改題庫）

## 目標
新增一支 Python 腳本，呼叫本機 LM Studio 上的 Qwen3-14B 模型，逐題比對題庫的中文翻譯和英文原文，找出語意錯誤、否定詞遺漏、大陸用語、漏譯等問題，輸出可續跑的 JSONL 結果檔和 Markdown 報告。**這個階段只產報告，絕對不修改任何題庫或 `content/` 檔案**；修正會在下一份規格處理。

## 背景與證據
- 題庫 `questions.json` 有 1750 題，`questions-classic.json` 有 1319 題，每題都有中文欄位 `q,a,b,c,d,exp` 和對應的英文欄位 `q_en,a_en,b_en,c_en,d_en,exp_en`（classic 題庫的 `exp_en` 可能不存在或為空，不存在就略過該欄），另有 `ans`（A–D）和 `content_hash`。
- 結構檢查都通過，但仍殘留大陸用語，例如「用戶」35 處（題號 417、418、419、492、1087…）、「帶寬」7 處（348、375、573、701）、「數據」4 處（234、809、810、811）、「登錄」2 處（3172、3326）、「內存」1 處（3233）。語意層面的問題（否定詞、答案區別、漏譯）需要逐題比對英文才看得出來，人工審 3000 多題的成本太高，所以改用本機模型初篩。
- 本機模型服務：LM Studio，網址是跟 OpenAI 相容的 `http://localhost:1234/v1`，模型識別名稱是 `qwen3-14b`，速度約每秒 10 個 token，所以輸出要盡量短。
- 用語標準：`handoff/10-zh-tw-glossary.md`（台灣用語對照表、固定 CISSP 術語、不可以改的東西）。

## 要做的修改（只能新增下列兩個檔案）

### 1. 新檔案 `scripts/local_translation_review.py`
只使用 Python 標準函式庫（`urllib.request`、`json`、`argparse` 等），**不要**依賴 `openai`、`requests` 或 `pytest`。

**命令列參數**
| 參數 | 預設值 | 說明 |
|---|---|---|
| `--bank` | `official` | `official` 讀 `questions.json`；`classic` 讀 `questions-classic.json` |
| `--ids` | 無 | 逗號分隔的題號，只審這些題 |
| `--limit` | 無 | 最多審幾題（在略過已審題目之後計算） |
| `--base-url` | `http://localhost:1234/v1` | |
| `--model` | `qwen3-14b` | |
| `--out` | `data/local_review/<bank>.jsonl` | 結果檔，資料夾不存在就建立 |
| `--report` | `data/local_review/<bank>-report.md` | |
| `--timeout` | `300` | 單次請求秒數 |
| `--report-only` | 關 | 不呼叫模型，只用現有的 JSONL 重新產生報告 |
| `--dry-run` | 關 | 只印出第一題的完整請求內容（system＋user），不送出 |

**流程**
1. 啟動時（`--report-only`、`--dry-run` 除外）先 `GET {base-url}/models`，確認 `--model` 在清單裡。連不上或找不到模型時，印出中文說明並以結束碼 2 結束，說明要包含這兩行：
   `lms server start`
   `lms load qwen/qwen3-14b --identifier qwen3-14b --gpu max -c 8192`
2. **可續跑**：讀取現有的 JSONL，凡是 `(id, content_hash)` 已有紀錄、而且沒有 `error` 的題目就略過。題目內容變了（hash 不同）要重審。
3. **規則預檢**（不用模型）：對每題的中文欄位，用 `handoff/10-zh-tw-glossary.md`「一定要改」表格第一欄中、能明確判斷的詞做比對，至少包含：網絡、信息、數據、用戶、軟件、硬件、服務器、默認、缺省、視頻、鏈接、接口、質量、激活、登錄、調試、黑客、帶寬、內存、算法。命中就記到 `rule_hits`，格式為 `[{"field":"exp","term":"用戶"}]`。
   - 「用戶端」不算命中「用戶」。
   - 這份清單直接寫成腳本裡的常數，不要在執行時解析 Markdown。
4. **模型審核**：每題送一次 `POST {base-url}/chat/completions`：
   - `temperature: 0`、`max_tokens: 700`
   - `response_format`：`{"type":"json_schema","json_schema":{"name":"zh_review","strict":true,"schema":<下方 schema>}}`
   - system prompt：用繁體中文寫，內容包含審核規則（見下方「system prompt 要點」）。另外把對照表中的「固定 CISSP 術語」和「不可以改的東西」兩段，以常數字串放進 prompt。
   - user 訊息：一個 JSON，包含 `id`、`ans`，以及每個欄位的 `{"en":..., "zh":...}`（欄位為 q、a、b、c、d、exp；英文為空的欄位就不放），結尾加上 ` /no_think`。這是 Qwen3 關閉思考模式的開關，可以省下大量 token。
   - 回傳的 JSON 要驗證：`issues[].field` 必須是本題有送出的欄位；不合格的 issue 丟掉，並記到 `dropped_issues` 的計數。
   - 網路錯誤、逾時或 JSON 解析失敗時，重試 1 次；仍然失敗就寫入 `{"id","content_hash","error":"..."}`，然後繼續下一題，不可中斷整批。
5. **每審完一題就馬上 append 一行到 JSONL 並 flush**，這樣中斷後才能續跑。每行的格式：
   ```json
   {"id": 348, "content_hash": "...", "bank": "official", "model": "qwen3-14b", "reviewed_at": "2026-10-14T12:00:00Z",
    "elapsed_s": 9.8, "verdict": "minor", "issues": [{"field":"exp","type":"mainland_term","detail":"「帶寬」是大陸用語","suggestion":"頻寬"}],
    "rule_hits": [{"field":"exp","term":"帶寬"}], "dropped_issues": 0}
   ```
6. 進度輸出到 stderr，每題一行：`[12/1750] id=348 minor 9.8s`。結束時印出總數、各 verdict 的數量、錯誤數量、平均秒數。
7. **報告** `--report`（每次執行結束都要重新產生，`--report-only` 時也要）：
   - 開頭：題庫名稱、已審題數／總題數、各 verdict 的數量、各 issue type 的數量、規則命中數量、錯誤數量。
   - 「major」表格，然後是「minor」表格。欄位依序為：題號、欄位、類型、說明、目前中文（擷取前 60 字）、建議。
   - 「規則命中但模型判 ok」的題目另外列一節，因為這可能是模型漏看，也可能是誤判。
   - 只輸出 UTF-8，換行用 `\n`。

**JSON schema**
```json
{"type":"object","additionalProperties":false,"required":["verdict","issues"],
 "properties":{
  "verdict":{"type":"string","enum":["ok","minor","major"]},
  "issues":{"type":"array","maxItems":6,"items":{"type":"object","additionalProperties":false,
    "required":["field","type","detail","suggestion"],
    "properties":{
      "field":{"type":"string","enum":["q","a","b","c","d","exp"]},
      "type":{"type":"string","enum":["meaning","negation","omission","answer_mismatch","terminology","mainland_term","untranslated","fluency"]},
      "detail":{"type":"string"},
      "suggestion":{"type":"string"}}}}}}
```

**system prompt 要點**（用繁體中文寫，越短越好）
- 你是 CISSP 台灣繁體中文翻譯審核員；只比對中文是否忠實於英文，不評論英文原文和答案是否正確。
- `major`：會讓考生選錯或誤解的問題，例如語意錯誤、否定詞（NOT／EXCEPT／LEAST／BEST／FIRST／MOST）遺漏或顛倒、漏譯關鍵條件、選項之間的區別消失、解析內容與 `ans` 不符。
- `minor`：大陸用語、術語不一致、生硬的翻譯腔、非關鍵的漏字。
- `ok`：沒有問題，此時 `issues` 必須是空陣列。不要為了挑錯而硬找問題。
- `suggestion` 只寫要替換的中文片段，或修正後的整句，不要長篇解釋。`detail` 限 40 字以內。
- 產品名、協定縮寫、指令、標準編號維持英文，是正確的做法。

### 2. 新檔案 `tests/test_local_translation_review.py`
用 `unittest`（專案沒有安裝 pytest），以 `importlib.util.spec_from_file_location` 載入腳本，風格參考 `tests/test_update_all_stores.py`。**不可以真的連線 LM Studio**：把腳本中負責 HTTP 的函式 monkeypatch 成假的回應。至少包含這些測試：
1. 規則預檢：「用戶端」不命中、「用戶」命中、「帶寬」命中。
2. 續跑：JSONL 已有 `(id, hash)` 的題目會被略過；hash 不同的會重審；有 `error` 的會重審。
3. 驗證：`field` 不在送出欄位裡的 issue 會被丟掉，而且 `dropped_issues` 計數正確。
4. 錯誤處理：假 HTTP 第一次丟例外、第二次成功 → 結果正常；兩次都失敗 → 寫入 `error` 行，並繼續處理下一題。
5. 報告：給一份含 ok、minor、major 和 rule_hits 的假 JSONL，產生的報告要包含 major 表格，以及「規則命中但模型判 ok」那一節。
6. user 訊息結尾是 ` /no_think`，而且英文為空的欄位不會被送出。

測試只能用暫存資料夾（`tempfile`），不可以寫入 `data/`。

## 不可以做的事
- 只能新增上面兩個檔案，加上 `handoff/20261014-17-local-translation-review.result.md`。**不可以修改** `questions.json`、`questions-classic.json`、`content/`、`dist_static/` 或其他任何現有檔案。
- 不可以刪除檔案；不可以執行 git commit、push、reset、checkout。
- 不可以安裝套件。
- 不需要真的對整個題庫跑一遍，那要好幾個小時，會由 Claude 驗收後自己執行。如果 LM Studio 剛好可以連線，最多用 `--limit 3` 試跑一次，產生的 `data/local_review/` 可以保留。
- 不確定的地方停下來，寫進結果檔的「待確認」，不要自己猜。

## 驗收條件（全部要通過）
- [ ] `python -I -X utf8 -m unittest tests/test_local_translation_review.py -v` 結束碼為 0，而且至少有 6 個測試
- [ ] `python -I -X utf8 scripts/local_translation_review.py --help` 結束碼為 0
- [ ] `python -I -X utf8 scripts/local_translation_review.py --dry-run --ids 348` 印出的 user 訊息含有 `"id": 348` 和 ` /no_think`，而且不會連線
- [ ] LM Studio 未啟動時執行 `--limit 1`，結束碼為 2，而且印出 `lms load` 的指令
- [ ] `git status --short` 只多出上面兩個新檔、結果檔，以及（可能存在的）`data/local_review/`
- [ ] `python -I -X utf8 -m unittest tests/test_update_all_stores.py` 仍然通過

## 完成後
把結果寫到 `handoff/20261014-17-local-translation-review.result.md`：新增了哪些檔案、每個驗收指令的實際輸出（貼最後幾行就好）、待確認的項目。

## 狀態：已取消（2026-10-14）
使用者改為全部由 agy（Gemini）審核、Claude 複核，不使用本機模型。改由 20261014-18-translation-review.md 取代。
