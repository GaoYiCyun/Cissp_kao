# 01｜把 62 題複選／配對題改寫成單選題

## 目標
目前有 62 題官方題本題目（47 題複選「Select all that apply」、15 題配對題）因為網站只能判單選而被排除。把它們改寫成「四選一、唯一最佳答案」的 CISSP 考試風格題目，重新加入題庫。

## 背景與證據
- 清單與原始資料：`handoff/20261008-01-rewrite-excluded.items.json`（每題含 `q_en`、`options_en`、`book_answer`、`book_explanation_en`、既有中文）。
- 排除原因見 `content/official_bank_build_report.json` 的 `excluded`。
- 實際 CISSP 考試以單選與拖放／熱點題為主，不出「選出所有正確答案」的複選題。
- **原書答案與解析（book_answer、book_explanation_en）是唯一的事實依據**，改寫不可改變觀念或與原書矛盾。

## 要做的修改
1. 新增 `content/official_bank_rewrites.json`，格式為以題號字串為 key 的物件：
   ```json
   {
     "15": {
       "q_en": "...", "a_en": "...", "b_en": "...", "c_en": "...", "d_en": "...",
       "ans": "D",
       "exp_en": "...",
       "q_zh": "...", "a_zh": "...", "b_zh": "...", "c_zh": "...", "d_zh": "...",
       "exp_zh": "...",
       "rewrite_method": "not_question | single_best | split_concept | matching_to_single",
       "rewrite_note": "一句話說明怎麼從原題轉過來"
     }
   }
   ```
   62 題全部都要有。
2. 改寫方法（依情況選一種）：
   - **原答案是 4 個選項中的 3 個** → 改成「下列何者『不』是……？」（EXCEPT/NOT 題，NOT 用大寫），答案是原本沒被選的那一項。
   - **原答案是 1–2 個** → 保留題意，改寫成只有一個最佳答案的單選：把非答案選項換成合理但較差的干擾選項，或把題幹加上限定條件讓只有一個成立。不要用「A 和 C 都對」這類組合選項，也不要用「以上皆是／皆非」。
   - **原答案是全部 4 個或 5 個以上選項** → 改問其中一個最重要或最具代表性的觀念（single_best），干擾選項要合理。
   - **配對題** → 挑其中一組配對改寫成單選（例如「下列何者最能描述 PCI DSS？」），四個選項用原配對中的其他描述當干擾選項。
3. 題目要像 CISSP 考題：盡量用情境（人物＋組織＋問題），問 BEST／MOST／FIRST／PRIMARY；四個選項長度相近，正確答案不可明顯最長。
4. `exp_en`／`exp_zh`：先說明正確答案為什麼對，再逐一說明其他三個選項為什麼不是最佳答案；內容必須與原書解析一致。
5. 中文：台灣繁體中文、CISSP 慣用術語（例如 risk transfer＝風險轉移、due care＝應盡關注、least privilege＝最小權限）；縮寫保留英文（如 PCI DSS、HIPAA、SOC 2）。
6. 修改 `scripts/update_all_stores.py`：
   - 讀取 `content/official_bank_rewrites.json`（不存在時視為空）。
   - 若題號在改寫檔中：用改寫內容取代原題，題目 `option_count` 視為 4，不再排除；`quality_flags` 加上 `"rewritten_single_answer"`；`content_status` 為 `"approved"`；domain 規則與其他題相同。
   - 其他邏輯不變。
7. 執行 `python scripts/update_all_stores.py` 重建 `questions.json`、`bank-manifest.json`、`dist_static/` 與資料庫。

範例（Q15，原答案 A,C,D）：
- q_en: "You are reviewing the controls that protect your organization’s media storage facility and want to categorize each one correctly. Which of the following categories does NOT describe the perimeter fence around the facility?"
- 選項：A Physical／B Detective／C Deterrent／D Preventive，答案 **B**。
- exp_en: "A fence cannot detect an intrusion, so it is not a detective control. It is a physical control that prevents and deters intrusion..."

## 不可以做的事
- 只可修改：`content/official_bank_rewrites.json`（新增）、`scripts/update_all_stores.py`，以及重建產生的 `questions.json`、`bank-manifest.json`、`dist_static/questions.json`、`dist_static/bank-manifest.json`、`content/official_bank_build_report.json`、`data/cissp.db`。
- 不可修改 `content/official_practice_tests_3rd_clean_en.json`、`content/official_bank_overrides.json`、翻譯檔、前端檔案、測試。
- 不可刪除檔案；不可 git commit / push / reset。
- 原書解析看不懂或資料有缺時，不要猜：把該題寫進結果檔的「待確認」，並且不要放進改寫檔。

## 驗收條件
- [ ] `python handoff/check_01_rewrites.py` 顯示 `ALL CHECKS PASSED`
- [ ] `node --test tests/quiz-core.test.cjs` 全部通過
- [ ] `content/official_bank_build_report.json` 的 `excluded` 為 0 題（或只剩結果檔「待確認」列出的題號）

## 完成後
把結果寫到 `handoff/20261008-01-rewrite-excluded.result.md`：改了哪些檔案、各改寫方法的題數、兩個驗收指令的輸出、待確認題號與原因。

## Claude 驗收（2026-10-08）
結論：**通過**（有 1 題解析需使用者決定，另有幾處可選的小修）。

證據：
- 這次沒有重跑：沿用 11:39–11:57 那次的執行成果（summary.md 顯示 PASS）。
- `python handoff/check_01_rewrites.py` → `rewrites: 62/62, still excluded: []`、`ALL CHECKS PASSED`；`node --test tests/quiz-core.test.cjs` 10/10 通過。
- 從 11:39 起被改動的檔案，全部都在允許清單內：rewrites.json、update_all_stores.py、questions.json、bank-manifest.json、dist_static 的兩個檔、build_report、cissp.db。script.js 和 styles.css 跟備份完全相同。
- 跟執行前備份比：題庫從 1238 題變成 1300 題，新增的正好是這 62 題；原有 1238 題沒有任何欄位被改。
- update_all_stores.py 的差異符合規格第 6 點。
- 62 題全部逐題對照過原書答案與解析，**正確答案都和原書一致**。17 題 NOT 題的答案都對應到原書「沒被選的那一項」。

需要決定：
- Q600（nmap 連接埠狀態）：正確答案 C（open）和原書一致，但解析把干擾選項 A 說成 closed、B 說成 filtered，剛好和原書的配對相反（原書是 Closed=B、Filtered=A）。實際 nmap 的定義跟改寫一致，跟原書不一致，原書可能有誤。

可選的小修（不影響答案）：
- Q300：items.json 的原始選項其實混到 Q301 的配對內容；改寫依原書解析的 Clark-Wilson 敘述出題，內容沒問題。
- 中文用詞：Q79「法定義務」不精確（(ISC)2 倫理守則不是法律）；Q925「所有之事物」→ 建議改成「你擁有的東西」；Q442「HTTP 狀態憑標」→ 建議改成「Cookie」。
- 有幾題 NOT 題的答案選項被加上絕對化用語（all／exclusively／mandatory），會變成解題線索，例如 Q385、615、801、803。
- Q820 題幹限定「醫療」後只剩 HIPAA 符合，題目變得太簡單。
- 答案字母分布：A 有 32 題（52%）。不過 62 題都是 shuffle_safe=true，前端會打亂選項順序，實際作答時不受影響。
