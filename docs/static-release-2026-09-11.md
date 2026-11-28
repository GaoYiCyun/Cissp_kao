# 靜態版修訂紀錄

## 本次結果

- 原始來源 1,510 題保持不變；另新增 20 題，9 題以編修版本覆蓋發布。
- 1,530 筆候選經發布流程後剩 1,173 題：29 題 AI 編修，1,144 題語意待查證。
- 357 筆排除明細及重複 ID 對照保存在 `content/static_release_report.json`。
- 全部八大領域都有編修題，但分布不均；抽題不足時會以其他領域補足，不是 CAT。
- `accuracy: null` 是刻意設計。沒有獨立盲測標準集，不能推論正確率提升至 90% 或 5/5。

## 題目修訂

重寫 Q9、14、17、26、49、53、1170、1839、1852；補明政策、控制分類、問責、CIA、風險接受、測試授權、對稱密碼效率、媒體清除與稽核情境。
Q1900–1919 為新增雙語練習，涵蓋資料分類、訴訟保全、DLP、EOL、稽核獨立性、掃描驗證、事件指標、DR、保管鏈、SDLC、SCA、SQL 注入及權限生命週期。

來源包括 [ISC2 考綱](https://www.isc2.org/certifications/cissp/cissp-certification-exam-outline)、[NIST 測試規則](https://csrc.nist.gov/glossary/term/rules_of_engagement)、[NIST SP 800-88r2](https://csrc.nist.gov/pubs/sp/800/88/r2/final)。考綱連結只代表主題定位，不是每個答案的逐句證明。

`agent_editorial` 代表 AI 編修，不是人工或第二位獨立評審。剩餘題目仍需要逐題查證，尤其近似題、弱干擾選項、年代過時內容與教材衍生的答案矛盾。未假裝將整庫完成語意認證。

## 程式修復

- 解析中的明確選項引用改為可映射 token；無法確定安全的題目維持選項順序。中英選項、答案及解析同步排列。
- 考試模式改答不立即寫入統計／錯題；交卷才按每題計一次，未答題按錯誤計分，重複交卷不重複計數。
- 即時練習與考試統計分開記錄；Domain 7 舊標籤合併；連續天數跨日處理。
- 原生按鈕支援鍵盤與選取狀態；安全呈現粗體及換行，不接受題庫 HTML 注入。
- 手機取消過高的固定頁首；中英選項同步顯示。
- 匯入備份先驗證 schema 與大小，再寫入，寫入失敗嘗試回復；停用題目的收藏／錯題保留於備份但不列入可練習數。
- 編修內容或選項變動會使雜湊審核失效；舊 QA 不再被視為語意審核。
- 靜態建置只使用版本化 JSON，不需要 `.env`、DB、API 金鑰或套件安裝。

## 驗證

```powershell
python scripts/build_static_question_bank.py --check
python -m unittest discover -s tests -p test_static_question_bank.py -v
node --check script.js
node --test tests/quiz-core.test.cjs
```

本機完整 Python 套件環境執行 23 項測試通過；Node 7 項通過，包含全題庫三種排列的答案不變性。
瀏覽器實測 10 題考試，第一題改答三次再交卷，總計仍為 10 題，未答 9 題，答對 1 題。這是程式功能測試，不是題庫準確率測試。
已檢查中英選項與逐題解析。手機檢查使用 390px 寬度。歷史動態程式有 UTC API 棄用警告，與靜態發布無關。

## 發布與限制

執行 `Start_CISSP_Static.bat` 本機預覽。Cloudflare Pages：建置 `python scripts/build_static_question_bank.py`，輸出 `dist_static`。
Workers Assets：先建置，再執行 `npx wrangler deploy`。本次只測試打包，不發布正式網站、不推送 Git。
不要將整個專案目錄公開，尤其 `.env`、本機 DB、教材或備份。前端答案 JSON 本來就可由瀏覽器讀取，不適合保密正式測驗。
Wrangler 4.131.0 dry-run 成功。發布目錄內的舊 Wrangler 帳號快取已移至 `.static-preview-cache/` 保留，並被 Git 排除；建置器拒絕未列入白名單的發布檔案。
本次無翻譯 API 呼叫，因此沒有新增翻譯 API token 費用。Codex 本身使用量不在此專案費用統計內。
