"""Explicit one-time editorial revision; ordinary builds cannot create approvals."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.export_static_review import digest
from scripts.build_static_question_bank import NAMES

OUTLINE='https://www.isc2.org/certifications/cissp/cissp-certification-exam-outline'
ROE='https://csrc.nist.gov/glossary/term/rules_of_engagement'
ERASE='https://csrc.nist.gov/pubs/sp/800/88/r2/final'
REVISIONS={}


def add(ident,task,zh,en,options,answer,explanation,source=OUTLINE):
    domain=int(task.split('.')[0])
    q={'id':ident,'q':zh,'q_en':en,'domain':f'Domain {domain}: {NAMES[domain-1]}',
       'task_id':task,'ans':answer,'exp':explanation,'detailed_exp':explanation,
       'source_reference':source,'source_page':None,
       'revision_reason':'以獨立情境重寫，補明決策條件、唯一最佳答案與考綱定位。'}
    for key,(z,e,reason) in zip('abcd',options):
        q[key]=z; q[key+'_en']=e; q['opt_'+key+'_exp']=reason
    REVISIONS[str(ident)]=q


add(9,'1.6','公司要求員工簽署文件，確認可如何使用公司網路、禁止哪些個人用途，以及違規後果。最適合使用哪份文件？','Employees must sign a document defining permitted use of company networks, prohibited personal use, and consequences of violations. Which document best fits?',[
('可接受使用政策（AUP）','Acceptable use policy','直接規範使用者可接受與禁止的資源使用行為。'),
('事件回應程序','Incident response procedure','規範事件發生後的處理步驟，而非日常使用行為。'),
('系統組態基準','System configuration baseline','規範系統設定，不是員工的使用承諾。'),
('業務持續計畫','Business continuity plan','規範中斷期間持續營運，不是一般使用規範。')],'A','AUP 定義使用公司資源的行為界線。題幹已明確限定員工使用規範；組織治理的職責分工則可由其他政策定義。')
add(14,'1.9','組織使用安全訓練、機房門鎖與防火牆來落實安全政策。這三項措施依序屬於哪類控制？','An organization uses security training, server-room locks and firewalls to implement policy. How are these controls classified, respectively?',[
('技術、行政、實體','Technical, administrative, physical','訓練不是技術控制，防火牆也不是實體控制。'),
('行政、實體、技術','Administrative, physical, technical','依控制實施方式分類，分別對應人員程序、實體環境與技術機制。'),
('實體、技術、行政','Physical, technical, administrative','門鎖是實體機制，防火牆是技術機制。'),
('預防、偵測、矯正','Preventive, detective, corrective','這是控制目的的另一種分類，且門鎖並非主要作偵測。')],'B','控制的實施類型與目的應分開討論。行政、實體與技術控制都能支援管理階層要求落實的政策。')
add(17,'1.3','CISO 的重大風險報告經常被 IT 部門主管擋下。董事會希望保留 IT 協作，同時獲得獨立風險資訊，應優先採取何項治理安排？','The IT director routinely blocks material risk reports from the CISO. The board wants independent risk information while preserving collaboration with IT. Which governance change is best?',[
('將所有安全決策轉交外部稽核員','Delegate all security decisions to external auditors','稽核提供獨立評估，不承擔組織的安全決策責任。'),
('只由 IT 主管篩選後向董事會摘要','Require all reporting to be filtered by the IT director','這保留了造成問題的資訊阻擋。'),
('建立 CISO 向適當治理層級直接升級重大風險的管道','Establish a direct escalation channel from the CISO to the appropriate governance body','確保重大風險可被適當決策者得知，同時保留日常協作。'),
('改由安全工具供應商決定風險優先順序','Let the security vendor prioritize organizational risks','供應商無法取代組織的風險治理權責。')],'C','核心是獨立性、問責與有效風險升級。題目不要求每個組織都採取相同職稱或一律向 CEO 報告。')
add(26,'1.2','攻擊者只讀取未授權的薪資檔案，未改動內容且服務持續正常。此事件直接侵害哪項安全性質？','An attacker reads an unauthorized payroll file without changing its contents or disrupting service. Which security property is directly violated?',[
('可用性','Availability','服務未中斷，不是本情境直接描述的損害。'),('機密性','Confidentiality','資訊被未授權主體取得，直接侵犯機密性。'),('完整性','Integrity','題幹明確說明內容未被修改。'),('不可否認性','Nonrepudiation','題幹沒有交易否認或來源證明的爭議。')],'B','應依實際行為判斷影響，不能假設每個攻擊都同時破壞所有安全性質。')
add(49,'1.9','某風險低於核准的風險胃納，無強制控制要求；唯一可行的額外控制成本高於預期效益。風險擁有者應如何處理？','A risk is within the approved risk appetite, no mandatory control applies, and the only feasible additional control costs more than its expected benefit. What should the risk owner do?',[
('直接刪除風險紀錄','Delete the risk record','接受風險仍需保留決策與監控紀錄。'),('聲明風險已消失','Declare that the risk no longer exists','不實施額外控制不代表消除風險。'),('將接受決策全權交給工具管理員','Delegate acceptance entirely to the tool administrator','應由有權限的風險擁有者負責。'),('正式記錄接受決策並持續監控','Document risk acceptance and continue monitoring','符合已限定的成本效益、風險胃納與責任條件。')],'D','接受風險是有權責者的明確決策；條件變動、強制要求或超出胃納時，必須重新評估。')
add(53,'6.2','滲透測試團隊認為驗證弱點需要修改正式資料庫中的一筆紀錄，但目前 ROE 明確禁止寫入。下一步最適當的行動是？','A penetration testing team wants to modify a production database record to validate a vulnerability, but the agreed rules of engagement prohibit writes. What should the team do next?',[
('先執行，再於報告補上理由','Proceed and justify the action in the report','事後說明不能取代事前授權。'),('改用另一帳號執行以避免限制','Use a different account to avoid the restriction','更換帳號不會改變授權範圍。'),('停止該步驟並取得正式範圍變更核准','Pause that action and obtain formal authorization for a scope change','ROE 決定允許的活動與限制，應先核准再執行。'),('把弱點直接標為不存在','Mark the vulnerability as nonexistent','無法執行某測試不代表弱點不存在。')],'C','測試可否遠端、寫入或利用弱點，取決於明確授權與 ROE，不能用一律允許或一律禁止的通則取代。',ROE)
add(1170,'3.6','兩個據點已安全持有共享金鑰，現在需要保護大量資料傳輸。相較於直接用非對稱演算法處理全部資料，使用現代對稱式加密的主要優點是？','Two sites already share a securely established secret key and need to protect bulk data in transit. What is the main advantage of modern symmetric encryption over using asymmetric algorithms directly for all data?',[
('可免除所有金鑰管理','It eliminates all key management','共享金鑰仍須保護、輪替與撤銷。'),('通常能以較低運算成本處理大量資料','It generally processes bulk data with lower computational cost','這是混合密碼系統選用對稱加密保護資料的主要原因。'),('天然提供第三方可驗證的不可否認性','It inherently provides third-party-verifiable nonrepudiation','雙方共享秘密通常不能區分由哪一方產生訊息。'),('任何模式都自動防止資料竄改','Every mode automatically prevents tampering','完整性取決於選用的認證加密或其他完整性機制。')],'B','比較效率時需考慮演算法、硬體與用途；不應宣稱固定快 1,000 倍，也不能把有限安全性當作所有對稱加密的固有弱點。')
add(1839,'2.4','公司汰換 SED SSD，已確認敏感資料全程加密、金鑰可安全清除且所有復原副本可處理。若需可重用媒體並達到 Purge 目標，最合適的作法是？','An organization retires SED SSDs. It has verified continuous encryption of sensitive data, reliable key sanitization and handling of all recovery copies. Which approach best supports media reuse and a purge objective?',[
('對 SSD 消磁','Degauss the SSD','消磁不適用於快閃記憶體的資料抹除。'),('只刪除檔案系統分割表','Delete only the partition table','刪除索引不會清除底層資料。'),('只移除使用者登入密碼','Remove only the user login password','登入密碼不一定是媒體加密金鑰，資料仍可能可解密。'),('依核准方法執行加密抹除並驗證結果','Perform cryptographic erase using an approved method and validate the result','適用性、金鑰副本與結果驗證均須確認，不能只依 SED 標籤判斷。')],'D','依目前媒體清理指引與組織核准程序評估加密抹除。若無法確保前提或驗證結果，需選其他符合風險要求的清理方法。',ERASE)
add(1852,'6.2','稽核員要確認正式防火牆規則與核准政策一致。只有一天可用，哪項程序最直接提供此控制設計的證據？','An auditor has one day to determine whether production firewall rules align with approved policy. Which procedure most directly supplies evidence about the control design?',[
('以外部掃描代替檢查核准規則','Use an external scan instead of reviewing approved rules','掃描反映某時点可觀察的暴露面，不能直接證明所有規則都有授權。'),('抽取正式規則，對照核准用途、來源目的與變更紀錄','Sample production rules against approved purposes, sources, destinations and change records','直接比較實際規則與授權政策，最符合本次稽核目標。'),('只比較供應商預設設定','Compare only vendor default settings','預設設定不能代表組織核准的業務需求。'),('以近一年沒有事件作為合規證據','Use the absence of incidents in the past year as proof of compliance','沒有觀察到事件不代表規則設計合規。')],'B','先取得與稽核目標直接相關的證據，再視需要以測試補充實際運作有效性。')

# New scenario items cover underrepresented tasks with independent stems.
SCENARIOS = [
('2.1','新資料集可能含敏感個資，團隊對等級意見不一致。誰應依分類政策作出業務分類決定？','A new dataset may contain sensitive personal data. Who should make the business classification decision under policy?', [('資料擁有者','Data owner','擁有者理解業務價值並承擔分類責任。'),('儲存設備供應商','Storage vendor','供應商不負責組織的業務分類決定。'),('備份排程操作員','Backup scheduler','操作員依要求執行，不能取代擁有者。'),('外部攻擊模擬人員','External attack simulation tester','測試角色不具有資料所有权。')], 'A','分類應依價值、敏感性與影響由適當擁有者決定；保管者負責落實保護。'),
('2.4','資料已到保存期限，但法務通知該資料與進行中的訴訟有關。資料管理員首先應怎麼做？','Data has reached its retention deadline, but legal counsel identifies an active litigation hold. What should the custodian do first?', [('依原排程刪除','Delete on the original schedule','保存例外需先處理，不能直接套用一般排程。'),('暫停該資料刪除並依保全要求保存','Suspend deletion and preserve the affected data under the hold','訴訟保全限制受影響資料的例行刪除。'),('把保存期限永久改為無限','Set all retention periods to indefinite','應處理特定範圍與解除條件，不是永久保留所有資料。'),('只留下檔案名稱','Keep only file names','無法保留所需證據內容。')], 'B','資料生命周期需處理法務保全等例外，並記錄範圍、權責與解除條件。'),
('2.6','員工可從雲端文件平台下載機密檔案。公司希望依資料分類阻止未授權外傳，最直接的控制是？','Employees can download confidential files from a cloud document service. Which control most directly enforces classification-based restrictions on unauthorized transfer?', [('提高郵件保存期限','Increase email retention','保存期限不直接阻止外傳。'),('增加平台運算容量','Increase service capacity','容量不是資料外傳控制。'),('依分類與情境套用 DLP 政策','Apply DLP policies based on classification and context','DLP 可識別資料並對傳输或使用施加政策。'),('縮短內部 DNS TTL','Reduce internal DNS TTL','DNS 快取期限不直接限制資料外傳。')], 'C','DLP 應配合分類、授權、例外處理與監控；部署前也需評估誤判。'),
('2.5','關鍵系統已停止原廠安全更新，但立即替換會中斷業務。應採取哪個最完整的處理方式？','A critical system no longer receives vendor security updates and immediate replacement would disrupt operations. Which response is most complete?', [('繼續使用並視為無風險','Continue and treat it as risk-free','停止支援會影響風險，不可忽略。'),('只更新資產名稱','Rename the asset in the inventory','命名不會降低技術風險。'),('僅購買更多備品','Purchase only spare hardware','備品不能修復停止更新的軟體風險。'),('評估風險、採補償措施並核准有期限的遷移計畫','Assess risk, implement compensating controls and approve a time-bound migration','結合業務需求、責任與退出計畫。')], 'D','EOL/EOS 管理應建立可追蹤的風險處置與退役時程。'),
('6.1','內部團隊將稽核自己設計的存取控制流程。最需要額外安排哪項措施？','An internal team will audit the access-control process it designed. What additional arrangement is most important?', [('獨立且具能力的評估人員','Independent and competent assessors','降低自我審查偏差，增加評估可信度。'),('增加流程設計者的簽名次數','Require more signatures from the designers','更多自我簽署不能解決獨立性。'),('縮短稽核報告','Shorten the audit report','篇幅不處理利益衝突。'),('取消抽樣以免發現例外','Remove sampling to avoid exceptions','會降低評估有效性。')], 'A','稽核策略應考慮能力、獨立性、範圍與證據。'),
('6.2','弱點掃描報告指出服務可能有高風險漏洞，但版本資訊可能過期。下一步最合理的是？','A scan reports a possible high-risk vulnerability, but its version evidence may be stale. What is the most reasonable next step?', [('立即宣告系統已遭入侵','Declare a confirmed compromise','弱點偵測不能直接證明入侵。'),('在授權範圍內驗證發現與受影響組態','Validate the finding and affected configuration within authorization','確認真實性後才能合理排序與修復。'),('刪除所有掃描結果','Delete all scan results','丟棄有效線索會妨礙風險管理。'),('只依報告頁數分配資源','Allocate resources by report length','頁數不是風險證據。')], 'B','掃描發現需驗證，並結合可利用性、資產重要性與暴露面排序。'),
('6.3','管理層想知道事件回應是否變快。哪個指標最直接回答這個問題？','Management wants to know whether incident response is becoming faster. Which metric most directly answers this question?', [('安全工具採購金額','Security tool spending','支出不等於回應速度。'),('訓練海報張數','Number of training posters','活動數不直接反映事件回應時間。'),('依相同事件類型比較偵測至控制的時間趨勢','Compare detection-to-containment time trends for comparable incidents','控制事件類型差異後，較能評估回應時效。'),('網頁瀏覽人次','Page views','與回應時效無直接關聯。')], 'C','指標必須對應評估目標，並維持事件定義、期間與分類的一致性。'),
('6.4','稽核報告發現離職帳號未停用。什麼紀錄最能支持後續改善可追蹤？','An audit finds active accounts for terminated employees. Which record best supports accountable follow-up?', [('只記錄發現日期','Record only the discovery date','缺少責任與完成條件。'),('只附風險顏色','Attach only a risk color','顏色不提供可執行的追蹤。'),('只記錄工具名稱','Record only the tool name','工具不是處置責任。'),('記錄負責人、期限、風險與驗證改善的證據','Record owner, deadline, risk and evidence validating remediation','將發現連到可驗證的處置。')], 'D','評估結果應支援修復、風險接受與追蹤驗證，而不是僅產生報告。'),
('7.6','勒索軟體正在加密多部主機。已確認事件並授權回應，優先動作應為何？','Ransomware is actively encrypting multiple hosts. The incident is confirmed and response is authorized. What is the priority?', [('依計畫隔離受影響主機以限制擴散','Isolate affected hosts under the response plan to limit spread','先控制正在持續的損害，同時保留可行的證據。'),('先完成年度稽核報告','Finish the annual audit first','不能優先於進行中的事件控制。'),('立即恢復所有連線','Immediately restore all connectivity','可能擴大事件。'),('只修改事件標題','Change only the incident title','不會控制損害。')], 'A','採取授權且與風險相稱的控制措施，並記錄動作以支援復原及調查。'),
('7.11','業務最多能接受四小時無法提供服務，且最多容忍十五分鐘交易資料遺失。應如何設定復原目標？','The business tolerates up to four hours of service outage and fifteen minutes of lost transactions. Which objectives fit?', [('RTO 十五分鐘，RPO 四小時','RTO fifteen minutes, RPO four hours','混淆服務恢復時間與資料復原時間點。'),('RTO 不超過四小時，RPO 不超過十五分鐘','RTO no more than four hours, RPO no more than fifteen minutes','分別對應服務中斷與可容忍資料遺失。'),('RTO 與 RPO 都四小時','Both RTO and RPO four hours','不符合資料遺失要求。'),('RTO 與 RPO 只需由備份工具決定','Let the backup tool alone determine both','目標必須由業務需求推導。')], 'B','RTO 是恢復服務的時間目標，RPO 是可接受資料遺失所對應的時間點。實作能力必須經測試驗證。'),
('7.1','調查員取得一顆可能涉及事件的硬碟。哪個動作最能維持後續證據處理的可追溯性？','An investigator receives a disk relevant to an incident. Which action best preserves traceability of evidence handling?', [('只拍攝硬碟品牌','Photograph only the brand','不足以追蹤移轉與處理。'),('允許任何人取走且不記錄','Allow unrecorded removal','破壞可追溯性。'),('記錄取得、保管、移交的人員時間與目的','Document collection, custody and transfers with people, times and purposes','建立可稽核的保管鏈。'),('只記錄最後一位持有人','Record only the final custodian','無法說明中間處理過程。')], 'C','證據保管鏈追蹤誰在何時以何目的處理證據；完整性雜湊是補充，不能取代保管紀錄。'),
('7.12','組織希望驗證團隊理解 DRP 角色與決策流程，但本次不得中斷正式服務。哪種演練最符合？','An organization wants to validate understanding of DRP roles and decisions without disrupting production during this exercise. Which exercise best fits?', [('直接切斷正式機房電力','Cut power to the production facility','違反不中斷的限制。'),('無計畫刪除正式資料','Delete production data without a plan','不符合受控演練要求。'),('直接停用所有網路','Disable all networking','會造成不允許的中斷。'),('以情境引導進行桌上演練','Conduct a scenario-driven tabletop exercise','可檢查流程與角色理解，且不要求實際切換系統。')], 'D','桌上演練適合檢查程序與決策；無法單獨證明實際復原容量或達成 RTO。'),
('8.1','開發團隊在設計階段識別信任邊界、資料流與濫用情境，主要正在進行哪項活動？','A development team identifies trust boundaries, data flows and misuse scenarios during design. What activity is it performing?', [('威脅建模','Threat modeling','在設計階段系統性辨識威脅與適當緩解措施。'),('正式系統除役','Production decommissioning','除役不符合設計階段的活動。'),('薪資稽核','Payroll audit','與此開發安全活動無關。'),('容量採購','Capacity procurement','容量不是辨識信任邊界的主要目的。')], 'A','威脅建模應在設計變更時更新，並轉換為安全需求與驗證活動。'),
('8.3','CI 管線加入大量第三方套件。團隊想找出已知有漏洞的依賴及其版本，最直接應使用什麼？','A CI pipeline imports many third-party packages. Which technique most directly identifies dependencies with known vulnerabilities and their versions?', [('只檢查程式碼排版','Check only code formatting','排版檢查不比對套件漏洞。'),('軟體組成分析（SCA）與相依清單','Software composition analysis and dependency inventory','比對相依元件與版本，支援漏洞及供應鏈管理。'),('只量測 CPU 溫度','Measure only CPU temperature','不能識別第三方元件漏洞。'),('只做畫面美術驗收','Perform only visual design acceptance','UI 驗收無法取代元件安全評估。')], 'B','元件清單與 SCA 支援可見性，但仍需風險排序、修補及驗證，不代表自動消除所有漏洞。'),
('8.5','程式把使用者輸入直接串接進 SQL 字串。下列何者最直接處理此弱點的成因？','An application concatenates user input into SQL strings. Which change most directly addresses the cause?', [('增加網頁字型大小','Increase the webpage font size','與查詢安全無關。'),('只隐藏資料庫錯誤訊息','Hide only database error messages','可減少資訊揭露，不能修正查詢結構被注入。'),('改用參數化查詢並限制資料庫帳號權限','Use parameterized queries and restrict database account privileges','分離資料與查詢語法，並限制成功攻擊的影響。'),('只延長工作階段期限','Extend only the session lifetime','不處理 SQL 注入成因。')], 'C','參數化查詢處理程式碼與資料混合的成因；最小權限降低影響，兩者功能不同。'),
('8.2','部署前測試通過，但新版把機密資訊写入日誌。最適合增加哪項措施以防再發？','A release passes existing tests but logs confidential information. What should be added to reduce recurrence?', [('只刪除版本標籤','Delete only the version tag','不處理缺漏的安全驗證。'),('取消所有日誌','Disable all logging','會損害可觀察性且不處理安全設計要求。'),('只增加 UI 測試截圖','Add only UI screenshots','不檢查日誌內容。'),('加入敏感資料日誌規則的程式碼審查與自動測試','Add code review and automated tests for sensitive-data logging rules','把安全要求納入可重複驗證的開發流程。')], 'D','安全控制需納入開發生命週期的驗證，不能以一般功能測試取代。'),
('1.11','供應商提供更新套件，組織擔心套件在配送過程被竄改。部署前最直接應檢查什麼？','A vendor delivers an update package and the organization is concerned about tampering in delivery. What should it verify before deployment?', [('從可信管道取得的簽章與完整性資訊','Signatures and integrity information obtained through a trusted channel','驗證套件來源與內容是否符合可信發行。'),('安裝檔圖示顏色','The installer icon color','外觀不能證明來源完整性。'),('只看檔案大小','Only the file size','大小相同不代表內容相同。'),('只確認供應商有行銷網站','Only that the vendor has a marketing website','不能驗證這份更新套件。')], 'A','供應鏈風險控制應驗證可信來源、簽章及變更流程；有效簽章也不代表軟體絕無漏洞。'),
('3.1','公司把資料處理交給雲端服務商。哪項原則最適合用來釐清雙方安全義務？','An organization moves data processing to a cloud provider. Which principle best clarifies the parties\' security obligations?', [('服務商承擔所有客戶設定責任','The provider assumes all customer configuration responsibilities','責任取決於服務模式與約定，不能一概外包。'),('依服務模式定義共同責任','Define shared responsibilities according to the service model','清楚界定控制與責任，避免缺口。'),('只由資料中心位置決定義務','Determine obligations only by data-center location','位置不是全部責任的決定因素。'),('讓使用者自行猜測責任','Let users infer the responsibilities','缺乏治理與問責。')], 'B','共同責任需明確列出雙方負責的控制、驗證及合約安排。'),
('4.3','管理員需跨不可信網路管理伺服器，且禁止傳送明文憑證。哪種協定最適當？','An administrator must manage servers across an untrusted network without sending cleartext credentials. Which protocol fits best?', [('Telnet','Telnet','傳統 Telnet 不提供所需的加密通道。'),('未加密 FTP','Unencrypted FTP','不適合安全遠端殼層管理。'),('SSH','SSH','提供加密且可驗證端點的遠端管理通道。'),('TFTP','TFTP','不提供此遠端管理所需的認證與加密。')], 'C','SSH 適用於安全遠端管理，仍需驗證主機金鑰並使用適當認證。'),
('5.5','員工由財務轉調客服，原財務權限仍保留。最直接應強化哪個流程？','An employee transfers from finance to customer support but retains finance privileges. Which process most directly needs improvement?', [('網站配色審核','Website color review','與權限生命週期無關。'),('CPU 容量監控','CPU capacity monitoring','不會調整授權。'),('延長密碼有效期','Extend password validity','不會移除原職務權限。'),('職務異動時重新核准並移除不再需要的權限','Reauthorize access and remove obsolete privileges on role changes','控制權限累積，符合最小權限。')], 'D','轉調與離職都是身分生命週期事件，應觸發存取調整並保留核准紀錄。'),
]

# Replace unrelated distractors with plausible controls that address a different objective.
DISTRACTORS = {
  1902: {0:('延長平台稽核日誌保存','Extend platform audit-log retention','有助追蹤，不會直接阻止外傳。'),1:('對所有登入啟用 MFA','Require MFA for all sign-ins','強化認證，但已登入者仍可能外傳。'),3:('加密平台靜態資料','Encrypt platform data at rest','保護儲存，不限制授權下載後的外傳。')},
  1903: {0:('僅提高弱點掃描頻率','Only increase vulnerability scanning frequency','可提高可見性，不能取代風險處置與遷移。'),1:('僅要求供應商出具停止支援證明','Only obtain the vendor end-of-support notice','屬資產證據，不是完整風險處置。')},
  1904: {1:('由流程設計者擴大抽樣','Have the designers expand sampling','擴大樣本仍存在自我審查偏差。'),2:('要求流程擁有者確認範圍','Ask the process owner to confirm scope','範圍確認必要，但不能取代獨立評估。'),3:('由設計者增加稽核證據','Have designers collect more audit evidence','增加證據不解決評估者的獨立性。')},
  1905: {2:('未驗證即關閉發現為誤判','Close the finding as a false positive without validation','資訊過期不代表可直接排除漏洞。'),3:('僅依掃描器嚴重度安排修補','Schedule remediation using scanner severity alone','未處理偵測可靠性與實際受影響組態。')},
  1906: {0:('每月偵測到的事件數','Monthly detected incident count','事件數不直接衡量回應速度。'),1:('完成事件回應訓練的員工比例','Percentage completing response training','訓練覆蓋率不等於實際控制時間。'),3:('修復弱點的平均時間','Mean time to remediate vulnerabilities','弱點修復與事件偵測至控制是不同流程。')},
  1908: {1:('先完成根因分析報告','Complete the root-cause report first','分析重要，但不應延誤正在發生損害的控制。'),2:('立即從備份還原但保持受感染網段互通','Restore backups while leaving infected segments connected','未控制感染來源可能再次受害。'),3:('先重建所有受害主機再蒐集證據','Rebuild all affected hosts before collecting evidence','重建不一定阻止傳播，也可能破壞證據。')},
  1910: {0:('僅記錄磁碟的完整性雜湊','Record only the disk integrity hash','驗證內容完整性，無法取代保管移轉歷程。'),1:('只使用防寫設備製作映像','Only create an image using a write blocker','避免修改來源，但仍需保管紀錄。')},
  1911: {0:('執行正式服務全面中斷切換測試','Conduct a full-interruption production failover test','違反本次不中斷的限制。'),1:('僅由各部門獨立填寫檢查表','Have departments complete independent checklists only','能確認文件，不如共同情境演練驗證跨部門決策。'),2:('僅在測試環境量測備份還原速度','Only measure backup restore speed in a test environment','驗證技術速度而非團隊角色與決策。')},
  1912: {1:('動態應用程式安全測試（DAST）','Dynamic application security testing','測試運行中的應用，不是設計階段模型分析。'),2:('軟體組成分析（SCA）','Software composition analysis','重點為相依元件而非系統信任邊界。'),3:('原始碼靜態分析（SAST）','Static application security testing','分析程式碼，而題目描述架構威脅分析。')},
  1913: {0:('僅執行第一方原始碼 SAST','Run SAST on first-party source only','不直接提供完整第三方元件與已知漏洞比對。'),2:('執行外部網路弱點掃描','Perform external network vulnerability scanning','不直接枚舉 CI 中所有第三方套件版本。'),3:('執行使用者驗收測試','Perform user acceptance testing','功能驗收不能取代元件漏洞辨識。')},
  1914: {0:('僅部署 WAF 的 SQL 注入規則','Deploy only WAF SQL injection rules','外部防護不能取代修正查詢建構成因。'),3:('僅加密資料庫連線','Only encrypt database connections','保護傳輸，不分離查詢語法與輸入。')},
  1915: {0:('僅縮短日誌保存期限','Only shorten log retention','減少存留時間，不能防止敏感資料被寫入。'),2:('僅加密日誌儲存區','Only encrypt log storage','保護靜態資料，不修正不當記錄。')},
  1916: {1:('確認供應商具有安全管理認證','Check the vendor security management certification','組織認證無法證明此套件未被竄改。'),2:('僅核對更新版本號','Only compare the update version number','版本標籤不能驗證內容完整性。'),3:('僅執行更新的功能測試','Only perform functional testing of the update','功能正常不能證明來源與完整性。')},
  1917: {3:('僅以服務可用性 SLA 劃分所有義務','Use the availability SLA alone to assign all obligations','可用性承諾不涵蓋所有安全責任。')},
  1919: {0:('增加身分驗證因素','Add authentication factors','強化身分確認，不會撤除過期授權。'),1:('縮短登入工作階段','Shorten login sessions','縮短連線時間，不調整職務權限。'),2:('強制異動員工重設密碼','Force transferring employees to reset passwords','憑證更新不會移除原有授權。')},
}
for offset,args in enumerate(SCENARIOS,1900):
    args=list(args)
    if offset == 1913: args[0]='8.2'
    for index,choice in DISTRACTORS.get(offset,{}).items(): args[3][index]=choice
    add(offset,*args)
for question in REVISIONS.values():
    for key,value in question.items():
        if isinstance(value,str):
            for old,new in [('所有权','所有權'),('时点','時點'),('隐藏','隱藏'),('写入','寫入'),('傳输','傳輸')]: value=value.replace(old,new)
            question[key]=value

def main():
    for name in ['editorial_revisions.json','editorial_reviews.json']:
        if (ROOT/'content'/name).exists(): raise SystemExit('Editorial release already exists. Edit content and explicitly re-review changed records.')
    reviews={key:{'content_hash':digest(q),'reviewed_at':'2026-09-11','reviewer_type':'agent_editorial','source':q['source_reference']} for key,q in REVISIONS.items()}
    for name,data in [('editorial_revisions.json',REVISIONS),('editorial_reviews.json',reviews)]:
        (ROOT/'content'/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'Created {len(REVISIONS)} reviewed revisions.')

if __name__=='__main__':main()
