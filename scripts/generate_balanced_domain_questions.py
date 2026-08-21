import json, sqlite3, sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

# Load current questions
q_file = Path('questions.json')
dist_file = Path('dist_static/questions.json')
db_file = Path('data/cissp.db')

questions = json.load(open(q_file, encoding='utf-8'))
max_id = max(q['id'] for q in questions)
print(f"Current questions: {len(questions)}, Max ID: {max_id}")

# New high-yield CISSP questions for under-represented domains: Domain 2, Domain 6, Domain 7, Domain 8
# Based on C:\CISSP study materials, NIST SP 800-88, NIST SP 800-30/39, and CISSP CBK.
NEW_QUESTIONS = [
    # =========================================================================
    # DOMAIN 2: 資產安全 (Asset Security)
    # =========================================================================
    {
        "domain": "Domain 2: 資產安全",
        "q": "在 NIST SP 800-88《媒體淨化指引》中，若要將已達報廢年限的儲存媒體從組織內部釋出並轉交給外部第三方或一般大眾使用，且必須抵禦具備實驗室進階取證技術的攻擊者，應採取哪一層級的資料淨化措施？",
        "q_en": "According to NIST SP 800-88 Guidelines for Media Sanitization, which level of sanitization is required when releasing storage media outside the organization where it must resist advanced laboratory attack techniques?",
        "a": "邏輯清除（Clear）",
        "b": "淨除（Purge）",
        "c": "格式化（Reformat）",
        "d": "刪除檔案配置表（Delete File Allocation Table）",
        "ans": "B",
        "exp": "應選 B。NIST SP 800-88 將資料淨化分為三大層級：Clear（清除，抵禦鍵盤存取）、Purge（淨除，抵禦實驗室進階取證還原）與 Destroy（銷毀）。若媒體將移出組織控制且需抵禦實驗室攻擊，必須至少執行 Purge（如消磁、密碼學抹除或覆寫）或 Destroy。",
        "detailed_exp": "正確答案：B。依據 NIST SP 800-88 Rev. 1 標準，媒體淨化（Media Sanitization）分為三種主要方式：\n1. **Clear（清除）**：使用邏輯技術覆寫使用者可定址的儲存位置，抵禦簡單、非侵入性的鍵盤資料復原技術。\n2. **Purge（淨除）**：採用更深層的物理或邏輯方法（例如消磁 Degaussing、Block Erase、密碼學抹除 Cryptographic Erase），使資料即使面對最先進的實驗室取證設備也無法復原。適用於媒體將轉讓給不受信任的外部實體時。\n3. **Destroy（銷毀）**：物理性破壞媒體本身（如焚毀、熔解、粉碎、碎裂）。\n格式化與刪除檔案表僅清除中繼資料，原始資料仍留存在磁區中，完全不屬於有效淨化手段。",
        "opt_a_exp": "❌ A 錯誤原因：Clear 僅能防範常規鍵盤工具與邏輯存取的資料還原，無法抵禦實驗室取證分析。",
        "opt_b_exp": "✅ B 正確理由：Purge 透過消磁、密碼學抹除等方法，能確保資料即使在專業取證實驗室環境下也無法被還原。",
        "opt_c_exp": "❌ C 錯誤原因：重新格式化僅重建檔案系統架構，磁軌上的原始資料殘留完整，極易被資料救援工具還原。",
        "opt_d_exp": "❌ D 錯誤原因：刪除檔案配置表僅移除檔案指標，資料內容完全未被抹除，不具備任何防護力。"
    },
    {
        "domain": "Domain 2: 資產安全",
        "q": "在資訊資產管理中，「資料保管者（Data Custodian）」與「資料擁有者（Data Owner）」的核心職責劃分，下列敘述何者最正確？",
        "q_en": "In information asset management, which statement best describes the distinction between the roles of Data Owner and Data Custodian?",
        "a": "資料擁有者負責設定資料分類等級與存取授權規則；資料保管者負責日常備份與技術控制措施之維護",
        "b": "資料保管者負責承擔資料外洩時的最終法律責任；資料擁有者負責執行日常技術維運",
        "c": "資料擁有者負責執行資料庫修補與備份驗證；資料保管者負責決定資料保存期限",
        "d": "資料擁有者與資料保管者通常為同一位系統管理員兼任，以提升營運效率",
        "ans": "A",
        "exp": "應選 A。在 CISSP 責任架構中，資料擁有者（Data Owner/Business Owner）通常是業務高階主管，負責決定資料價值、分類等級、存取規則與保存年限，並承擔最終問責；資料保管者（Data Custodian，如 DBA/IT 團隊）則負責落實技術控制、執行日常備份、維護資料完整性與安全保護。",
        "detailed_exp": "正確答案：A。CISSP 角色與職責重點：\n- **資料擁有者（Data Owner / Asset Owner）**：對資產負有最終商業與法規責任（Accountability）。職責包含：決定資料分類（如極機密、機密、公開）、核准存取授權政策、設定資料保存與銷毀策略。\n- **資料保管者（Data Custodian / Steward）**：負責實際操作與技術保護（Responsibility）。職責包含：執行資料備份與還原測試、部署加密措施、實作存取控制清單、確保日常運作符合擁有者制定的政策。\n兩者職責不得混淆，管理員不可兼任擁有者以維持職責分離（Separation of Duties）。",
        "opt_a_exp": "✅ A 正確理由：資料擁有者負責決策與分類授權，資料保管者負責技術實作與備份維護，符合標準職責劃分。",
        "opt_b_exp": "❌ B 錯誤原因：最終法律與商業問責在於資料擁有者（Data Owner），而非保管者。",
        "opt_c_exp": "❌ C 錯誤原因：日常修補與備份由保管者執行，保存期限由擁有者決定，選項敘述恰好顛倒。",
        "opt_d_exp": "❌ D 錯誤原因：系統管理員是保管者角色，若兼任擁有者將違反職責分離原則，形成嚴重的內部控制風險。"
    },
    {
        "domain": "Domain 2: 資產安全",
        "q": "當組織採用自我加密硬碟（Self-Encrypting Drive, SED）儲存大量敏感資料時，若需快速且安全地淘汰硬碟並確保資料無法被還原，最有效且被廣泛接受的淨化技術為何？",
        "q_en": "When an organization uses Self-Encrypting Drives (SED) to store sensitive data and needs to rapidly and securely sanitize the drives upon retirement, which technique is most effective and widely accepted?",
        "a": "密碼學抹除（Cryptographic Erase, CE）",
        "b": "覆寫三次隨機位元組（3-pass Overwrite）",
        "c": "消磁處理（Degaussing）",
        "d": "低階格式化（Low-level Format）",
        "ans": "A",
        "exp": "應選 A。密碼學抹除（Cryptographic Erase, CE）透過破壞或抹除硬碟內部用於解密儲存資料的媒體金鑰（Media Encryption Key, MEK），使原本儲存的密文永遠無法解密還原。對於 SED 而言，CE 速度極快且能達到 Purge 級別的淨化效果。",
        "detailed_exp": "正確答案：A。**密碼學抹除（Cryptographic Erase, CE）** 是現代自我加密硬碟（SED）與雲端虛擬磁碟的主要淨化方式：\n1. SED 在寫入資料時，會使用晶片內的媒體加密金鑰（MEK/DEK）以硬體線速加密所有磁區。\n2. 當需要淨化時，系統發送指令銷毀該內部金鑰，並產生新的隨機金鑰覆蓋原本金鑰。\n3. 由於原始金鑰已徹底消失，剩餘在快閃記憶體或磁盤上的密文在數學上無法在合理時間內解密，等同於瞬間淨化。\n消磁對於某些現代固態硬碟（SSD）不適用且會損壞硬體無法重複使用；傳統覆寫對 SSD 快閃晶片中的過度配置區（Over-provisioning）無法保證 100% 覆寫到所有區塊。",
        "opt_a_exp": "✅ A 正確理由：密碼學抹除銷毀硬體解密金鑰，使資料瞬間成為無法破解的隨機密文，符合 NIST SP 800-88 Purge 標準。",
        "opt_b_exp": "❌ B 錯誤原因：覆寫耗時極長，且對 SSD/SED 的損耗平均（Wear Leveling）區塊與保留區無法保證完全覆寫。",
        "opt_c_exp": "❌ C 錯誤原因：消磁主要適用於磁性媒體（如傳統 HDD、磁帶），對 SSD 等半導體快閃記憶體無效。",
        "opt_d_exp": "❌ D 錯誤原因：低階格式化無法保證銷毀加密金鑰，且在現代儲存裝置上耗時且無法達到安全淨化標準。"
    },
    {
        "domain": "Domain 2: 資產安全",
        "q": "在歐盟《通用資料保護規則》（GDPR）與隱私架構中，「資料主體（Data Subject）」、「資料控制者（Data Controller）」與「資料處理者（Data Processor）」三者的法律定位，下列何者正確？",
        "q_en": "Under the GDPR privacy framework, which of the following correctly defines the legal roles of Data Subject, Data Controller, and Data Processor?",
        "a": "資料控制者決定個人資料處理之目的與方式，資料處理者代表控制者執行資料處理，資料主體為被識別之自然人",
        "b": "資料處理者對主管機關負擔最高法規責任，資料控制者僅為外包代工單位",
        "c": "資料主體指負責維護資料庫伺服器的資安人員，資料控制者為外部稽核員",
        "d": "資料處理者有權擅自變更個人資料的收集目的，無需通知資料控制者",
        "ans": "A",
        "exp": "應選 A。依據 GDPR：資料主體（Data Subject）是指個人資料所屬的自然人；資料控制者（Data Controller）是指單獨或共同決定處理目的與方式的組織；資料處理者（Data Processor）是指代表控制者處理個資的第三方服務商（如雲端託管商）。",
        "detailed_exp": "正確答案：A。GDPR 核心角色概念：\n- **Data Subject（資料主體）**：可被直接或間接識別的活著的自然人（消費者、病患、員工等）。享有知情權、存取權、更正權、被遺忘權（刪除權）、限制處理權及資料可攜權。\n- **Data Controller（資料控制者）**：決定「為什麼要收集（目的）」以及「如何處理（手段）」的實體（如電商公司、銀行、醫院），負擔法規合規的第一線核心法律責任。\n- **Data Processor（資料處理者）**：受控制者委託並依其書面指示代為處理資料的實體（如 AWS、第三方薪資計算代工公司），必須實施足夠的安全技術措施。\n處理者不得超出控制者委託範圍使用資料。",
        "opt_a_exp": "✅ A 正確理由：精確定義 GDPR 三大角色的法律定位與職責關係。",
        "opt_b_exp": "❌ B 錯誤原因：資料控制者才是承擔主要法律責任與目的決定的核心主體，處理者是受委託實體。",
        "opt_c_exp": "❌ C 錯誤原因：資料主體是個人資料所指涉的自然人個體，而非組織內的資安工程師。",
        "opt_d_exp": "❌ D 錯誤原因：處理者嚴格禁止擅自變更處理目的，必須嚴格依照控制者的指示與契約合約行事。"
    },

    # =========================================================================
    # DOMAIN 6: 安全評估與測試 (Security Assessment & Testing)
    # =========================================================================
    {
        "domain": "Domain 6: 安全評估與測試",
        "q": "在執行滲透測試（Penetration Testing）之前，測試團隊與受測組織必須共同簽署何種文件，以明確界定測試範疇、授權測試時段、免責條款與禁止測試的關鍵資產？",
        "q_en": "Prior to conducting a penetration test, which document must be formally agreed upon and signed to define the scope, testing window, liabilities, and restricted assets?",
        "a": "交戰規則（Rules of Engagement, ROE）",
        "b": "軟體測試案例規範（Test Case Specification）",
        "c": "服務水準協議（Service Level Agreement, SLA）",
        "d": "商業影響分析報告（Business Impact Analysis, BIA）",
        "ans": "A",
        "exp": "應選 A。交戰規則（Rules of Engagement, ROE）是滲透測試的關鍵合約與指導文件，明確定義測試目標、允許與禁止使用的攻擊手法（如是否允許 DoS/社交工程）、測試時段、緊急聯絡窗口（Get-out-of-jail card）與測試邊界，以避免造成未授權損害或法律糾紛。",
        "detailed_exp": "正確答案：A。**交戰規則（Rules of Engagement, ROE）** 是滲透測試的最高指導原則文件：\n- **目的**：在合法且可控的框架下進行攻擊模擬，防止測試行為被視為未授權駭客入侵或引發業務癱瘓。\n- **內容要點**：\n  1. **測試範圍（Scope）**：包含哪些 IP/網段/應用程式，明確排除不可接觸的生產核心主機或第三方託管系統。\n  2. **測試時間視窗（Time Window）**：例如僅限深夜非尖峰時段測試。\n  3. **限制條件與禁止手法**：例如禁止實體入侵、禁止阻斷服務攻擊（DoS）、禁止破壞資料庫。\n  4. **通報程序與聯絡人（Point of Contact）**：發現高危險致命弱點（如已被實際利用的後門）時的即時通報機制。\n  5. **授權證明（Get out of Jail Free card）**：供測試員在遇到警衛或網管攔截時出示的合法授權書。",
        "opt_a_exp": "✅ A 正確理由：交戰規則（ROE）是規範滲透測試範圍、手法、時段與法律授權的標準必備文件。",
        "opt_b_exp": "❌ B 錯誤原因：軟體測試案例規範用於功能性測試或 QA 測試，無法作為法律授權與邊界約定。",
        "opt_c_exp": "❌ C 錯誤原因：SLA 是服務提供商與客戶之間約定服務品質指標（如可用率 99.9%）的協議。",
        "opt_d_exp": "❌ D 錯誤原因：BIA 屬於業務持續計畫（BCP）範疇，用於評估中斷事件的潛在損失與優先復原順序。"
    },
    {
        "domain": "Domain 6: 安全評估與測試",
        "q": "下列關於「靜態應用程式安全測試（SAST）」與「動態應用程式安全測試（DAST）」的比較，何者最為正確？",
        "q_en": "Which of the following statements correctly compares Static Application Security Testing (SAST) and Dynamic Application Security Testing (DAST)?",
        "a": "SAST 是白箱測試，在不執行程式的情況下掃描原始碼或二進位碼；DAST 是黑箱測試，在應用程式執行時透過外部輸入模擬攻擊",
        "b": "SAST 只能在正式生產環境運作時進行；DAST 必須取得應用程式的原始碼才能測試",
        "c": "SAST 能夠有效發現執行時期（Runtime）的組態配置與身分驗證問題；DAST 能直接指出原始碼中哪一行存在錯誤",
        "d": "SAST 與 DAST 均屬於模糊測試（Fuzz Testing）的衍生技術，無法在 CI/CD 流程中自動化執行",
        "ans": "A",
        "exp": "應選 A。SAST（靜態測試/白箱）在編譯前或開發階段直接分析原始碼（Source Code），能精確指出程式碼第幾行有缺陷，但易有高誤報率；DAST（動態測試/黑箱）在應用程式處於執行狀態時，從外部發送惡意 Payload 測試回應，擅長發現 Runtime 漏洞與伺服器組態缺陷，但無法看到原始碼內部結構。",
        "detailed_exp": "正確答案：A。應用程式安全測試技術對比：\n\n| 特性 | SAST (Static AST) | DAST (Dynamic AST) |\n| :--- | :--- | :--- |\n| **測試視角** | 白箱（White-box） | 黑箱（Black-box） |\n| **測試時機** | 開發早期（Code / Build 階段） | 測試/整合後（Run 階段） |\n| **依賴標的** | 原始碼、位元組碼、二進位檔案 | 正在運行的 Web 服務或 API |\n| **優點** | 儘早發現問題（Shift-Left）、精確定位程式碼行數 | 能發現 Runtime 缺陷、環境組態問題、誤報率較低 |\n| **缺點** | 無法發現 Runtime/認證狀態問題、誤報率（False Positive）偏高 | 無法指出程式碼具體行數、受限於測試路徑覆蓋率 |\n\n兩者互補，現代 DevSecOps 流程通常在 CI/CD 階段同時整合 SAST 與 DAST。",
        "opt_a_exp": "✅ A 正確理由：精確總結了 SAST（未運行/原始碼/白箱）與 DAST（運行中/外部探測/黑箱）的本質特徵。",
        "opt_b_exp": "❌ B 錯誤原因：敘述剛好顛倒。SAST 在編譯前分析原始碼，DAST 在系統運行時進行黑箱測試。",
        "opt_c_exp": "❌ C 錯誤原因：DAST 才能發現 Runtime 配置缺陷；SAST 才能直接指出原始碼行號。",
        "opt_d_exp": "❌ D 錯誤原因：SAST 與 DAST 均可高度整合進 CI/CD 管線中實現自動化安全掃描。"
    },
    {
        "domain": "Domain 6: 安全評估與測試",
        "q": "在第三方獨立稽核驗證中，針對雲端服務提供商的內部控制，若客戶需要一份「針對安全性、可用性與機密性控制措施在特定期間（如 6 個月）內的營運有效性（Operating Effectiveness）」之詳細報告，應索取下列哪一種報告？",
        "q_en": "When evaluating a cloud service provider's controls, which report provides detailed evidence of the operating effectiveness of controls related to Security, Availability, and Confidentiality over a period of time (e.g., 6 months)?",
        "a": "SOC 2 Type II 報告",
        "b": "SOC 2 Type I 報告",
        "c": "SOC 1 Type I 報告",
        "d": "SOC 3 公開報告",
        "ans": "A",
        "exp": "應選 A。SOC 2 是依據 AICPA 信任服務準則（Trust Services Criteria：安全性、可用性、機密性、處理完整性、隱私）進行的評估；Type II 報告評估控制措施在一段時間（通常為 6 個月以上）內是否持續有效運作（Operating Effectiveness），並提供詳細測試程序與結果。",
        "detailed_exp": "正確答案：A。SOC（System and Organization Controls）報告標準分類：\n- **SOC 1**：關注對客戶「財務報告內部控制（ICFR）」的影響（基於 SSAE 18）。\n- **SOC 2**：關注「非財務控制」，基於五大信任服務原則（Security, Availability, Processing Integrity, Confidentiality, Privacy）。適合 B2B 客戶與資安長審查。\n- **SOC 3**：SOC 2 的簡化版高階摘要報告，不含敏感技術細節與測試清單，可公開發布用於行銷宣傳。\n- **Type I vs. Type II 差異**：\n  - **Type I**：評估「單一特定時間點（Point in Time）」控制設計是否合理。\n  - **Type II**：評估「一段特定期間內（Period of Time，通常 6~12 個月）」控制設計是否合理且**持續有效運作（Operating Effectiveness）**，具備最高的信賴度。",
        "opt_a_exp": "✅ A 正確理由：SOC 2 Type II 針對資安信任原則，並驗證控制措施在一段時間內的持續營運有效性。",
        "opt_b_exp": "❌ B 錯誤原因：SOC 2 Type I 僅驗證單一時間點的設計合理性，無法證明控制是否在期間內持續有效。",
        "opt_c_exp": "❌ C 錯誤原因：SOC 1 專注於財務報告內部控制，且 Type I 僅代表單一時間點設計。",
        "opt_d_exp": "❌ D 錯誤原因：SOC 3 為公開簡要版報告，不提供詳細測試紀錄與持續營運有效性佐證資料。"
    },

    # =========================================================================
    # DOMAIN 7: 安全維運 (Security Operations)
    # =========================================================================
    {
        "domain": "Domain 7: 安全維運",
        "q": "在數位鑑識（Digital Forensics）調查中，當資安人員抵達遭入侵的主機現場時，依據「揮發性順序（Order of Volatility）」，應優先擷取下列哪一項證據？",
        "q_en": "In a digital forensics investigation, according to the Order of Volatility, which type of evidence should be acquired FIRST from a compromised live system?",
        "a": "處理器快取與暫存器內容（CPU Registers and Cache）及記憶體（RAM）",
        "b": "本地傳統硬碟（Local Hard Drive / Magnetic Media）",
        "c": "遠端備份磁帶（Remote Backup Tapes）",
        "d": "列印出的紙本報表與系統配置手冊（Printout logs）",
        "ans": "A",
        "exp": "應選 A。依據 RFC 3227 規範之揮發性順序（Order of Volatility），數位證據會隨時間或斷電而消失的優先採證。暫存器、快取與動態隨機存取記憶體（RAM）斷電即失，且包含即時執行程序、網路連線與未加密金鑰，必須最先進行揮發性擷取。",
        "detailed_exp": "正確答案：A。**揮發性順序（Order of Volatility, RFC 3227）** 由最易失到最持久排列如下：\n1. **暫存器、快取記憶體（Registers, CPU Cache）**\n2. **路由表、ARP 快取、程序表、核心記憶體、實體記憶體（RAM）**\n3. **暫存檔案系統／交換空間（Temporary file systems, Swap space）**\n4. **硬碟、固態硬碟、本地非揮發性儲存（Disk / Flash / Non-volatile media）**\n5. **遠端記錄與網路流量監視資料（Remote logging and network data）**\n6. **實體拓撲與布線（Physical configuration, network topology）**\n7. **封存媒體（Archival media, CD-ROMs, Backup tapes, Printouts）**\n在關機或拔掉電源前，必須先進行記憶體即時傾印（Live Memory Dump），否則惡意程式的無檔案（Fileless）注入程式碼與解密金鑰將永遠遺失。",
        "opt_a_exp": "✅ A 正確理由：暫存器與記憶體屬於最高揮發性資產，斷電或系統重啟即永遠消失，必須第一優先採證。",
        "opt_b_exp": "❌ B 錯誤原因：硬碟為非揮發性媒體（Non-volatile），斷電後資料依然保留，順位在記憶體之後。",
        "opt_c_exp": "❌ C 錯誤原因：備份磁帶屬於長期封存媒體，穩定性最高，揮發性最低。",
        "opt_d_exp": "❌ D 錯誤原因：紙本與實體文件不會隨時間或電力消失，屬於最後記錄項目。"
    },
    {
        "domain": "Domain 7: 安全維運",
        "q": "在資安事件應變流程（Incident Response Process）中，當資安分析師確認內部某台伺服器遭到勒索軟體感染且正在對內網進行橫向擴散時，此時的首要任務應採取下列哪一個階段的行動？",
        "q_en": "During the Incident Response Process, when an analyst confirms that an internal server is infected with ransomware and attempting lateral movement, which phase's actions should be prioritized immediately?",
        "a": "遏制階段（Containment）— 將受害伺服器從網路隔離，阻止攻擊擴散",
        "b": "根除階段（Eradication）— 立即格式化伺服器並重新安裝作業系統",
        "c": "復原階段（Recovery）— 立即將最近的備份磁帶還原至生產主機",
        "d": "經驗教訓階段（Lessons Learned）— 召開檢討會議並撰寫事件總結報告",
        "ans": "A",
        "exp": "應選 A。事件應變六大步驟為：準備（Preparation）→ 偵測與分析（Detection & Analysis）→ 遏制（Containment）→ 根除（Eradication）→ 復原（Recovery）→ 經驗教訓（Lessons Learned）。一旦確認正在發生主動攻擊與橫向移動，首要之務是「遏制（Containment）」，如隔離網路或阻斷連線，防止災情擴大。",
        "detailed_exp": "正確答案：A。NIST SP 800-61 / CISSP 事件應變生命週期：\n1. **Preparation（準備）**：建立 CSIRT/CERT 團隊、擬定 IRP 計畫、準備鑑識工具。\n2. **Detection & Analysis（偵測與分析）**：監控警報、驗證事件真偽、判定攻擊影響範圍與嚴重性。\n3. **Containment（遏制/圍堵）**：**防止損害進一步擴大**。包含短期遏制（如拔掉網路線、隔離 VLAN、防火牆阻斷連線）與採證（記憶體傾印），避免攻擊者擴散或破壞更多主機。\n4. **Eradication（根除）**：徹底清除環境中的惡意程式本體、刪除後門帳號、修補被利用的弱點。\n5. **Recovery（復原）**：從已知乾淨備份還原系統、提升監控層級，安全地上線恢復業務運作。\n6. **Lessons Learned（事後檢討/經驗教訓）**：撰寫報告、評估處置流程缺陷、更新防禦政策。\n在未完成遏制前急於還原或重灌，將導致新系統立即再次遭受感染。",
        "opt_a_exp": "✅ A 正確理由：遏制（Containment）是阻止勒索軟體橫向擴散與損害蔓延的最優先核心動作。",
        "opt_b_exp": "❌ B 錯誤原因：未遏制前直接根除可能導致攻擊源頭未阻斷，且會破壞揮發性記憶體中的關鍵鑑識證據。",
        "opt_c_exp": "❌ C 錯誤原因：未完成圍堵與漏洞修補前直接復原上線，新還原的主機將立即再次被感染。",
        "opt_d_exp": "❌ D 錯誤原因：事後檢討是事件完全平息後的最後階段工作。"
    },
    {
        "domain": "Domain 7: 安全維運",
        "q": "組織在規劃災難復原（DR）備援站點時，若業務關鍵系統要求「復原時間目標（RTO）接近於零」且「復原點目標（RPO）接近於零」，應選擇下列哪一種災難備援中心架構？",
        "q_en": "When designing a disaster recovery strategy with near-zero RTO and near-zero RPO requirements, which type of alternate site must be implemented?",
        "a": "鏡像站點（Mirrored Site / Redundant Site）",
        "b": "熱站點（Hot Site）",
        "c": "溫站點（Warm Site）",
        "d": "冷站點（Cold Site）",
        "ans": "A",
        "exp": "應選 A。鏡像站點（Mirrored Site）是完全對等、即時同步複製資料的雙活（Active-Active）或熱備援站點，系統與資料完全鏡像，發生災難時可瞬間接管，達到 RTO ≈ 0 與 RPO ≈ 0。一般熱站點（Hot Site）雖然設備齊全且備份已載入，但切換仍需數分鐘至數小時，無法做到零中斷。",
        "detailed_exp": "正確答案：A。**備援站點（Alternate Sites）比較矩陣**：\n\n| 站點類型 | 設施/電力 | 硬體/伺服器 | 資料同步狀態 | RTO (復原時間) | 成本 |\n| :--- | :--- | :--- | :--- | :--- | :--- |\n| **Mirrored Site（鏡像站）** | 完整 | 完整且即時運作 | **即時同步鏡像** | **≈ 0（即時切換）** | **最高** |\n| **Hot Site（熱站）** | 完整 | 完整配備 | 定期備份/非即時同步 | 數分鐘至數小時 | 高 |\n| **Warm Site（溫站）** | 完整 | 部分配備（需安裝設定）| 無現成資料（需還原備份）| 數小時至數天 | 中等 |\n| **Cold Site（冷站）** | 僅空房/水電空調 | **無硬體** | 無資料 | 數天至數週 | 最低 |\n| **Mobile Site（行動站）** | 模組化拖車 | 依合約配置 | 現場部署 | 視調度而定 | 彈性 |\n\n當核心金融交易等業務無法容忍任何一筆資料遺失（RPO=0）與停機（RTO=0）時，唯一解法為雙活鏡像站點。",
        "opt_a_exp": "✅ A 正確理由：鏡像站點具備即時雙向同步與全冗餘架構，可達成接近零的 RTO 與 RPO。",
        "opt_b_exp": "❌ B 錯誤原因：熱站點雖然數小時內可運作，但通常使用非同步或批次備份，仍存在微量 RTO 與 RPO 落差。",
        "opt_c_exp": "❌ C 錯誤原因：溫站點缺乏最新資料與完整配置，需要數天時間還原與設定，無法滿足零中斷需求。",
        "opt_d_exp": "❌ D 錯誤原因：冷站點僅有場地與水電，採購與安裝硬體需耗費數週以上時間。"
    },

    # =========================================================================
    # DOMAIN 8: 軟體開發安全 (Software Development Security)
    # =========================================================================
    {
        "domain": "Domain 8: 軟體開發安全",
        "q": "在安全軟體開發生命週期中，若某應用程式在執行權限檢查（Time of Check）與實際存取資源（Time of Use）之間存在時間差，導致攻擊者可藉此縫隙置換檔案或符號連結（Symlink）而獲取未授權存取，此漏洞屬於下列何種攻擊？",
        "q_en": "In software security, when a vulnerability arises from a time gap between the moment a resource is verified and the moment it is accessed, allowing an attacker to modify the resource in between, which vulnerability does this describe?",
        "a": "檢查時間與使用時間競態條件漏洞（TOCTTOU / Race Condition）",
        "b": "跨網站請求偽造（Cross-Site Request Forgery, CSRF）",
        "c": "結構化查詢語言注入攻擊（SQL Injection）",
        "d": "記憶體釋放後使用漏洞（Use-After-Free）",
        "ans": "A",
        "exp": "應選 A。TOCTTOU（Time of Check to Time of Use，亦稱檢查時間至使用時間）屬於狀態競態條件（Race Condition）的一種非同步攻擊。攻擊者利用程式在「驗證權限狀態」到「真正執行操作」之間的微小延遲，抽換受保護的資源或檔案指向，使未獲授權的惡意操作被執行。",
        "detailed_exp": "正確答案：A。**TOCTTOU (Time of Check to Time of Use)** 概念深度剖析：\n- **成因**：多工（Multitasking）或多執行緒環境中，程式執行不是原子操作（Atomic Operation）。\n  1. 步驟 1（Check）：系統檢查使用者是否具有存取 `/tmp/safe_file` 的權限（判定為合規）。\n  2. 攻擊者介入：在步驟 1 與步驟 2 之間，快速建立符號連結（Symlink）將 `/tmp/safe_file` 指向 `/etc/shadow`。\n  3. 步驟 2（Use）：系統以特權身分直接開啟並寫入檔案，導致系統重要密碼檔遭到竄改。\n- **防禦對策**：\n  - 實作**原子操作（Atomic Operations）**（將檢查與使用綁定在單一不可中斷的系統呼叫中，如 `open(O_CREAT | O_EXCL)`）。\n  - 使用檔案描述元（File Descriptors）而非檔名來鎖定與操作資源。\n  - 避免在共用暫存目錄（如 `/tmp`）中使用可預測檔名。",
        "opt_a_exp": "✅ A 正確理由：TOCTTOU 完美描述了檢查與使用之間因時間差導致狀態被惡意置換的競態條件缺陷。",
        "opt_b_exp": "❌ B 錯誤原因：CSRF 是一種類似欺騙瀏覽器在已認證狀態下發送非預期 HTTP 請求的 Web 攻擊。",
        "opt_c_exp": "❌ C 錯誤原因：SQL 注入是利用未過濾的使用者輸入竄改後端資料庫查詢語法的漏洞。",
        "opt_d_exp": "❌ D 錯誤原因：Use-After-Free 是指記憶體被釋放後指針未清空導致的記憶體損壞漏洞。"
    },
    {
        "domain": "Domain 8: 軟體開發安全",
        "q": "在 Web 應用程式安全防禦中，為了徹底防止「SQL 隱碼攻擊（SQL Injection）」，開發團隊應優先採用下列哪一項安全編碼實作？",
        "q_en": "In secure Web application development, which coding practice is considered the primary and most effective defense against SQL Injection attacks?",
        "a": "參數化查詢與預先編譯語句（Parameterized Queries / Prepared Statements）",
        "b": "僅在用戶端使用 JavaScript 進行輸入字元長度限制",
        "c": "對使用者輸入中的單引號（'）進行簡單黑名單過濾",
        "d": "使用 Web 應用程式防火牆（WAF）作為唯一防線，原始碼無需修改",
        "ans": "A",
        "exp": "應選 A。參數化查詢（Parameterized Queries / Prepared Statements）確保資料庫引擎將使用者輸入一律視為「純資料參數（Data）」，而非可執行的「SQL 語法指令（Code）」，即使輸入包含惡意引號或 SQL 關鍵字也不會改變語法結構，是防禦 SQL 隱碼最根本有效的方式。",
        "detailed_exp": "正確答案：A。**SQL 隱碼攻擊（SQLi）防禦最佳實務**：\n1. **主要防禦（Primary Control）**：**參數化查詢（Prepared Statements / Parameterized Queries）**。\n   - 原理：SQL 語法在編譯時就已經確定結構（如 `SELECT * FROM users WHERE id = ?`），使用者的輸入值是在執行階段以純參數傳遞進去，資料庫永遠不會將參數解析為 SQL 指令。\n2. **次要防禦（Secondary Controls）**：\n   - **預存程序（Stored Procedures）**（前提是預存程序內部亦必須使用參數化，而非動態字串拼接）。\n   - **輸入驗證（Allowlist Input Validation）**：使用正規表示式限制型態與字元集。\n   - **最小權限原則**：資料庫連線帳號僅給予必要權限，嚴格禁止使用 `sa` 或 `root` 執行日常應用查詢。\n用戶端 JavaScript 驗證極易被繞過；黑名單過濾容易遭編碼變形（如 URL/十六進位編碼）繞過；WAF 屬於深度防禦輔助，不能取代安全的原始碼編寫。",
        "opt_a_exp": "✅ A 正確理由：參數化查詢嚴格區分代碼與數據，是消滅 SQL Injection 的根本防禦技術。",
        "opt_b_exp": "❌ B 錯誤原因：用戶端驗證可輕易被 Burp Suite 等代理工具直接繞過，不具備安全保證。",
        "opt_c_exp": "❌ C 錯誤原因：黑名單過濾極易被各種混淆、雙重編碼或註解符號繞過，屬於脆弱防禦。",
        "opt_d_exp": "❌ D 錯誤原因：WAF 無法攔截所有新型變種攻擊，不能作為忽視原始碼安全修補的藉口。"
    },
    {
        "domain": "Domain 8: 軟體開發安全",
        "q": "在關聯式資料庫安全架構中，為了防止「推論攻擊（Inference Attack）」與「聚合攻擊（Aggregation Attack）」洩漏高機密等級資料，並允許不同安全等級的使用者在同一個主鍵下看到不同敏感度的資料實例，資料庫管理系統通常實作下列哪一項技術？",
        "q_en": "In relational database security, which technique allows multiple instances of the same record with the same primary key to exist at different classification levels to prevent inference and aggregation attacks?",
        "a": "多重實例化（Polyinstantiation）",
        "b": "資料庫正規化（Database Normalization）",
        "c": "原子性鎖定（Two-Phase Locking）",
        "d": "資料外洩防護（DLP）",
        "ans": "A",
        "exp": "應選 A。多重實例化（Polyinstantiation）允許資料庫中存在多個具有相同主鍵（Primary Key）但安全等級與內容不同的紀錄副本。例如：機密使用者可以看到真實的極機密航行目的地，而未授權使用者查詢同一航班主鍵時只會看到假目的地（Cover story），防止使用者透過主鍵衝突推論出高機密資料的存在。",
        "detailed_exp": "正確答案：A。**多重實例化（Polyinstantiation）** 是多等級安全（MLS）資料庫的核心技術：\n- **問題背景**：若未經授權的使用者嘗試插入一個主鍵為 `Flight-007` 的公開紀錄，而資料庫已有一筆機密級 `Flight-007` 存在：\n  - 若系統回傳「主鍵已存在錯誤」，低權限使用者即可**推論（Inference）**出系統中正有一筆機密的 `Flight-007` 秘密任務正在執行。\n  - 若允許直接覆蓋，則會破壞高機密資料的完整性。\n- **解決方案（Polyinstantiation）**：\n  - 系統將「安全等級標籤」納入主鍵的一部分。\n  - 允許同時存在 `Flight-007 [Unclassified] -> 目的地: 訓練基地` 與 `Flight-007 [Top Secret] -> 目的地: 敵後作戰區` 兩筆實例。\n  - 低權限使用者只能看到公開版本，完全無法察覺高機密版本的存在，杜絕了推論洩漏與隱藏通道（Covert Channel）。",
        "opt_a_exp": "✅ A 正確理由：多重實例化為不同安全等級建立同一主鍵的多個版本，有效防止推論與聚合攻擊。",
        "opt_b_exp": "❌ B 錯誤原因：資料庫正規化（1NF~3NF）是消除資料冗餘與維持關聯一致性的結構設計，非安全存取控制。",
        "opt_c_exp": "❌ C 錯誤原因：兩階段鎖定用於確保資料庫交易的並行控制（Concurrency）與隔離性（Isolation）。",
        "opt_d_exp": "❌ D 錯誤原因：DLP 用於監控與防止機密外傳，並非資料庫內部多重版本實例化機制。"
    },
    {
        "domain": "Domain 8: 軟體開發安全",
        "q": "下列哪一種惡意程式（Malware）的核心特性是：它不依附在任何宿主檔案（Host file）上，能夠利用網路通訊協定弱點在主機之間完全自主且自動化地自我複製與傳播？",
        "q_en": "Which type of malware is characterized by its ability to replicate and spread across network systems autonomously without requiring human intervention or attaching itself to a host file?",
        "a": "電腦蠕蟲（Computer Worm）",
        "b": "檔案型病毒（File Infector Virus）",
        "c": "特洛伊木馬（Trojan Horse）",
        "d": "邏輯炸彈（Logic Bomb）",
        "ans": "A",
        "exp": "應選 A。電腦蠕蟲（Worm）是獨立運行的自包含惡意程式，具備主動網路傳播能力，無需依附在其他可執行檔上，也無需人為觸發即可利用漏洞自我複製擴散；而病毒（Virus）必須依附在宿主檔案上且通常需要使用者執行才會被啟動；特洛伊木馬偽裝成正常軟體欺騙使用者安裝。",
        "detailed_exp": "正確答案：A。**惡意程式分類特性比較（CISSP 考點）**：\n- **蠕蟲（Worm）**：**獨立運作（Self-contained）**、**自我複製（Self-replicating）**、**自主透過網路傳播（Network propagation）**，如 Stuxnet、WannaCry。其最大危害是大量消耗網路頻寬與系統資源，並快速橫向感染。\n- **病毒（Virus）**：**必須依附於宿主程式（Host required）**（如 .exe、巨集文件、開機磁區），必須透過使用者執行或開啟宿主程式才能被觸發與傳播。\n- **特洛伊木馬（Trojan Horse）**：**偽裝成有用或無害的應用程式**（如破解工具、遊戲），誘導使用者主動執行，內部暗藏後門或惡意載荷，本身不具備自我複製能力。\n- **邏輯炸彈（Logic Bomb）**：內嵌於程式中、在**特定邏輯條件或時間（如特定日期、員工被刪除帳號時）觸發**的惡意代碼片段。\n- **Rootkit**：深植於作業系統核心（Kernel/Ring 0）或韌體中，專門用於**隱藏惡意行程與後門存取**的工具包。",
        "opt_a_exp": "✅ A 正確理由：蠕蟲為獨立程式，具備完全自動化的網路自主傳播與感染機制。",
        "opt_b_exp": "❌ B 錯誤原因：病毒必須依附於宿主檔案，且依賴宿主被執行才能啟動與傳染。",
        "opt_c_exp": "❌ C 錯誤原因：木馬靠偽裝欺騙使用者手動執行，本身不具備自主跨網路複製的能力。",
        "opt_d_exp": "❌ D 錯誤原因：邏輯炸彈是依賴特定事件或條件觸發的代碼，不具備自主傳播特性。"
    }
]

# Let's assign IDs to new questions starting from max_id + 1
for idx, q in enumerate(NEW_QUESTIONS):
    q["id"] = max_id + 1 + idx
    # Default tags
    if "exp" not in q:
        q["exp"] = q.get("detailed_exp", "")[:120]
    questions.append(q)

print(f"\nAdded {len(NEW_QUESTIONS)} high-yield core CISSP questions.")
print(f"New total questions: {len(questions)}")

# Update domain counts
domain_counts = {}
for q in questions:
    d = q.get('domain', 'Unknown')
    domain_counts[d] = domain_counts.get(d, 0) + 1

print("\nUpdated Domain Balance:")
for d, n in sorted(domain_counts.items()):
    pct = n / len(questions) * 100
    bar = "█" * int(pct / 2)
    print(f"  {d:<45} {n:>4} ({pct:>5.1f}%) {bar}")

# Save questions.json and dist_static/questions.json
with open(q_file, 'w', encoding='utf-8') as f:
    json.dump(questions, f, ensure_ascii=False, indent=2)
with open(dist_file, 'w', encoding='utf-8') as f:
    json.dump(questions, f, ensure_ascii=False, indent=2)
print("Saved questions.json and dist_static/questions.json.")

# Insert into SQLite DB
if db_file.exists():
    conn = sqlite3.connect(db_file)
    cur = conn.cursor()
    for q in NEW_QUESTIONS:
        cur.execute("""
            INSERT OR REPLACE INTO practice_questions (
                id, bank_id, question_number, prompt, prompt_zh,
                option_a, option_a_zh, option_b, option_b_zh,
                option_c, option_c_zh, option_d, option_d_zh,
                answer_key, explanation, explanation_zh, detailed_explanation_zh,
                option_a_explanation_zh, option_b_explanation_zh,
                option_c_explanation_zh, option_d_explanation_zh,
                source_reference, source_page, is_disabled, needs_review, created_at, updated_at
            ) VALUES (
                ?, 2, ?, ?, ?,
                ?, ?, ?, ?,
                ?, ?, ?, ?,
                ?, ?, ?, ?,
                ?, ?,
                ?, ?,
                ?, 1, 0, 0, datetime('now'), datetime('now')
            )
        """, (
            q["id"], q["id"], q["q_en"], q["q"],
            q["a"], q["a"], q["b"], q["b"],
            q["c"], q["c"], q["d"], q["d"],
            q["ans"], q["exp"], q["exp"], q["detailed_exp"],
            q["opt_a_exp"], q["opt_b_exp"], q["opt_c_exp"], q["opt_d_exp"],
            "C:\\CISSP\\IVAN給的資料\\考試中常混淆名詞.txt"
        ))
    conn.commit()
    conn.close()
    print(f"Inserted {len(NEW_QUESTIONS)} new questions into data/cissp.db.")
