# 翻譯規範

這份專案最重要的品質指標是翻譯正確性。建議把 AI 翻譯限制在「可接受的術語與語氣」之內，而不是完全自由發揮。

## 核心原則

- 使用台灣常見的繁體中文
- 同一術語在全站保持一致
- CISSP 專有名詞優先保留標準縮寫
- 題幹、選項、解說要用不同層級處理，不要全部同一種語氣
- 正規化只能整理空白、標點與明確參考尾註，不得刪除未知英文或改寫官方名稱
- QA 規則通過率不是語意正確率，語意必須以固定樣本盲測與人工覆核

## 術語模式

- `translate`: 翻成固定繁體中文
- `preserve`: 保留官方英文名稱
- `bilingual`: 使用英文加繁體中文
- `command`: 保留命令、函式或保留字的原始大小寫
- `contextual`: 依 CISSP 語境決定，例如 `object` 可為「客體」或「物件」

新詞條應優先使用 `mode` 與 `category`；`keep_english` 只保留給舊資料相容。

## 建議固定詞彙

- `security policy` -> `安全政策`
- `access control` -> `存取控制`
- `authentication` -> `身分驗證`
- `authorization` -> `授權`
- `confidentiality` -> `機密性`
- `integrity` -> `完整性`
- `availability` -> `可用性`
- `non-repudiation` -> `不可否認性`

## 建議保留英文縮寫

- `TCSEC`
- `Orange Book`
- `TCB`
- `NCSC`
- `PP`
- `ST`
- `ALE`
- `LOMAC`

## 不要這樣做

- 不要把 `A/B/C/D` 翻成中文
- 不要把技術詞翻成意思相近但不精確的日常詞
- 不要把同一題的術語翻成兩三種不同版本
- 不要讓中文解說裡保留太多斷裂英文片段
- 不要因為英文不在白名單就自動刪除
- 不要在官方英文名稱中替換單一單字
- 不要把來源題目本身的 OCR、答案鍵或多選格式問題誤算成翻譯問題

## 人工覆核優先順序

1. 有明顯錯譯的題目
2. 涉及核心術語的題目
3. 選項與答案鍵相關的題目
4. 詳細解說含大量英文碎片的題目
5. 內容沒有完整翻譯的題目

## 推薦流程

1. 先備份 SQLite，再跑 `scripts/audit_practice_question_quality.py`
2. 先處理來源題目 OCR、選項合併、多選答案鍵及錯誤解析
3. 用固定 seed 的 benchmark 產生候選，禁止直接覆寫正式翻譯
4. 比較 QA 規則、匿名 A/B 語意評分及人工判定
5. 通過人工覆核後才套用候選
6. 記錄模型、Prompt、術語庫、驗證器與翻譯 run 版本

20 題 GPT-5.6 Terra 測試：

```powershell
.\.venv\Scripts\python.exe scripts\benchmark_translation_semantics.py --sample-size 20 --model gpt-5.6-terra
```

此命令只建立 benchmark 報告及歷程，不會覆寫題庫翻譯。
