# 15｜模擬題盲測：獨立作答，用來交叉驗證答案

## 目標
`handoff/15-blind-questions.json` 是 400 題 AI 模擬題（題號 3001–3400），只保留題幹與四個選項，**不含答案與解析**。請你以 CISSP 考生的立場逐題作答，Claude 會拿你的答案與題庫的答案比對，找出可能標錯答案的題目。

## 要做的事
1. 只讀 `handoff/15-blind-questions.json`。**不可以**開啟或搜尋 `content/`、`questions*.json`，或任何含有答案的檔案。
2. 逐題作答，輸出 `handoff/work/15/blind_answers.json`，格式如下：
   ```json
   {"3001": {"answer": "B", "confidence": "high", "reason": "一句話理由"}}
   ```
   - `confidence` 填 `high`、`medium` 或 `low`。
   - 題目本身有問題時，例如兩個選項都對、沒有正確選項、題意不清，就把 `answer` 設為 `"?"`，並在 `reason` 說明。
3. 分批處理，每批 50 題，400 題都要作答。

## 不可以做的事
- 不可修改任何專案檔案，只能寫入 `handoff/work/15/`。
- 不可 git commit / push / reset；不可刪除檔案。
