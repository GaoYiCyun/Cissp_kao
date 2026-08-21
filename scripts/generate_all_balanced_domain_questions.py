import json, sqlite3, sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

# Re-load base questions (filter any >= 1820 to start fresh from 1471 base)
q_file = Path('questions.json')
dist_file = Path('dist_static/questions.json')
db_file = Path('data/cissp.db')

questions = json.load(open(q_file, encoding='utf-8'))
base_questions = [q for q in questions if q['id'] <= 1819]
print(f"Base valid questions: {len(base_questions)}")

# Top-tier high yield CISSP questions based on C:\CISSP study materials
SUPPLEMENTAL_QUESTIONS = [
    # -------------------------------------------------------------
    # DOMAIN 2: 資產安全 (Asset Security)
    # -------------------------------------------------------------
    {
        "domain": "Domain 2: 資產安全",
        "q": "在 NIST SP 800-88《媒體淨化指引》中，若要將儲存機密資料的硬碟轉交給組織外部使用，且必須抵禦實驗室進階取證技術的攻擊者，應採取哪一層級的資料淨化？",
        "q_en": "According to NIST SP 800-88, which level of media sanitization is required when releasing storage media outside the organization where it must resist advanced laboratory attack techniques?",
        "a": "邏輯清除（Clear）",
        "b": "淨除（Purge）",
        "c": "格式化（Reformat）",
        "d": "刪除檔案配置表（Delete FAT）",
        "ans": "B",
        "exp": "應選 B。NIST SP 800-88 將資料淨化分為 Clear（清除）、Purge（淨除，抵禦實驗室進階取證）與 Destroy（銷毀）。釋出至組織外且需抵禦實驗室分析時必須至少執行 Purge 或 Destroy。",
        "detailed_exp": "正確答案：B。依據 NIST SP 800-88 Rev. 1 標準：\n1. Clear（清除）：使用邏輯覆寫，抵禦常規鍵盤讀取。\n2. Purge（淨除）：採用消磁（Degaussing）或密碼學抹除（Cryptographic Erase），抵禦進階實驗室取證還原。\n3. Destroy（銷毀）：實體破壞媒體本身（如碎裂、焚毀）。",
        "opt_a_exp": "❌ A 錯誤原因：Clear 僅能防範常規鍵盤工具與邏輯存取還原，無法抵禦實驗室取證分析。",
        "opt_b_exp": "✅ B 正確理由：Purge 能確保資料即使在專業取證實驗室環境下也無法被還原。",
        "opt_c_exp": "❌ C 錯誤原因：格式化僅重建檔案系統，磁區上的原始資料殘留完整，極易被資料救援工具還原。",
        "opt_d_exp": "❌ D 錯誤原因：刪除檔案表僅移除指標，資料未被抹除，不具備防護力。"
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
        "exp": "應選 A。資料擁有者（Data Owner）通常是業務主管，負責分類、存取規則與保存年限，承擔最終問責；資料保管者（Data Custodian）負責落實技術控制與備份維護。",
        "detailed_exp": "正確答案：A。CISSP 角色職責：\n- 資料擁有者（Data Owner）：承擔資產最終問責（Accountability），決定分類標籤、存取政策與保存期。\n- 資料保管者（Data Custodian）：負責技術實作（Responsibility），如備份、加密、存取清單維護。",
        "opt_a_exp": "✅ A 正確理由：資料擁有者負責決策與授權，資料保管者負責技術實作與備份，符合標準職責劃分。",
        "opt_b_exp": "❌ B 錯誤原因：最終法律問責在於資料擁有者，而非保管者。",
        "opt_c_exp": "❌ C 錯誤原因：日常修補由保管者執行，保存期限由擁有者決定，敘述顛倒。",
        "opt_d_exp": "❌ D 錯誤原因：管理員兼任擁有者將違反職責分離原則，形成內部控制風險。"
    },
    {
        "domain": "Domain 2: 資產安全",
        "q": "當組織採用自我加密硬碟（Self-Encrypting Drive, SED）儲存機密資料，若需快速且安全地淘汰硬碟並確保資料無法被還原，最有效且被廣泛接受的淨化技術為何？",
        "q_en": "When an organization uses Self-Encrypting Drives (SED) to store sensitive data and needs to rapidly and securely sanitize the drives upon retirement, which technique is most effective and widely accepted?",
        "a": "密碼學抹除（Cryptographic Erase, CE）",
        "b": "覆寫三次隨機位元組（3-pass Overwrite）",
        "c": "消磁處理（Degaussing）",
        "d": "低階格式化（Low-level Format）",
        "ans": "A",
        "exp": "應選 A。密碼學抹除（Cryptographic Erase, CE）透過破壞硬碟內部用於解密資料的媒體金鑰（MEK），使儲存的密文永遠無法解密還原，達到 Purge 級別淨化。",
        "detailed_exp": "正確答案：A。密碼學抹除（CE）銷毀硬體晶片內的解密金鑰，使快閃或磁盤上的密文在數學上無法被破解，等同於瞬間淨化，且符合 NIST SP 800-88 Purge 標準。",
        "opt_a_exp": "✅ A 正確理由：密碼學抹除銷毀解密金鑰，使資料瞬間成為無法破解的隨機密文。",
        "opt_b_exp": "❌ B 錯誤原因：覆寫耗時極長，且對 SSD/SED 的磨損均衡區塊無法保證完全覆寫。",
        "opt_c_exp": "❌ C 錯誤原因：消磁對 SSD 等半導體快閃記憶體無效。",
        "opt_d_exp": "❌ D 錯誤原因：低階格式化無法保證銷毀加密金鑰。"
    },
    {
        "domain": "Domain 2: 資產安全",
        "q": "在資料外洩防護（DLP）技術架構中，下列何者屬於針對「使用中資料（Data in Use）」的安全控制措施？",
        "q_en": "In a Data Loss Prevention (DLP) architecture, which of the following is considered a security control for 'Data in Use'?",
        "a": "端點代理程式限制螢幕擷取、剪貼簿複製及列印敏感內容",
        "b": "使用 IPsec 隧道加密網路交換器之間的傳輸封包",
        "c": "對儲存於 SAN/NAS 上的離線資料庫檔案進行 AES-256 全磁碟加密",
        "d": "在防火牆上設置深度封包檢測阻斷未授權的對外連線",
        "ans": "A",
        "exp": "應選 A。Data in Use（使用中資料）指存在於 RAM、CPU 快取或正在被使用者端點應用程式編輯操作的資料；端點 DLP 透過限制剪貼簿複製、螢幕截圖、列印或拖曳操作來保護使用中資料。",
        "detailed_exp": "正確答案：A。資料的三種狀態與 DLP 保護：\n1. Data at Rest（靜態儲存資料）：儲存在硬碟、NAS、備份磁帶中；主要透過資料庫加密、全磁碟加密（FDE）保護。\n2. Data in Transit / Motion（傳輸中資料）：在網路上流動的封包；主要透過 TLS、IPSec、網路 DLP 保護。\n3. Data in Use（使用中資料）：正在記憶體中被載入、編輯、處理的資料；主要透過端點 DLP（限制列印、螢幕截圖、剪貼簿）保護。",
        "opt_a_exp": "✅ A 正確理由：限制剪貼簿複製與螢幕擷取屬於標準的 Endpoint DLP 針對 Data in Use 控制。",
        "opt_b_exp": "❌ B 錯誤原因：IPsec 加密保護的是 Data in Transit（傳輸中資料）。",
        "opt_c_exp": "❌ C 錯誤原因：全磁碟加密保護的是 Data at Rest（靜態儲存資料）。",
        "opt_d_exp": "❌ D 錯誤原因：防火牆封包過濾保護的是網路層傳輸（Data in Transit）。"
    },
    {
        "domain": "Domain 2: 資產安全",
        "q": "在資訊資產分類標籤管理中，「標記（Marking）」與「加標籤（Labeling）」的主要目的為何？",
        "q_en": "In information classification management, what is the primary purpose of asset labeling and marking?",
        "a": "確保經手該資產的人員與系統能清楚識別其機密等級，並依規範實施對應的安全防護措施",
        "b": "防止競爭對手透過逆向工程獲取軟體原始碼",
        "c": "自動將所有內部文件上傳至公有雲端進行備份",
        "d": "取代強制存取控制（MAC）中的敏感度標籤機制",
        "ans": "A",
        "exp": "應選 A。標記（Marking，如文件頁首頁尾標註 Confidential）與加標籤（Labeling，如實體媒體標籤或中繼資料標籤）的核心目的，是讓所有人員與自動化系統在第一時間清楚知曉該資產的機密等級與處理要求。",
        "detailed_exp": "正確答案：A。標記與標籤（Labeling and Marking）能確保人員、搬運者與技術防禦工具（如 DLP 系統）清楚辨識資料等級，防止機密資料被誤放在公開區域或不當處理。",
        "opt_a_exp": "✅ A 正確理由：標記讓人員與系統即時識別敏感度並採取合規防護，是資產分類落實的核心手段。",
        "opt_b_exp": "❌ B 錯誤原因：防止逆向工程需使用代碼混淆（Obfuscation），而非實體或邏輯標籤。",
        "opt_c_exp": "❌ C 錯誤原因：標籤不會自動上傳雲端，且機密資料通常限制上傳公有雲。",
        "opt_d_exp": "❌ D 錯誤原因：標籤是用於輔助存取控制，並非取代 MAC 架構。"
    },

    # -------------------------------------------------------------
    # DOMAIN 6: 安全評估與測試 (Security Assessment & Testing)
    # -------------------------------------------------------------
    {
        "domain": "Domain 6: 安全評估與測試",
        "q": "在執行滲透測試（Penetration Testing）前，測試團隊與受測組織必須共同簽署何種文件，以明確界定測試範疇、授權時段、免責條款與禁止測試的資產？",
        "q_en": "Prior to conducting a penetration test, which document must be formally agreed upon and signed to define the scope, testing window, liabilities, and restricted assets?",
        "a": "交戰規則（Rules of Engagement, ROE）",
        "b": "軟體測試案例規範（Test Case Specification）",
        "c": "服務水準協議（Service Level Agreement, SLA）",
        "d": "商業影響分析報告（Business Impact Analysis, BIA）",
        "ans": "A",
        "exp": "應選 A。交戰規則（Rules of Engagement, ROE）明確定義測試目標、允許/禁止的手法、測試時段與緊急通報窗口，避免引發未授權侵入或法律糾紛。",
        "detailed_exp": "正確答案：A。交戰規則（ROE）是滲透測試的最高指導合約，規定測試範圍、測試時段、限制條件（如禁止 DoS）及合法授權免責條款。",
        "opt_a_exp": "✅ A 正確理由：交戰規則（ROE）是規範滲透測試範疇、手法、時段與法律授權的標準文件。",
        "opt_b_exp": "❌ B 錯誤原因：測試案例規範用於功能測試，無法作為法律授權合約。",
        "opt_c_exp": "❌ C 錯誤原因：SLA 是服務商與客戶約定服務品質指標的合約。",
        "opt_d_exp": "❌ D 錯誤原因：BIA 用於評估業務中斷影響，屬於 BCP 範疇。"
    },
    {
        "domain": "Domain 6: 安全評估與測試",
        "q": "下列關於「靜態應用程式安全測試（SAST）」與「動態應用程式安全測試（DAST）」的比較，何者最為正確？",
        "q_en": "Which of the following statements correctly compares Static Application Security Testing (SAST) and Dynamic Application Security Testing (DAST)?",
        "a": "SAST 是白箱測試，在不執行程式的情況下分析原始碼；DAST 是黑箱測試，在應用程式執行時透過外部輸入模擬攻擊",
        "b": "SAST 只能在正式生產環境運作時進行；DAST 必須取得應用程式原始碼才能測試",
        "c": "SAST 能有效發現執行時期（Runtime）的組態問題；DAST 能直接指出原始碼第幾行存在缺陷",
        "d": "SAST 與 DAST 均屬於模糊測試（Fuzz Testing）的衍生技術，無法在 CI/CD 中自動化執行",
        "ans": "A",
        "exp": "應選 A。SAST（白箱）直接分析未運行的原始碼，能定位具體行號；DAST（黑箱）在執行時發送測試請求，擅長發現 Runtime 缺陷與組態錯誤。",
        "detailed_exp": "正確答案：A。SAST（白箱/原始碼階段）與 DAST（黑箱/運行階段）是 DevSecOps 流程中互補的兩大自動化安全測試技術。",
        "opt_a_exp": "✅ A 正確理由：精確總結了 SAST（未運行/白箱）與 DAST（運行中/黑箱）的本質特徵。",
        "opt_b_exp": "❌ B 錯誤原因：敘述顛倒。SAST 在編譯前分析原始碼，DAST 在系統運行時測試。",
        "opt_c_exp": "❌ C 錯誤原因：DAST 發現 Runtime 缺陷；SAST 才能定位原始碼行號。",
        "opt_d_exp": "❌ D 錯誤原因：SAST 與 DAST 均可高度整合進 CI/CD 管線中自動化執行。"
    },
    {
        "domain": "Domain 6: 安全評估與測試",
        "q": "針對雲端服務提供商的內部控制，若客戶需要一份「針對資安與機密性控制措施在特定期間（如 6 個月）內之營運有效性（Operating Effectiveness）」的詳細第三方稽核報告，應索取下列何者？",
        "q_en": "When evaluating a service provider, which report provides detailed evidence of the operating effectiveness of controls over a period of time (e.g., 6 months)?",
        "a": "SOC 2 Type II 報告",
        "b": "SOC 2 Type I 報告",
        "c": "SOC 1 Type I 報告",
        "d": "SOC 3 公開報告",
        "ans": "A",
        "exp": "應選 A。SOC 2 評估信任服務準則（安全性、可用性、機密性等）；Type II 報告評估控制措施在一段時間（如 6-12 個月）內是否持續有效運作（Operating Effectiveness）。",
        "detailed_exp": "正確答案：A。SOC 2 Type II 報告檢驗特定期間內的控制營運有效性，提供最詳盡的第三方獨立稽核佐證。",
        "opt_a_exp": "✅ A 正確理由：SOC 2 Type II 驗證資安控制措施在特定期間內的持續營運有效性。",
        "opt_b_exp": "❌ B 錯誤原因：SOC 2 Type I 僅評估單一特定時間點的設計合理性。",
        "opt_c_exp": "❌ C 錯誤原因：SOC 1 專注於財務報告內部控制。",
        "opt_d_exp": "❌ D 錯誤原因：SOC 3 為公開簡要版報告，不提供詳細測試紀錄與有效性佐證。"
    },
    {
        "domain": "Domain 6: 安全評估與測試",
        "q": "在安全測試技術中，「模糊測試（Fuzz Testing / Fuzzing）」的核心原理與主要目標為何？",
        "q_en": "What is the primary mechanism and objective of Fuzz Testing (Fuzzing) in software security assessment?",
        "a": "向目標軟體的輸入介面發送大量非預期、畸形或隨機產生的資料，以觀察程式是否發生崩潰、記憶體洩漏或例外處理異常",
        "b": "由人工逐行審查原始碼以確保符合企業編碼風格規範",
        "c": "比對資料庫欄位中的雜湊值以破解弱密碼",
        "d": "在網路閘道器上模擬阻斷服務攻擊以測試頻寬上限",
        "ans": "A",
        "exp": "應選 A。模糊測試（Fuzzing）是一種自動化軟體測試技術，透過輸入大量隨機、畸形或邊界條件的非預期 Payload，藉此發現緩衝區溢位、未捕捉例外或未預期崩潰漏洞。",
        "detailed_exp": "正確答案：A。Fuzzing 透過變異（Mutation-based）或產生（Generation-based）大量畸形資料輸入 API、檔案解析器或網路通訊埠，能有效發現隱藏的記憶體安全漏洞與拒絕服務缺陷。",
        "opt_a_exp": "✅ A 正確理由：模糊測試的核心即是以自動化畸形輸入探測程式的邊界條件與崩潰漏洞。",
        "opt_b_exp": "❌ B 錯誤原因：人工逐行審查屬於手動程式碼審查（Manual Code Review）。",
        "opt_c_exp": "❌ C 錯誤原因：比對雜湊值屬於密碼破解或彩虹表攻擊技術。",
        "opt_d_exp": "❌ D 錯誤原因：模擬流量測試頻寬屬於壓力測試（Stress Testing）。"
    },
    {
        "domain": "Domain 6: 安全評估與測試",
        "q": "在災難復原與營運持續演練中，若組織召集各部門關鍵主管與應變人員，在會議室內依據虛擬災難情境進行口頭逐步推演與角色職責討論，此種演練方式屬於何種類型？",
        "q_en": "In BCP/DR testing, when key personnel gather in a conference room to walk through a hypothetical disaster scenario and verbally review roles without interrupting production systems, which type of test is this?",
        "a": "兵棋推演／桌面演練（Tabletop Exercise / Structured Walkthrough）",
        "b": "完全中斷測試（Full Interruption Test）",
        "c": "平行測試（Parallel Test）",
        "d": "檢查清單核對（Checklist Test）",
        "ans": "A",
        "exp": "應選 A。兵棋推演／桌面演練（Tabletop Exercise）由關鍵人員在會議室中討論情境應對步驟，成本低且對生產系統零風險；而平行測試在備援站啟動系統；完全中斷測試會真正關閉生產系統進行切換。",
        "detailed_exp": "正確答案：A。BCP/DR 演練層級（風險由低至高）：\n1. Checklist / Read-Through（文件核對）：個別檢查清單。\n2. Tabletop / Structured Walkthrough（桌面演練）：在會議室口頭推演情境。\n3. Simulation（模擬測試）：模擬部分實體或技術應變，不中斷生產。\n4. Parallel（平行測試）：備援站啟動並處理資料，生產站維持運行。\n5. Full Interruption（完全中斷）：關閉主要站點切換至備援站，風險最高。",
        "opt_a_exp": "✅ A 正確理由：桌面演練是在會議室內進行的情境口頭推演，具備零業務中斷風險優勢。",
        "opt_b_exp": "❌ B 錯誤原因：完全中斷測試會真正關閉生產環境，風險最高且成本極大。",
        "opt_c_exp": "❌ C 錯誤原因：平行測試需要真正啟動備援設施並處理實際交易進行驗證。",
        "opt_d_exp": "❌ D 錯誤原因：檢查清單測試僅分發文件各自核對，缺乏多方互動情境推演。"
    },

    # -------------------------------------------------------------
    # DOMAIN 7: 安全維運 (Security Operations)
    # -------------------------------------------------------------
    {
        "domain": "Domain 7: 安全維運",
        "q": "在數位鑑識（Digital Forensics）中，依據「揮發性順序（Order of Volatility）」，當抵達受害主機現場時應最優先擷取下列哪一項證據？",
        "q_en": "In a digital forensics investigation, according to the Order of Volatility, which type of evidence should be acquired FIRST from a compromised live system?",
        "a": "處理器快取與暫存器（CPU Registers and Cache）及實體記憶體（RAM）",
        "b": "本地傳統硬碟（Local Hard Drive）",
        "c": "遠端備份磁帶（Remote Backup Tapes）",
        "d": "印表機列印出的紙本報表（Printouts）",
        "ans": "A",
        "exp": "應選 A。依據 RFC 3227 揮發性順序，暫存器、快取與動態記憶體（RAM）斷電即失，且包含未加密金鑰與即時網路連線，必須最先進行揮發性擷取。",
        "detailed_exp": "正確答案：A。揮發性順序由高至低：暫存器/快取 -> 記憶體（RAM）-> 暫存檔/Swap -> 硬碟 -> 遠端日誌 -> 備份磁帶/紙本。",
        "opt_a_exp": "✅ A 正確理由：暫存器與記憶體屬於最高揮發性資產，斷電或系統重啟即永遠消失。",
        "opt_b_exp": "❌ B 錯誤原因：硬碟為非揮發性媒體，斷電後資料依然保留，順位在記憶體之後。",
        "opt_c_exp": "❌ C 錯誤原因：備份磁帶屬於長期封存媒體，揮發性最低。",
        "opt_d_exp": "❌ D 錯誤原因：紙本文件不會隨電力消失，屬於最後記錄項目。"
    },
    {
        "domain": "Domain 7: 安全維運",
        "q": "在資安事件應變流程（Incident Response Process）中，當確認某台伺服器遭到勒索軟體感染且正嘗試對內網進行橫向擴散時，首要任務應採取下列哪一個階段的行動？",
        "q_en": "During the Incident Response Process, when an analyst confirms that an internal server is infected with ransomware and attempting lateral movement, which phase's actions should be prioritized immediately?",
        "a": "遏制階段（Containment）— 將受害伺服器從網路隔離，阻止攻擊擴散",
        "b": "根除階段（Eradication）— 立即格式化伺服器並重新安裝作業系統",
        "c": "復原階段（Recovery）— 立即將最近的備份磁帶還原至生產主機",
        "d": "經驗教訓階段（Lessons Learned）— 召開檢討會議並撰寫總結報告",
        "ans": "A",
        "exp": "應選 A。事件應變六步驟為：準備 -> 偵測與分析 -> 遏制（Containment）-> 根除 -> 復原 -> 經驗教訓。一旦確認攻擊正在擴散，首要之務是遏制隔離，防止災情蔓延。",
        "detailed_exp": "正確答案：A。Containment（遏制/圍堵）的核心目的在於防止損害進一步擴大，並在不破壞揮發性記憶體證據的前提下隔離受害節點。",
        "opt_a_exp": "✅ A 正確理由：遏制（Containment）是阻止勒索軟體橫向擴散與損害蔓延的最優先核心動作。",
        "opt_b_exp": "❌ B 錯誤原因：未遏制前直接重灌會破壞揮發性鑑識證據且無法阻止攻擊源頭。",
        "opt_c_exp": "❌ C 錯誤原因：未完成漏洞修補前直接復原上線，新還原的主機將立即再次被感染。",
        "opt_d_exp": "❌ D 錯誤原因：經驗教訓是事件完全平息後的最後總結工作。"
    },
    {
        "domain": "Domain 7: 安全維運",
        "q": "若業務關鍵系統要求「復原時間目標（RTO）接近於零」且「復原點目標（RPO）接近於零」，應選擇下列哪一種災難備援中心架構？",
        "q_en": "When designing a disaster recovery strategy with near-zero RTO and near-zero RPO requirements, which type of alternate site must be implemented?",
        "a": "鏡像站點（Mirrored Site / Redundant Site）",
        "b": "熱站點（Hot Site）",
        "c": "溫站點（Warm Site）",
        "d": "冷站點（Cold Site）",
        "ans": "A",
        "exp": "應選 A。鏡像站點（Mirrored Site）是完全對等、即時同步複製資料的雙活站點，發生災難時可瞬間接管，達成 RTO ≈ 0 與 RPO ≈ 0。",
        "detailed_exp": "正確答案：A。備援站點比較：Mirrored Site（即時同步雙活，RTO≈0/RPO≈0，成本最高）> Hot Site（數分鐘/數小時）> Warm Site（數天）> Cold Site（數週）。",
        "opt_a_exp": "✅ A 正確理由：鏡像站點具備即時雙向同步架構，可達成接近零的 RTO 與 RPO。",
        "opt_b_exp": "❌ B 錯誤原因：熱站點通常使用非同步或批次備份，仍存在微量切換時間。",
        "opt_c_exp": "❌ C 錯誤原因：溫站點缺乏最新資料與完整配置，需數天時間還原與設定。",
        "opt_d_exp": "❌ D 錯誤原因：冷站點僅有場地與水電，採購與安裝需數週以上。"
    },
    {
        "domain": "Domain 7: 安全維運",
        "q": "在數位證據處理與法庭訴訟中，為了證明所擷取之硬碟映像檔（Disk Image）自採證當下起未曾遭受任何未授權竄改或變更，鑑識人員最主要依賴下列哪一項技術機制？",
        "q_en": "In digital forensics, which technical mechanism is primarily used to verify and prove that an acquired disk image has not been altered or tampered with since the time of collection?",
        "a": "在採證當下與後續分析時比對密碼學雜湊值（如 SHA-256 Hash）的一致性",
        "b": "使用防毒軟體對映像檔進行完整病毒掃描",
        "c": "將硬碟直接安裝回目標主機進行開機驗證",
        "d": "使用對稱金鑰對檔案名稱進行加密標註",
        "ans": "A",
        "exp": "應選 A。密碼學雜湊函數（如 SHA-256、SHA-3）具備雪崩效應與抗碰撞性，採證時產生的原始雜湊值若與法庭呈堂時計算的雜湊值完全相符，即可數學證明數位證據之完整性（Integrity）未受任何篡改。",
        "detailed_exp": "正確答案：A。數位證據可採信性（Admissibility）仰賴兩大支柱：\n1. 保管鏈（Chain of Custody）：詳細紀錄由誰採集、何時移交、如何保管的完整書面紀錄。\n2. 雜湊值校驗（Cryptographic Hash Verification）：採證前使用防寫硬體（Write Blocker），採證後立即計算 SHA-256 雜湊，並在後續每一步驟驗證雜湊值完全相同，證明證據未遭污染。",
        "opt_a_exp": "✅ A 正確理由：比對 SHA-256 雜湊值是證明數位證據完整性與未遭竄改的標準法庭技術佐證。",
        "opt_b_exp": "❌ B 錯誤原因：防毒掃描無法證明證據未被竄改，甚至可能修改檔案存取時間等中繼資料。",
        "opt_c_exp": "❌ C 錯誤原因：開機主機會立即寫入暫存檔與日誌，直接污染破壞原始證據。",
        "opt_d_exp": "❌ D 錯誤原因：加密檔名無法證明檔案內部二進位內容的完整性。"
    },

    # -------------------------------------------------------------
    # DOMAIN 8: 軟體開發安全 (Software Development Security)
    # -------------------------------------------------------------
    {
        "domain": "Domain 8: 軟體開發安全",
        "q": "在安全軟體開發生命週期中，若某應用程式在執行權限檢查（Time of Check）與實際存取資源（Time of Use）之間存在時間差，導致攻擊者可藉此縫隙抽換檔案指向而獲取未授權存取，此漏洞屬於下列何者？",
        "q_en": "In software security, when a vulnerability arises from a time gap between the moment a resource is verified and the moment it is accessed, allowing an attacker to modify the resource in between, which vulnerability does this describe?",
        "a": "檢查時間與使用時間競態條件漏洞（TOCTTOU / Race Condition）",
        "b": "跨網站請求偽造（Cross-Site Request Forgery, CSRF）",
        "c": "結構化查詢語言注入攻擊（SQL Injection）",
        "d": "記憶體釋放後使用漏洞（Use-After-Free）",
        "ans": "A",
        "exp": "應選 A。TOCTTOU（Time of Check to Time of Use）屬於狀態競態條件（Race Condition）的一種非同步攻擊，利用權限檢查與實際存取之間的時間縫隙抽換受保護資源。",
        "detailed_exp": "正確答案：A。TOCTTOU 防禦核心在於實作原子操作（Atomic Operations）與使用檔案描述元（File Descriptors）鎖定資源，杜絕時間差所引發的競態條件攻擊。",
        "opt_a_exp": "✅ A 正確理由：TOCTTOU 描述了因檢查與使用之間的時間差導致狀態遭抽換的競態條件漏洞。",
        "opt_b_exp": "❌ B 錯誤原因：CSRF 欺騙瀏覽器在已認證狀態下發送非預期請求。",
        "opt_c_exp": "❌ C 錯誤原因：SQL 注入是利用未過濾輸入竄改資料庫查詢語法的漏洞。",
        "opt_d_exp": "❌ D 錯誤原因：Use-After-Free 是指記憶體釋放後指標未清空的記憶體損壞缺陷。"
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
        "exp": "應選 A。參數化查詢（Prepared Statements）確保資料庫將使用者輸入一律視為純資料參數，而非可執行指令，是防禦 SQL 隱碼最根本有效的方式。",
        "detailed_exp": "正確答案：A。參數化查詢嚴格區隔 SQL 語法結構與傳入資料，徹底杜絕了惡意輸入被解譯為 SQL 指令執行的風險。",
        "opt_a_exp": "✅ A 正確理由：參數化查詢嚴格區分代碼與數據，是消滅 SQL Injection 的根本防禦技術。",
        "opt_b_exp": "❌ B 錯誤原因：用戶端驗證可輕易被代理工具繞過，不具備安全保證。",
        "opt_c_exp": "❌ C 錯誤原因：黑名單過濾極易被各種混淆或雙重編碼繞過。",
        "opt_d_exp": "❌ D 錯誤原因：WAF 屬於輔助防線，不能取代安全的原始碼編寫。"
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
        "exp": "應選 A。多重實例化（Polyinstantiation）允許資料庫中存在多個具有相同主鍵但安全等級不同的紀錄副本，防止低權限使用者透過主鍵衝突推論出高機密資料的存在。",
        "detailed_exp": "正確答案：A。多重實例化（Polyinstantiation）將安全等級標籤納入主鍵的一部分，為不同等級使用者提供適當視圖，杜絕推論攻擊與隱藏通道。",
        "opt_a_exp": "✅ A 正確理由：多重實例化為不同安全等級建立同一主鍵的多個版本，有效防止推論與聚合攻擊。",
        "opt_b_exp": "❌ B 錯誤原因：資料庫正規化是消除資料冗餘的架構設計，非安全存取控制。",
        "opt_c_exp": "❌ C 錯誤原因：兩階段鎖定用於確保交易並行控制與隔離性。",
        "opt_d_exp": "❌ D 錯誤原因：DLP 用於防止機密外傳，非資料庫內部版本控制機制。"
    },
    {
        "domain": "Domain 8: 軟體開發安全",
        "q": "下列哪一種惡意程式（Malware）的核心特性是：它不依附在任何宿主檔案上，能夠利用網路通訊協定弱點在主機之間完全自主且自動化地自我複製與傳播？",
        "q_en": "Which type of malware is characterized by its ability to replicate and spread across network systems autonomously without requiring human intervention or attaching itself to a host file?",
        "a": "電腦蠕蟲（Computer Worm）",
        "b": "檔案型病毒（File Infector Virus）",
        "c": "特洛伊木馬（Trojan Horse）",
        "d": "邏輯炸彈（Logic Bomb）",
        "ans": "A",
        "exp": "應選 A。電腦蠕蟲（Worm）是獨立運行的惡意程式，具備主動網路傳播與自我複製能力，無需依附在宿主檔案上，也無需人為執行觸發；而病毒必須依附宿主，木馬靠偽裝欺騙手動執行。",
        "detailed_exp": "正確答案：A。蠕蟲（Worm）具備自包含與網路自動傳播能力；病毒依附於宿主程式；木馬偽裝欺騙手動安裝；邏輯炸彈依賴特定條件觸發。",
        "opt_a_exp": "✅ A 正確理由：蠕蟲為獨立程式，具備完全自動化的網路自主傳播與感染機制。",
        "opt_b_exp": "❌ B 錯誤原因：病毒必須依附於宿主檔案，且依賴宿主被執行才能啟動。",
        "opt_c_exp": "❌ C 錯誤原因：木馬靠偽裝欺騙使用者手動執行，本身不具備跨網路自動傳播能力。",
        "opt_d_exp": "❌ D 錯誤原因：邏輯炸彈是依賴特定條件觸發的代碼，不具備自主傳播特性。"
    },
    {
        "domain": "Domain 8: 軟體開發安全",
        "q": "在現代 DevSecOps（安全開發運維一體化）實務中，「安全左移（Shift-Left Security）」策略的核心宗旨為何？",
        "q_en": "In DevSecOps practices, what is the fundamental principle of the 'Shift-Left Security' strategy?",
        "a": "將安全測試、威脅塑模與合規檢查盡早融入需求分析、架構設計與程式編寫的早期階段，而非延遲到部署前才進行",
        "b": "將所有資安責任完全移交給左側的基礎設施維運團隊承擔",
        "c": "在專案上線前一刻執行一次大規模滲透測試即可取代所有日常安全活動",
        "d": "禁止開發人員使用任何開源函式庫或第三方框架",
        "ans": "A",
        "exp": "應選 A。安全左移（Shift-Left Security）主張在軟體生命週期最前端（需求、架構、編碼階段）就引入威脅塑模、安全編碼規範與自動化 SAST 掃描，能大幅降低修補成本與安全債務（Security Debt）。",
        "detailed_exp": "正確答案：A。依據 NIST 與 CISSP SDLC 原則：在架構與編碼階段修復缺陷的成本，比在上線後或發生資安事件後的修復成本低 30 至 100 倍。安全左移將資安防護自動化嵌入 CI/CD 管線的各個早期環節。",
        "opt_a_exp": "✅ A 正確理由：安全左移的核心是在軟體開發生命週期早期嵌入安全控制與自動化測試。",
        "opt_b_exp": "❌ B 錯誤原因：DevSecOps 主張安全是全體人員的共同責任，而非單一部門承擔。",
        "opt_c_exp": "❌ C 錯誤原因：延遲至上線前才測試是傳統瀑布流的大缺點，與安全左移理念背道而馳。",
        "opt_d_exp": "❌ D 錯誤原因：現代開發允許使用開源元件，但需透過軟體物料清單（SBOM）與 SCA 工具進行安全管理。"
    }
]

# Assign clean sequential IDs
start_id = 1820
for idx, q in enumerate(SUPPLEMENTAL_QUESTIONS):
    q["id"] = start_id + idx
    base_questions.append(q)

print(f"Total questions after supplemental addition: {len(base_questions)}")

# Final domain breakdown
final_domain_counts = {}
for q in base_questions:
    d = q.get('domain', 'Unknown')
    final_domain_counts[d] = final_domain_counts.get(d, 0) + 1

print("\nFinal Balanced Domain Distribution:")
for d, n in sorted(final_domain_counts.items()):
    pct = n / len(base_questions) * 100
    bar = "█" * int(pct / 2)
    print(f"  {d:<45} {n:>4} ({pct:>5.1f}%) {bar}")

# Save questions.json and dist_static/questions.json
with open(q_file, 'w', encoding='utf-8') as f:
    json.dump(base_questions, f, ensure_ascii=False, indent=2)
with open(dist_file, 'w', encoding='utf-8') as f:
    json.dump(base_questions, f, ensure_ascii=False, indent=2)
print("\nSaved questions.json and dist_static/questions.json.")

# Insert into SQLite DB
if db_file.exists():
    conn = sqlite3.connect(db_file)
    cur = conn.cursor()
    for q in SUPPLEMENTAL_QUESTIONS:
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
    print(f"Inserted {len(SUPPLEMENTAL_QUESTIONS)} supplemental questions into data/cissp.db.")
