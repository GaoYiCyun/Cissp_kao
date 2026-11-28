# 官方題庫附圖題修正（放錯圖、裁切、題幹殘留、解析錯誤）

## 目標
108 題附圖題（88 張圖）全部由 Claude 開圖檢查過。這份規格要修正檢查時找到的問題：
- 1 張放錯的圖
- 約 25 張裁切問題
- 約 35 題題幹殘留的圖上文字或多餘的「原書圖示」說明
- 約 25 題的解析或翻譯錯誤

改完後，每一題的圖、題幹、答案、解析要彼此一致。

## 背景：資料怎麼來的
- 題目不要直接改 `questions.json`，它是建置產物。正確流程是改 `content/` 底下的覆寫檔，再執行 `python scripts/update_all_stores.py` 重新產生。
  - `content/official_bank_overrides.json`：
    - `en_fixes[id]`：英文欄位，鍵名用原始名稱 `stem`、`a`～`d`、`exp`、`key`。
    - `zh_fixes[id]`：中文欄位，鍵名用 `q_zh`、`a_zh`～`d_zh`、`exp_zh`。
    - `scenarios`：題組共用的情境文字，會套到題組的每一題。
  - `content/official_bank_figure_text_fixes.json`：`{id: {"q_en":..., "q":...}}`，清掉題幹裡的圖上文字。
  - `content/official_bank_figures.json`：`{題號: 圖檔路徑}`。
  - 實際套用邏輯在 `scripts/update_all_stores.py` 的 `build()`，大約第 55 行起。修改前先讀懂它：中文題幹、選項、解析各從哪裡來，以及 `detailed_exp` 是怎麼產生的。**選擇正確的覆寫位置，不要另外發明新機制。**
- 題組情境裡的「(The book’s diagram shows …)」「（原書圖示…）」佔位文字很可能來自 `scenarios`，要從源頭改。
- 圖片在 `figures/<id>.png`，是用 `scripts/extract_figures.py` 從 `CISSP/鸿鹄论坛_CISSP Official (ISC)2 Practice Tests英文（第3版）p.pdf` 裁出來的，可以用 PyMuPDF（`import fitz`）。頁碼一律從 0 起算。

## 要做的修改

### 1. 換圖（最優先）
- **Q782**：目前的圖是 Windows「Log Properties – Application」日誌設定視窗，那是 Q1132（Karen）的圖。Q782 問的是勒索軟體，正確的圖是紅色的 CryptoLocker 勒索畫面（「Your personal files are encrypted!」、倒數計時、Next 按鈕）。它在 PDF 第 210 頁（從 0 起算，書上印的頁碼是 189），是內嵌圖片 xref 644。請把它重新匯出到 `figures/782.png`，`figures/1132.png` 保持不動。

### 2. 重新裁切
每張改完都要親自打開檢查：不能有裁掉的標籤，也不能混進其他題的文字。
- **嚴重，要往外擴**：
  - 27：右側的「)」和上標「²」被切掉，要往右擴。
  - 518：右側「SIEM Appli…」被切掉，要往右擴；底部混進下一題「2. Jennifer needs to ensure…」，底部要收緊。
  - 841、842、843：底部「Active Directory」第二行和「Employee Workstations」被切掉，往下擴約 30px。
  - 417：底部「Client Workstation」被切到，往下擴約 5px。
  - 647：底部「Attacker」和右側伺服器被切到，往下、往右各擴約 10px。
- **輕微，頂端有上一行文字的殘影，裁掉頂端 8–12px**：62、81、85、88、166、173、212、226、234、245、275、389、414、434、490、492、544、551、631、652、756、773、776、782（換圖後若仍有殘影）。

### 3. 刪除題幹殘留
英文 `q_en` 和中文 `q` 兩邊都要處理，題目句子本身不可以改。
- **刪掉圖上文字碎片，或在題幹後面重貼的表格、清單**：
  - 62：英文從「What is the missing step?」之後全部刪掉，中文從「缺少的步驟是什麼？」之後全部刪掉。
  - 81：英文刪掉「II I Probability III IV Impact」，中文刪掉「III IV 影響 機率 III」。
  - 87：英文從「What tool is he using?」之後刪掉，中文從「請問他正在使用什麼工具？」之後刪掉。
  - 88：兩邊都刪掉「(Source: US Geological Survey)」。
  - 152：英文刪掉「Security Leaving No Categorization Org Clear Low…」到「…Source: NIST SP 800-88.」。中文刪掉「安全性分類 低安全性分類…」到「來源文件：NIST SP 800-88。」，句尾的「？」要保留。
  - 166：英文刪掉「Source: Certificate of Sanitization.」。
  - 173：英文刪掉「What process does this diagram show?」之後的全部內容。
  - 474：英文刪掉「Onpremise datacenter Authentication Trust relationship Cloud Service access service provider」，中文刪掉「身分驗證服務存取 信任關係 雲端服務提供者 本地資料中心」。
  - 492：英文刪掉從「Group Privileges System administrators …」到「User rights on desktop workstations」的整張表，中文刪掉對應的表格碎片。
  - 544：英文刪掉「What type of measurement is he providing for them?」之後的內容，中文刪掉「修復所需時間（天）與弱點數量的關係」。
  - 612：英文刪掉「most directly help enforce?」之後的矩陣文字。
  - 631：英文刪掉從「File Modifications Monday 8 a.m. …」開始的檔案變更清單，中文刪掉「檔案變更情況：…」。
  - 710：兩邊都刪掉「Account Balance: currency = 0 Owner: string AddFunds…」那一段。
  - 749：兩邊都刪掉題幹裡重貼的程式碼「int myarray[10]; myarray[10] = 8;」。
  - 756：英文刪掉「t=1 mo t=3 mo D F … t=4 mo t=3 mo」。
  - 770：英文刪掉從「WEEKS: 1 2 3 …」到「… TODAY」。
  - 773：英文刪掉從「Configuration Back-end User input …」到「Parameter tracking through code」，中文刪掉「配置輸入參數、使用者輸入參數、…後端輸入參數。」。
  - 776：英文刪掉「shown in the figure?」之後的內容，中文刪掉「哪種軟體開發模型？」之後的內容。
  - 828：兩邊都刪掉題幹裡的表格內容（「Company ID Company Name Address …」以及「123234 主街 …」）。
  - 909：英文刪掉「Executive Summary section …」到句尾，中文刪掉「執行摘要部分包含…特殊興趣領域。」。
  - 1018：英文刪掉從「SEX DATE OF BIRTH This card belongs to …」到「Form SSA-0000」。
  - 1182：英文刪掉「System Requirements … Operations and Maintenance」，中文刪掉「系統需求、軟體需求、…運營與維護。」。
- **刪掉題組情境裡的「原書圖示」佔位說明**（題組每一題都要處理，英文刪「(The book’s … diagram/chart shows …)」，中文刪「（原書圖示…）」「（原書邏輯圖…）」「（原書帳號開通示意圖…）」「（原書圖表…）」）：
  - 313/314/315、329/330/331、417/418/419、518/519/520、841、842、843、880/881/882、1178/1179/1180、1232/1233/1234。
  - 其中 329、518、880、1232 的佔位說明跟圖對不上（例如 329 寫 B 在內部，圖上 B 其實在網際網路另一端），一定要刪掉。
- **把「原書所示」改成指向圖片**：
  - 584/585/586：英文「shown in the book」改成「shown below」，中文「原書所示的結果」改成「如下圖所示的結果」。
  - 914/915/916：英文「shown in the book」改成「shown here」，中文「依原書所示的 Nikto 輸出」改成「依下圖所示的 Nikto 輸出」。
  - 174/175/176：情境改寫。英文：「[Scenario] In the diagram, user workstation A connects to the Internet (C) over link B, server E connects to the Internet over link D, and A and E are also directly connected by link F.」中文：「【情境】如圖所示，使用者工作站 A 經由鏈路 B 連到網際網路（C），伺服器 E 經由鏈路 D 連到網際網路，A 與 E 之間另有直接鏈路 F。」
- **SOC 題組 963/964/965**：表格已經在圖上了，所以刪掉情境裡逐條列出的 SOC 1/2/3 清單，只保留「Use the following table and your knowledge of the auditing process:」和「【情境】請依下表及你對稽核流程的了解作答：」。
- **選項裡混入的雜訊**：
  - 173 `d_en`：刪掉「 The following diagram shows a typical workstation and server and their connections to each other and the internet.」，只留「Categorizing and sanitizing」。
  - 400 `d_en`：從「Chapter Identity and Access Management (Domain 5) SUBDOMAINS: …」開始刪到結尾。
  - 166 中文選項 D：「來源歸屬：消毒證書。」改成「歸屬（Attribution）」。
- **1070**：在最後的問句前面補上英文「Based on the file modifications shown in the figure,」和中文「依下圖所示的檔案異動紀錄，」。

### 4. 解析和翻譯錯誤（中文寫入 `zh_fixes`，英文寫入 `en_fixes`）
**會讓答案變錯或講反的（最優先）**
- **631**：中文題幹和解析把 differential 翻成「增量備份」，要全部改成「差異備份」。這一題用增量備份來算，答案就不是 5 個檔案。新的中文解析：「週一晚上 9 點的完整備份會備份當時所有檔案（檔案 1–4）。差異備份會複製自上次『完整備份』以來變更過的所有檔案，因此週三晚上的備份包含：週二修改的檔案 1、2，週二新增的檔案 5，週三修改的檔案 3，以及週三新增的檔案 6，共 5 個檔案。（若為增量備份，週三只會複製檔案 3 與 6。）」
- **234**：中文解析把 Biba 規則講反了，寫成「低於」。新解析：「Biba 的 *-完整性屬性（*-Integrity Property）規定『不可向上寫入』（no write up）：主體不得修改完整性等級高於自己的客體。圖中 Sally（Secret）對 Top Secret 檔案的寫入請求被擋下，正是此規則。簡單完整性屬性是『不可向下讀取』；簡單安全性屬性與 *-安全性屬性屬於 Bell-LaPadula 機密性模型。註：題目沿用機密等級名稱代表 Biba 的完整性等級。」
- **1299**：解析描述的權限跟圖不一致。英文解析的第二句改成：「In the image, the owner can read and write example.txt while group and others can only read it; the owner can read, write, and execute index.html while group and others can only execute it.」新的中文解析：「Linux 檔案權限中的 r（讀取）、w（寫入）、x（執行）規定使用者被允許對檔案做什麼，屬於授權（Authorization）。以圖為例：example.txt 為 -rw-r--r--，擁有者可讀寫，群組與其他人只能讀取；index.html 為 -rwx--x--x，擁有者可讀、寫、執行，群組與其他人只能執行。識別是宣告身分、身分驗證是證明身分、可歸責性是追溯行為，都不是 rwx 所表示的內容。」選項 D 的「責任追查」改成「可歸責性」。
- **586**：英文解析「1000 TCP and UDP ports」改成「the 1,000 most common TCP ports (UDP is not scanned unless -sU is used)」。新的中文解析：「Nmap 在未指定參數時，預設只掃描最常見的 1,000 個 TCP 連接埠（不含 UDP，UDP 需另加 -sU）。圖中「Not shown: 977 closed ports」加上 23 個開放連接埠正好是 1,000 個，代表其餘約 64,535 個 TCP 連接埠完全沒有測試，所以經理擔心的是只掃描了有限數量的連接埠（D）。未測試 UDP（A）雖然也是事實，但原書答案著眼於整體連接埠覆蓋率；作業系統指紋辨識（C）不會增加掃描的連接埠數量；預設掃描本來就包含 1024 以上的連接埠（如圖中的 3306、5432、8180），因此 B 不成立。」
- **247**：「Ring」被翻成「環保」。選項改成「環 0／環 1／環 2／環 3」，對應原本的字母。新解析：「核心位於最內圈的環 0。概念上，環 1 存放其他作業系統元件，環 2 用於驅動程式與協定，使用者層級的程式與應用程式則在環 3 執行。環 0 至環 2 以特權模式執行，環 3 以使用者模式執行。要注意的是，許多現代作業系統並未完整實作此模型。」
- **749**：中文解析寫到一半就斷了。新解析：「這是緩衝區溢位的一種，稱為差一錯誤（off-by-one error）。第一行宣告了 10 個元素的陣列，索引為 0 到 9；第二行卻把值寫入 myarray[10]，也就是第 11 個元素（陣列索引從 0 開始），超出陣列邊界而造成溢位。」

**解析沒用到圖，讀者看不懂答案（改寫中文解析）**
- **313**：「圖中只有一台防火牆，但它有三個介面：A 接網際網路，B 接網頁伺服器所在的區段（等同 DMZ），另一個介面經路由器接內部網路。單一防火牆在其後方隔出兩個受保護區域（DMZ 與內部網路），在本書（Sybex）的分類中稱為雙層（two-tier）防火牆設計；單層只保護一個內部網路，三層則以多台防火牆串接形成多個區域。」
- **152**：「依圖中 NIST SP 800-88 流程：安全分類為『中』→『是否重複使用媒體？』是（出售後仍會被他人使用）→『是否離開組織控制？』是（作為剩餘物出售）→ 清除（Purge）→ 驗證（Validate）→ 文件記錄（Document）。若媒體不離開組織則只需 Clear；不再使用才需 Destroy。」
- **275**：「圖為零知識證明經典的『魔法門（洞穴）』範例：證明者從路徑 1 或 2 進入環形洞穴，驗證者在入口隨機要求她從某一側出來；只有知道開門密語的人每次都能照指示出現。重複多次後，驗證者確信對方知道秘密，卻從未得知秘密本身。分割知識（split knowledge）則是把秘密拆給多人保管，與此無關。」
- **909**：「圖中文件以 SDLC 各階段為骨架列出詳細的專案任務，加上彙整關鍵活動與里程碑的執行摘要，以及 SDLC 階段以外需另外追蹤的項目——這就是把專案工作逐層拆解成較小、可管理工作項目的工作分解結構（WBS）。圖中的甘特條只是標示各工作項目的先後順序與里程碑；本書所說的「專案計畫」是更大的文件，還需涵蓋資源、預算、人員與管理方式等內容，因此答案是 WBS 而非專案計畫。功能需求描述系統應具備的功能，不是任務清單；測試分析報告則是在開發後期用來報告測試結果。」
- **965**：「依表格，SOC 1 報告的內容是『與財務報導相關的內部控制』，而 Susan 需要的 SOC 2 涵蓋機密性、完整性、可用性、安全性與隱私等控制。因此她應指出：SOC 1 只涵蓋財務相關控制，無法回答她對資安控制的疑問（B）。SOC 1 並非公開資訊（公開的是 SOC 3）；『某一時間點』是 Type 1 與 Type 2 的差別，與 SOC 1/2 無關；三個月測試期間也不是 SOC 1 的限制。」
- **434**：「表格的列是機敏分級（Highly Sensitive、Confidential、Internal Use、Public），欄是不同的隔間／類別（Red、Blue、Green），每個「分級＋類別」組合都有對應標籤。這就是強制存取控制（MAC）使用的格狀（lattice）標籤模型：由系統比對主體的安全許可與物件的標籤來強制決定能否存取，而不是由擁有者決定。DAC 由物件擁有者自行授權；RBAC（角色型或規則型）依角色或全系統規則授權；TBAC 依任務授權，表格中都看不到這些元素。」
- **953**：「Nikto 輸出顯示：伺服器透過 ETag 洩漏 inode 資訊、缺少 X-Frame-Options（點擊劫持防護）與 X-XSS-Protection 標頭，而 Server 標頭顯示 Apache（Ubuntu），可知是 Linux 主機。ETag 洩漏 inode 只是低風險的資訊洩漏，並不能讓攻擊者直接存取檔案系統，因此選項 C 把它說成「關鍵弱點」既誇大又不正確，是報告中最不重要的陳述。點擊劫持與 XSS 防護缺失都是應修正的問題，知道伺服器作業系統也有助於後續測試。」
- **166**：「表單最下方的「驗證」欄位由第二人簽核，確認清除程序確實完成且結果正確，以避免資料殘留（data remanence）。這類表單能確保每個儲存媒體都經過檢查，並已確實清除（clear）、清洗（purge）或銷毀。它反而讓媒體可以安全地重複使用，也無法防止銷毀；歸屬（attribution）則是加密領域中用來證明檔案由誰建立或傳送的概念。」中文題幹改成：「NIST SP 800-88 媒體清除證明書範本（如圖所示）中的「驗證（Validation）」欄位，主要是為了協助防止什麼問題？」
- **212**：中文把 Secret 寫成「Secret（極機密）」，Confidential 寫成「Confidential（機密）」。新解析：「圖中 Sally 的讀取請求（帶 X 的箭頭）被拒絕。Biba 簡單完整性屬性（Simple Integrity Property）規定「不可向下讀」（no read down）：主體不得讀取完整性等級低於自身的物件。Sally 為 Secret（極機密），檔案為 Confidential（機密），等級較低，因此讀取被阻擋。」
- **1234**：中文解析裡有「■■」亂碼。新解析：「用戶端連線到服務時會送出兩樣東西：(1) 以服務密鑰加密的『用戶端對伺服器票證』（服務票證）；(2) 以用戶端/伺服器工作階段金鑰加密、含用戶端 ID 與時間戳記的新驗證碼（authenticator）。服務以自己的密鑰解開票證即可取得驗證所需的全部資料，不必再回頭詢問 KDC，因此答案為 C。」
- **417**：「本書的標準答案為 AES。實際上 Kerberos 不會在網路上傳送明文密碼：用戶端以 AES 等對稱加密保護登入請求，並以使用者密碼衍生的金鑰（密碼雜湊）處理認證資料。3DES 已淘汰；TLS/SSL 並非 Kerberos 認證流程使用的機制。」
- **1285**：「CISSP CBK 的事件回應流程依序為：偵測→回應→緩解→報告→復原→補救。圖中 X 位於『報告』之後、『補救』之前，因此缺少的是『復原（Recovery）』。其他標準可能使用不同名稱或略有差異的流程。」

**翻譯和用語（台灣用語）**
- 708 中文題幹：「Jaime 是技術支援分析師，被派去查看一位使用者的電腦，該電腦顯示如圖的錯誤訊息。這台電腦進入了什麼狀態？」
- 612 中文題目句：「【題目】Gary 在設計這項計畫時使用了此處所示的矩陣。這個矩陣最直接有助於落實哪一項資訊安全原則？」
- 914 選項 D：「它表示系統可能已遭入侵。」；914 解析的「妥協的常見指標」改成「常見的入侵指標（IoC）」；915 選項 D：「目錄索引預設為關閉，因此可能表示系統已遭入侵。」
- 445 解析：「需要離線重新導向」改成「需要重新導向至外部網站」。
- 256 選項 B、1018 選項 C：改成「感應卡（近接卡）」。
- 1043 選項 A：「人道門」改成「雙門互鎖通道（Mantrap）」。
- 710 選項：「Account（帳戶）」「Owner（擁有者）」「Balance（餘額）」，要對應圖上的英文標籤，解析裡的用詞也要一致。
- 773 選項 C：「法根檢查」改成「Fagan 檢查」。
- 389 選項 B：「行互動」改成「在線互動式（Line interactive）」。
- 770：「程式評估審查技術」改成「計畫評核術（PERT）」。
- 492 解析：「域管理員」改成「網域管理員」，「用戶」改成「使用者」。
- **全部附圖題**：「端口」改成「連接埠」，「互聯網」改成「網際網路」，「運動中的資料」改成「傳輸中的資料」，「反饋迴路」改成「回饋迴路」。

### 5. 重新建置
執行 `python scripts/update_all_stores.py`，同步產生 `questions.json` 和 `dist_static/`。

## 允許修改的檔案
- `content/official_bank_overrides.json`
- `content/official_bank_figure_text_fixes.json`
- `content/official_bank_figures.json`（只在必要時修改）
- `scripts/extract_figures.py`（裁切座標）
- `figures/*.png`
- 由 `scripts/update_all_stores.py` 產生的輸出（`questions.json`、`bank-manifest.json`、`review-data.json`、`content/static_release_report.json`、`content/official_bank_build_report.json`、`dist_static/` 底下的同名檔與 `dist_static/figures/`）
- 結果檔 `handoff/20261129-figure-fixes.result.md`

## 不可以做的事
- 不可以修改 `script.js`、`quiz-core.js`、`index.html`、`styles.css`、`tests/`。前端功能有另一項工作正在進行。
- 不可以修改任何題目的正確答案（`ans`／`key`）。
- 不可以刪除檔案；不可以 git commit、push、reset、checkout。
- 不可以手動修改 `questions.json` 或 `dist_static/`，一律透過建置腳本產生。
- 上面沒列到的題目不要動。拿不準的地方，寫進結果檔的「待確認」。

## 驗收條件
- [ ] `python scripts/update_all_stores.py --check` 結束碼為 0
- [ ] `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs tests/original-bank.test.cjs tests/reddit-bank.test.cjs` 全部通過
- [ ] `python -m unittest discover -s tests -p test_update_all_stores.py` 通過
- [ ] 打開 `figures/782.png`，是 CryptoLocker 勒索畫面
- [ ] 在 `questions.json` 中，所有附圖題的 `q`／`q_en` 都不含「原書圖示」「原書邏輯圖」「原書帳號開通」「原書圖表」「The book’s」「shown in the book」「原書所示」
- [ ] `questions.json` 所有附圖題的中文欄位都不含「環保」「端口」「■」，Q631 不含「增量備份」
- [ ] 所有題目的 `ans` 跟修改前完全相同（用腳本比對修改前、後的 `questions.json`）

## 完成後
寫 `handoff/20261129-figure-fixes.result.md`，內容包含：
- 每張重新裁切的圖，改了哪些座標
- 每個覆寫檔改了哪些題號
- 驗收指令的實際輸出
- 待確認的項目

## Claude 驗收（2026-11-29）：通過（剩 1 項）
- 執行者：Codex `gpt-6.2-astra`（推理強度 high）
- `update_all_stores.py --check`、`node --test`（29/29）、`test_update_all_stores` 全部通過。
- 1,750 題的 `ans` 跟修改前完全相同；這次改到 75 題，全部是附圖題。`script.js`、`quiz-core.js`、`index.html`、`styles.css`、`tests/` 的修改時間都早於 Codex 開始執行，代表 Codex 沒動到前端檔案。
- 所有附圖題都已不含禁詞（原書圖示、端口、環保、■ 等）。抽查 313、631、234、1299、247、174、329 的文字，都正確。
- 抽看 782、518、841、27 的圖：782 已換成 CryptoLocker 畫面；518 的 SIEM 標籤完整，也沒有混進下一題的文字；841 底部兩行標籤完整；27 的 (ISC)² 完整。`dist_static/figures` 已同步。
- 剩餘：Q389 題幹尾端還有圖上文字「ISP ISP connection 1 … Core switches」／「ISP 連接 1 核心交換器 心跳連接 ISP 連接 2」。這是規格漏列的，要另外清除。
- Q631 的解析最後一句改成「若改採增量方式…」，意思跟原本一樣，可以接受。
