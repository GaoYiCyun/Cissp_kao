# 翻譯規範

這份專案最重要的品質指標是翻譯正確性。建議把 AI 翻譯限制在「可接受的術語與語氣」之內，而不是完全自由發揮。

## 核心原則

- 使用台灣常見的繁體中文
- 同一術語在全站保持一致
- CISSP 專有名詞優先保留標準縮寫
- 題幹、選項、解說要用不同層級處理，不要全部同一種語氣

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

## 人工覆核優先順序

1. 有明顯錯譯的題目
2. 涉及核心術語的題目
3. 選項與答案鍵相關的題目
4. 詳細解說含大量英文碎片的題目
5. 內容沒有完整翻譯的題目

## 推薦流程

1. 先跑 `scripts/audit_practice_question_quality.py`
2. 找出高嚴重度 finding
3. 人工修正術語與選項
4. 再跑 `scripts/refine_ai_translations.py` 或對應翻譯腳本
5. 再稽核一次確認品質

