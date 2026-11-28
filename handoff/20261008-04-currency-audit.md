# 04｜題庫時效性審查（只產出清單，不改題庫）

## 目標
逐題檢查 `questions.json` 的 1350 題，找出內容已經過時的題目：
- 不符合現行 CISSP 考綱（2024-04-15 生效）
- 不符合現行標準或法規
- 使用已淘汰的技術或做法

並為每一題寫好「時效註記」草稿。這一步**只產出審查清單**，不修改題目。Claude 驗收清單後，才會另外交辦把註記加進題庫。

## 背景
- 1300 題來自《CISSP Official (ISC)2 Practice Tests》第 3 版（2021 年，依 2021 版考綱編寫），另有 50 題 2024 補充題（id 2001–2050）。
- 處理原則：**保留原題與原書答案**，只在解析後面加上補充說明，不改答案。
- 以下是 2021 年後已知的變動，請特別對照（不限於這些）：
  - **考綱**：2024 版考綱的領域權重與新考點，例如 NIST CSF 2.0 新增的 Govern、SBOM、零信任、AI 風險。
  - **隱私**：EU-US Privacy Shield 已於 2020 年被歐盟法院判決無效（Schrems II），2023 年由 EU-US Data Privacy Framework 取代。CCPA 已由 CPRA 修訂。
  - **身分驗證**：NIST SP 800-63B 不建議定期強制更換密碼，也不建議強制要求字元組合；建議改用黑名單比對與 MFA。抗釣魚 MFA（FIDO2）是現行重點。
  - **標準版本**：
    - ISO/IEC 27001 與 27002 已更新為 2022 版（27002 為 93 項控制、4 大主題）。
    - PCI DSS 已改為 v4.0／4.0.1，v3.2.1 於 2024 年 3 月退役。
    - COBIT 已改為 COBIT 2019；ITIL 已改為 ITIL 4；CVSS 已有 v4.0。
  - **密碼學**：
    - 3DES 已被 NIST 停用；SHA-1 已不可用於數位簽章；SSL 與 TLS 1.0／1.1 已淘汰（RFC 8996）。
    - NIST 已於 2024 年發布後量子密碼標準 FIPS 203／204／205。
  - **網路**：WEP、WPA、PPTP、L2F 都已淘汰；WPA3、WireGuard、TLS VPN 是現行常見做法。
  - **FedRAMP**：2024 年 OMB M-24-15 以 FedRAMP Board 取代 JAB。請檢查補充題 Q2014、Q2015 對 JAB／P-ATO 的描述。
  - **名稱**：(ISC)² 已改名為 ISC2。只有改名的題目標成 `minor`，不需要寫註記。
- **不確定的事實不要猜**。寫進 `uncertain` 欄位，Claude 會再查證。

## 要做的事
1. 新增 `content/currency_audit.json`，格式如下：
   ```json
   {
     "reviewed_ids": [1, 2, 3],
     "items": [
       {
         "id": 349,
         "severity": "outdated_detail",
         "topic": "VPN protocols",
         "issue_en": "L2F and PPTP are obsolete; modern VPNs commonly use IPsec, TLS-based VPNs, and WireGuard.",
         "issue_zh": "L2F 與 PPTP 已淘汰；現行 VPN 常用 IPsec、TLS VPN 與 WireGuard。",
         "note_en": "2024 update: The book answer reflects historical VPN protocols. L2F and PPTP are obsolete and should not be deployed; current VPNs typically use IPsec, TLS-based VPNs, or WireGuard.",
         "note_zh": "2024 補充：原書答案反映的是早期常見的 VPN 協定。L2F 與 PPTP 已淘汰，不應再使用；現行 VPN 多採用 IPsec、TLS VPN 或 WireGuard。",
         "book_answer_still_correct": true,
         "uncertain": ""
       }
     ]
   }
   ```
   - `reviewed_ids` 要列出全部 1350 個 id，用來證明每一題都看過。
   - `items` 只列有問題的題目。
2. `severity` 只能是以下其中一個：
   - `answer_wrong_now`：依現行標準，原書答案已經不對。
   - `outdated_detail`：答案仍可接受，但題目或解析裡有過時的技術、版本或做法。
   - `out_of_outline`：考點已不在 2024 考綱內。
   - `minor`：只是名稱或用語過時，例如 (ISC)² 改名為 ISC2。
3. **註記內容**：
   - `note_en`／`note_zh` 要以「2024 update:」／「2024 補充：」開頭，2–3 句，說明現在的正確做法或版本。
   - 不要否定原書，除非 `severity` 是 `answer_wrong_now`。
   - `minor` 的註記可以留空。
4. **工作方式**：分批處理，每批約 150 題。可以用 `handoff/work/` 放暫存檔，但每一題都要實際讀過題目、選項和解析，**不可以只用關鍵字搜尋就下判斷**。
5. **結果檔**：寫 `handoff/20261008-04-currency-audit.result.md`，內容包括：
   - 各 severity 的題數
   - 每一個 `answer_wrong_now` 的題號與一句話理由
   - 所有 `uncertain` 的項目

## 不可以做的事
- 只可新增 `content/currency_audit.json`、結果檔，以及 `handoff/work/` 下的暫存檔。
- **不可修改** `questions.json`、`content/` 的其他檔案、`scripts/`、前端與測試。
- 不可刪除檔案；不可 git commit / push / reset。

## 驗收條件
- [ ] `python handoff/check_04_currency_audit.py` 顯示 `ALL CHECKS PASSED`
- [ ] `questions.json` 與開始前完全相同

## Claude 驗收（2026-10-08）
結論：**清單可用，但套用到題庫前要先修正以下幾點**。
- 範圍：審了 1350/1350 題，`questions.json` 沒有被改動，`check_04` 全部通過。
- 標記結果：答案已不符現行標準 1 題（Q349），內容過時 25 題，用語過時 16 題（大多是 (ISC)2 改名）。
- 事實抽查都正確：ISO 27002:2022 的新名稱、PCI DSS v3.2.1 於 2024 年 3 月退役、CPRA、EU-US DPF（2023）、OMB M-24-15。
- 需要修正：
  1. Q354、664、1155、1156、1224 的註記寫「SSL 被 RFC 8996 棄用」，引用錯誤。RFC 8996 淘汰的是 TLS 1.0／1.1；SSL 3.0 應引用 RFC 7568。
  2. 雜訊項目：3DES 只出現在錯誤選項的題目（Q215、278、337、406、417），以及 Q453（我們自己改寫的題目，「定期換密碼」本來就是錯誤選項），這些不應加註記。
  3. 漏標：Q993 的題目前提是每 30 天強制換密碼，應加 NIST SP 800-63B 的註記。
  4. Q2015 是我們自己出的補充題，應該直接改寫題目（改用 FedRAMP Board），不是加註記。
- 套用方式要等使用者確認：先依上述修正清單，再由 `update_all_stores.py` 把 `note_zh`／`note_en` 附加到解析末尾，然後重新部署。
