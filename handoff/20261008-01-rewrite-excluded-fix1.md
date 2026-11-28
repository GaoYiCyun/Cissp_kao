# 01-fix1｜修正 62 題改寫中的用詞與解題線索

## 目標
修正 Claude 驗收 01 時發現的幾個小問題。這些問題不影響正確答案，只改中文用詞，以及容易洩漏答案的選項寫法。改完後題目的答案與觀念必須和原書完全一致。

## 背景與證據
資料檔是 `content/official_bank_rewrites.json`，原書依據在 `handoff/20261008-01-rewrite-excluded.items.json`（`book_answer`、`book_explanation_en`）。

1. **Q79 中文用詞**：`q_zh` 寫「……必須嚴格遵守的法定義務」。(ISC)2 Code of Ethics 是認證條件，不是法律。
2. **Q925 中文用詞**：選項 B 的 `b_zh` 是「所有之事物 (Something you have)」，用詞不通順。
3. **Q442 中文用詞**：選項 A 的 `a_zh` 是「HTTP 狀態憑標 (HTTP cookies)」，台灣慣用「Cookie」。
4. **NOT 題正確選項帶有絕對化用語**：Q385、Q615、Q801、Q803 的正確選項加了 all／exclusively／mandatory 等字眼，考生看字眼就能猜到答案。目前內容：
   - Q385 D: "All WAN connections must be exclusively provisioned and managed by a single primary ISP."
   - Q615 D: "On a mandatory daily recurring schedule across all sensitive accounts"
   - Q801 C: "Block all incoming packets bearing legitimate public IP destination addresses."
   - Q803 D: "Blocking all read commands sent from the forensic workstation to the evidence drive"
5. **Q820 題目太簡單**：題幹限定「healthcare data privacy」之後，四個選項只剩 HIPAA 符合。原書重點是「哪些法規可能有刑事處罰」：HIPAA、SOX 有；FERPA、PCI DSS 沒有。

## 要做的修改
只修改 `content/official_bank_rewrites.json` 中的題號 79、925、442、385、615、801、803、820，其他題號一個字都不能動。

1. **Q79**：把 `q_zh` 中的「法定義務」改成「認證義務」或「職業倫理義務」，其餘不變。
2. **Q925**：`b_zh` 改為「你擁有的東西 (Something you have)」。同一題的 A、C、D 也統一成同樣句式：「你知道的東西 (Something you know)」「你本身的特徵 (Something you are)」「你所在的位置 (Somewhere you are)」。`exp_zh` 內對應的稱呼也要一併統一。
3. **Q442**：`a_zh` 改為「HTTP Cookie」；`exp_zh` 中若有「狀態憑標」也改成「Cookie」。
4. **Q385、Q615、Q801、Q803**：改寫正確選項的英文與中文（`x_en`、`x_zh`），去掉 all／exclusively／mandatory／entirely 等絕對化用語，長度要跟其他三個選項相近（相差不超過約 20%）。觀念不能改：
   - Q385：SD-WAN 並不要求連線由組織的主要 ISP 管理。例如改成 "Connections are managed by the organization's primary internet service provider."
   - Q615：每天審查特權存取不合理。例如改成 "On a daily basis for each privileged account"
   - Q801：不應阻擋帶有公有 IP 位址的入站封包。例如改成 "Block inbound packets that carry public IP addresses."
   - Q803：鑑識磁碟控制器不應阻擋讀取命令。例如改成 "Blocking read commands sent to the evidence drive"
   
   如果正確選項變得比其他選項短很多，可以把其他三個選項稍微精簡，讓四個選項長度相近，但不能改變它們的意思。
5. **Q820**：題幹拿掉「governing healthcare data privacy」這個限定，改成問「下列哪一部法律可能因違反而遭受刑事處罰 (criminal penalties)？」。四個選項改成 HIPAA（正確答案）、FERPA、PCI DSS，以及一個原書沒提到、但也沒有刑事處罰的干擾選項（例如 COPPA）。注意：SOX 也有刑事處罰，**不可以**放進選項；GLBA 的 pretexting 條款有刑事罰則，也**不可以**用。`exp_en`、`exp_zh` 要依新選項重寫：先說明正確答案，再逐一說明其他三個選項。`ans` 必須對應到 HIPAA 所在的字母。
6. 執行 `python scripts/update_all_stores.py` 重建題庫。

## 不可以做的事
- 只可修改 `content/official_bank_rewrites.json`，以及重建時產生的 `questions.json`、`bank-manifest.json`、`dist_static/questions.json`、`dist_static/bank-manifest.json`、`content/official_bank_build_report.json`、`data/cissp.db`。
- 不可修改上面 8 題以外的題目；不可修改 `scripts/update_all_stores.py`、驗收腳本或測試。
- Q600 不要動（另行決定）。
- 不可刪除檔案；不可 git commit / push / reset。
- 不確定時停下來，把問題寫進結果檔的「待確認」。

## 驗收條件
- [ ] `python handoff/check_01_rewrites.py` 顯示 `ALL CHECKS PASSED`
- [ ] `node --test tests/quiz-core.test.cjs` 全部通過
- [ ] 上面 8 題以外的 54 題，內容與修改前完全相同
- [ ] Q385、615、801、803 的正確選項不再含有 all／exclusively／mandatory
- [ ] Q820 的選項中沒有 SOX 和 GLBA，且 `ans` 對應到 HIPAA

## 完成後
把結果寫到 `handoff/20261008-01-rewrite-excluded-fix1.result.md`：逐題列出修改前與修改後的內容、驗收指令的輸出、待確認事項。

## Claude 驗收（2026-10-08）
結論：**通過**。
- 第一次執行時，agy 想把暫存檔寫到 `scratch/`，被權限擋下，結果什麼都沒改。第二次在指令裡要求暫存檔只能放 `handoff/work/`，就順利完成。
- 改動的檔案都在允許清單內，另外只多了 `handoff/work/` 底下的暫存檔。
- 修改範圍：只改了指定的 8 題；其餘 54 題改寫內容，以及題庫中其他已發布的題目，都和修改前完全相同。
- 驗收指令：`check_01_rewrites.py` 顯示 ALL CHECKS PASSED；quiz-core 測試 10/10 通過。
- Q385、615、801、803 的正確選項已沒有絕對化用語，四個選項長度相近（例如 Q615 是 66/75/70/74 個字元）。
- Q820 的選項改成 HIPAA／FERPA／PCI DSS／COPPA，答案是 A（HIPAA），選項中沒有 SOX 和 GLBA。
- Q79、Q442、Q925 的中文用詞都已依規格修正。
- 仍待使用者決定：Q600 解析是要採用 nmap 實際定義，還是原書配對。
