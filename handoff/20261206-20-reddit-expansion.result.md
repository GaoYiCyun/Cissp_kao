# 20 Reddit 討論啟發題庫擴充結果報告（50 → 150 題）

## 摘要
- 執行日期：`2026-12-06`
- 題庫總數：`150` 題（保留既有第 1～5 批 50 題不動，新增第 6～15 批共 `100` 題，題號 `2026151`–`2026250`）
- 新增 r/cissp 討論來源：`33` 筆（皆為 2025–2026 實查貼文，經 Google grounding 轉址解析、Reddit 官方 oEmbed 驗證標題與標準網址，並核對發佈日期單調一致；單一討論最多啟發 `5` 題，符合 ≤ 6 上限）
- 新增正式答案依據來源：`41` 筆（全數實際開啟驗證 HTTP 200 OK 並核對引用章節編號）
- 情境題比例：`100 / 100`（純定義背誦題 `0` 題，符合 ≤ 10 上限）
- 正確選項中文明顯最長題數（`answer_length_cue`）：新 100 題僅 `2` 題（`2026193, 2026196`），遠低於 ≤ 15 上限

## 一、驗收命令與實際輸出

### 1. `python scripts/build_reddit_bank.py`
```text
reddit-2026 built: 150 questions, domains {'1': 24, '2': 15, '3': 20, '4': 20, '5': 19, '6': 18, '7': 19, '8': 15}
```

### 2. `python scripts/update_all_stores.py`
```text
original-2026 built: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
reddit-2026 built: 150 questions, domains {'1': 24, '2': 15, '3': 20, '4': 20, '5': 19, '6': 18, '7': 19, '8': 15}
Saved 1750 questions, excluded 0; manifest 1884a60c582f5b8a
Domains: {'1': 248, '2': 191, '3': 232, '4': 221, '5': 231, '6': 199, '7': 236, '8': 192} Status: {'approved': 1750, 'provisional': 0}
Classic: Saved 1319 questions; manifest 7d069f2e39159953
```

### 3. `python scripts/update_all_stores.py --check`（結束碼 0）
```text
original-2026 checked: 50 questions, domains {'1': 8, '2': 5, '3': 7, '4': 7, '5': 6, '6': 6, '7': 6, '8': 5}
reddit-2026 checked: 150 questions, domains {'1': 24, '2': 15, '3': 20, '4': 20, '5': 19, '6': 18, '7': 19, '8': 15}
All output files match. (Check mode passed)
```

### 4. `python -m unittest tests.test_reddit_bank tests.test_original_bank tests.test_update_all_stores tests.test_precision_review`
```text
...........................
----------------------------------------------------------------------
Ran 27 tests in 2.773s

OK
```

### 5. `node --test tests/quiz-core.test.cjs tests/scenario-sets.test.cjs tests/original-bank.test.cjs tests/reddit-bank.test.cjs`
```text
tests 36 / pass 36 / fail 0 (duration_ms 216.6326)
```

## 二、統計分布檢核

### 1. Domain 分布
| Domain | 原有 50 題 | 新增 100 題 | 合併後 150 題 | 規格配額 |
|---|---:|---:|---:|---:|
| Domain 1 | 8 | 16 | 24 | 24 |
| Domain 2 | 5 | 10 | 15 | 15 |
| Domain 3 | 7 | 13 | 20 | 20 |
| Domain 4 | 7 | 13 | 20 | 20 |
| Domain 5 | 6 | 13 | 19 | 19 |
| Domain 6 | 6 | 12 | 18 | 18 |
| Domain 7 | 6 | 13 | 19 | 19 |
| Domain 8 | 5 | 10 | 15 | 15 |
| **合計** | **50** | **100** | **150** | **150** |

### 2. 答案位置分布
| 答案字母 | 新增 100 題（規定 22–28） | 全題庫 150 題 |
|---|---:|---:|
| A | 25 | 37 |
| B | 25 | 38 |
| C | 25 | 37 |
| D | 25 | 38 |

### 3. `item_type` 分布
- 新增 100 題共使用 `16` 種（規定 ≥ 12），單一類型最高 `13` 題（規定 ≤ 18）。
- 第 3～15 批共 130 題 additions 使用 `16` 種（規定 ≥ 10），單一類型最高 `14` 題（規定 ≤ 26）；前 20 題 `legacy_unclassified` 維持 `20` 題。

| `item_type` | 新增 100 題（2026151–2026250） | 全部 additions 130 題（2026121–2026250） |
|---|---:|---:|
| `control_selection` | 13 | 14 |
| `architecture_review` | 10 | 12 |
| `process_sequence` | 10 | 14 |
| `failure_diagnosis` | 8 | 11 |
| `risk_tradeoff` | 8 | 12 |
| `assurance_limits` | 7 | 9 |
| `evidence_evaluation` | 7 | 9 |
| `role_assignment` | 6 | 8 |
| `rule_interpretation` | 6 | 7 |
| `constraint_analysis` | 5 | 6 |
| `change_readiness` | 4 | 5 |
| `model_application` | 4 | 5 |
| `test_design` | 4 | 7 |
| `code_review` | 3 | 4 |
| `metric_interpretation` | 3 | 4 |
| `calculation` | 2 | 3 |

### 4. 正確選項長度檢核（`answer_length_cue`）
- 新增 100 題中，正確選項中文字符數大於其他三個選項的題數：**2 題**（上限 15 題）：`2026193, 2026196`。
- 全題庫 150 題 `review-data-reddit-2026.json` 之 `issue_counts`：`{'answer_length_cue': 11}`。

## 三、新增 Reddit r/cissp 討論清單（共 33 筆）

| Key | 貼文日期 | Kind | 標題 | URL | 啟發題號（題數） |
|---|---|---|---|---|---|
| `governance_gap` | 2026-03-19 | `learning_method` | Governance was the part of CISSP I kept getting wrong (for a stupid reason) | https://www.reddit.com/r/cissp/comments/1rxprtc/governance_was_the_part_of_cissp_i_kept_getting/ | 2026153, 2026157, 2026161, 2026186, 2026233 (5) |
| `rmf_bia` | 2026-01-19 | `concept_ambiguity` | is working on business impact assessment to ensure compliance with legislation consider a Categorize phase in the risk management framework? | https://www.reddit.com/r/cissp/comments/1qh3g4g/is_working_on_business_impact_assessment_to/ | 2026154 (1) |
| `residual_risk` | 2025-03-19 | `question_debate` | So question is about residual risk, per official CISSP textbook: "No matter how much time, money, or resources are invested, there will be always be certain amount or risk that cannot be mitigated". How then correct answer is "Mitigation"? | https://www.reddit.com/r/cissp/comments/1jf53kk/so_question_is_about_residual_risk_per_official/ | 2026162, 2026163 (2) |
| `ethics_canons` | 2025-03-21 | `question_debate` | ISC2 Code of Ethics - looking for clarification to question | https://www.reddit.com/r/cissp/comments/1jg4jxk/isc2_code_of_ethics_looking_for_clarification_to/ | 2026151 (1) |
| `ethics_draft` | 2025-04-24 | `concept_ambiguity` | Draft of proposed new Professional Code of Ethics open for comment | https://www.reddit.com/r/cissp/comments/1k6f1sc/draft_of_proposed_new_professional_code_of_ethics/ | 2026152 (1) |
| `scrm_awareness` | 2025-07-03 | `learning_method` | Studying Threat Modeling, SCRM and Security Awareness | https://www.reddit.com/r/cissp/comments/1lqoz5a/studying_threat_modeling_scrm_and_security/ | 2026165, 2026166, 2026168, 2026245 (4) |
| `tlam_confusion` | 2026-04-28 | `question_debate` | Confused about thinking like a manager | https://www.reddit.com/r/cissp/comments/1sxx07g/confused_about_thinking_like_a_manager/ | 2026164, 2026220, 2026225 (3) |
| `manager_tech` | 2026-02-18 | `concept_ambiguity` | Thinking Like a Manager/Technician | https://www.reddit.com/r/cissp/comments/1r875ou/thinking_like_a_managertechnician/ | 2026156, 2026209 (2) |
| `data_roles` | 2025-11-06 | `concept_ambiguity` | what is the easiest way to differentiate between Data Owner, controller, steward, custodian & processor for the exam | https://www.reddit.com/r/cissp/comments/1oq6wml/what_is_the_easiest_way_to_differentiate_between/ | 2026159, 2026169, 2026176 (3) |
| `gdpr_rules` | 2026-02-22 | `question_debate` | Question About GDPR Rules on QE | https://www.reddit.com/r/cissp/comments/1rba8gl/question_about_gdpr_rules_on_qe/ | 2026155, 2026170 (2) |
| `pseudo_anon` | 2025-12-12 | `exam_experience` | Where I Failed - Pseudonymization vs. Anonymization | https://www.reddit.com/r/cissp/comments/1pkxmbc/where_i_failed_pseudonymization_vs_anonymization/ | 2026160, 2026171, 2026172, 2026175 (4) |
| `controller_proc` | 2026-02-11 | `concept_ambiguity` | Data Processor/Controller | https://www.reddit.com/r/cissp/comments/1r1slgq/data_processorcontroller/ | 2026173, 2026174 (2) |
| `sec_models` | 2025-03-18 | `learning_method` | Security model study aid | https://www.reddit.com/r/cissp/comments/1jdsa1i/security_model_study_aid/ | 2026177, 2026178, 2026179 (3) |
| `cert_sig` | 2025-03-20 | `concept_ambiguity` | Digital certificate v Digital signature | https://www.reddit.com/r/cissp/comments/1jfyrcn/digital_certificate_v_digital_signature/ | 2026180, 2026181, 2026182, 2026183, 2026184 (5) |
| `fire_suppress` | 2025-09-14 | `concept_ambiguity` | Fire Suppression systems | https://www.reddit.com/r/cissp/comments/1nh22js/fire_suppression_systems/ | 2026188, 2026189, 2026215 (3) |
| `d4_notes` | 2026-10-25 | `learning_method` | CISSP Domain 4 Life Safe Notes | https://www.reddit.com/r/cissp/comments/1xeysq3/cissp_domain_4_life_safe_notes/ | 2026193, 2026196, 2026197, 2026198, 2026201 (5) |
| `osi_layers` | 2025-03-31 | `concept_ambiguity` | OSI MODEL | https://www.reddit.com/r/cissp/comments/1jo77eq/osi_model/ | 2026190, 2026192, 2026194, 2026199, 2026202 (5) |
| `d4_crypto_net` | 2025-03-30 | `question_debate` | Domain 4 Question (AI generated) | https://www.reddit.com/r/cissp/comments/1jn7grt/domain_4_question_ai_generated/ | 2026191, 2026195, 2026200 (3) |
| `access_models` | 2026-04-19 | `learning_method` | Free interactive cheat sheet: MAC vs DAC vs RBAC vs ABAC with 10 CISSP scenario practice questions | https://www.reddit.com/r/cissp/comments/1spf1ld/free_interactive_cheat_sheet_mac_vs_dac_vs_rbac/ | 2026203, 2026210, 2026211, 2026212 (4) |
| `dac_nondac` | 2025-09-15 | `concept_ambiguity` | Clarification: Discretionary vs Non-Discretionary Access Control | https://www.reddit.com/r/cissp/comments/1nhz5ma/clarification_discretionary_vs_nondiscretionary/ | 2026204, 2026214 (2) |
| `d5_federation` | 2025-08-24 | `question_debate` | Domain 5 Question. | https://www.reddit.com/r/cissp/comments/1myjf97/domain_5_question/ | 2026205, 2026206, 2026207, 2026208, 2026213 (5) |
| `vuln_scan_phase` | 2026-02-14 | `concept_ambiguity` | Is Vulnerability Scanning Done During Reconnaissance or Vulnerability Research/Analysis? | https://www.reddit.com/r/cissp/comments/1r4eal4/is_vulnerability_scanning_done_during/ | 2026217, 2026218, 2026219 (3) |
| `audit_soc2` | 2026-09-08 | `exam_experience` | Provisionally Passed at 100, 40 Minutes Left, August 2026 | https://www.reddit.com/r/cissp/comments/1wabn9i/provisionally_passed_at_100_40_minutes_left/ | 2026167, 2026216, 2026226 (3) |
| `second_attempt` | 2026-06-13 | `exam_experience` | Passed CISSP — Second Attempt (June 2026) | https://www.reddit.com/r/cissp/comments/1u4mxpu/passed_cissp_second_attempt_june_2026/ | 2026221, 2026222, 2026223, 2026224, 2026227 (5) |
| `mtd_rto` | 2025-12-27 | `question_debate` | Why I got confused with MTD vs RTO. Is the explanation accurate? | https://www.reddit.com/r/cissp/comments/1pwxr0n/why_i_got_confused_with_mtd_vs_rto_is_the/ | 2026158, 2026237, 2026238, 2026239, 2026240 (5) |
| `forensics_step` | 2025-07-05 | `concept_ambiguity` | Forensics First Step: Isolate or Collect | https://www.reddit.com/r/cissp/comments/1ls01ca/forensics_first_step_isolate_or_collect/ | 2026228, 2026229 (2) |
| `ir_first` | 2025-04-30 | `question_debate` | Incident management first response | https://www.reddit.com/r/cissp/comments/1kbp11p/incident_management_first_response/ | 2026230 (1) |
| `ir_mitigate` | 2025-07-20 | `concept_ambiguity` | Mitigation actions or investigation/analysis ? | https://www.reddit.com/r/cissp/comments/1m4d7vo/mitigation_actions_or_investigationanalysis/ | 2026231, 2026232 (2) |
| `change_steps` | 2026-06-19 | `concept_ambiguity` | Change Management steps doubt | https://www.reddit.com/r/cissp/comments/1u9vzsa/change_management_steps_doubt/ | 2026234, 2026235, 2026236 (3) |
| `sdlc_scope` | 2026-02-27 | `concept_ambiguity` | SDLC - "System" or "Software" DLC? | https://www.reddit.com/r/cissp/comments/1rg47ci/sdlc_system_or_software_dlc/ | 2026185, 2026187, 2026241, 2026244 (4) |
| `accreditation` | 2026-01-25 | `concept_ambiguity` | What happens during the accreditation phase of SDLC? | https://www.reddit.com/r/cissp/comments/1qmp1ze/what_happens_during_the_accreditation_phase_of/ | 2026242 (1) |
| `threat_model` | 2025-09-04 | `concept_ambiguity` | Question about Threat Modeling process | https://www.reddit.com/r/cissp/comments/1n879av/question_about_threat_modeling_process/ | 2026246, 2026247, 2026248, 2026249, 2026250 (5) |
| `sdlc_uat` | 2025-08-15 | `concept_ambiguity` | Question about SDLC and user acceptance training. | https://www.reddit.com/r/cissp/comments/1mr9wis/question_about_sdlc_and_user_acceptance_training/ | 2026243 (1) |

## 四、新增正式答案依據來源清單（共 41 筆）

| Key | 來源標題 | URL | 引用題數（新 100 題） |
|---|---|---|---:|
| `ethics` | ISC2 Code of Ethics | https://www.isc2.org/ethics | 2 |
| `rmf` | NIST SP 800-37 Rev.2: Risk Management Framework for Information Systems and Organizations | https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-37r2.pdf | 2 |
| `scrm` | NIST SP 800-161 Rev.1 (upd1): Cybersecurity Supply Chain Risk Management Practices | https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-161r1-upd1.pdf | 2 |
| `gdpr` | Regulation (EU) 2016/679 (General Data Protection Regulation, GDPR) | https://eur-lex.europa.eu/eli/reg/2016/679/oj | 6 |
| `pii` | NIST SP 800-122: Guide to Protecting the Confidentiality of Personally Identifiable Information (PII) | https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-122.pdf | 3 |
| `assessment` | NIST SP 800-53A Rev.5: Assessing Security and Privacy Controls | https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53Ar5.pdf | 3 |
| `pentest` | NIST SP 800-115: Technical Guide to Information Security Testing and Assessment | https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-115.pdf | 5 |
| `abac` | NIST SP 800-162: Guide to Attribute Based Access Control (ABAC) Definition and Considerations | https://nvlpubs.nist.gov/nistpubs/specialpublications/NIST.sp.800-162.pdf | 1 |
| `identity_a4` | NIST SP 800-63A-4 (2025): Identity Proofing and Enrollment | https://pages.nist.gov/800-63-4/sp800-63a.html | 1 |
| `keymgmt` | NIST SP 800-57 Part 1 Rev.5: Recommendation for Key Management | https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-57pt1r5.pdf | 3 |
| `fips140_3` | NIST FIPS 140-3: Security Requirements for Cryptographic Modules | https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.140-3.pdf | 1 |
| `tls13` | IETF RFC 8446: The Transport Layer Security (TLS) Protocol Version 1.3 | https://www.rfc-editor.org/rfc/rfc8446.html | 2 |
| `tls_bcp` | IETF RFC 9325 (BCP 195): Recommendations for Secure Use of Transport Layer Security (TLS) and DTLS | https://www.rfc-editor.org/rfc/rfc9325.html | 5 |
| `ipsec` | IETF RFC 4301: Security Architecture for the Internet Protocol | https://www.rfc-editor.org/rfc/rfc4301.html | 2 |
| `rfc4302` | IETF RFC 4302: IP Authentication Header (AH) | https://www.rfc-editor.org/rfc/rfc4302.html | 1 |
| `rfc4303` | IETF RFC 4303: IP Encapsulating Security Payload (ESP) | https://www.rfc-editor.org/rfc/rfc4303.html | 2 |
| `dnssec` | IETF RFC 9364: DNS Security Extensions (DNSSEC) | https://www.rfc-editor.org/rfc/rfc9364.html | 1 |
| `eap_tls` | IETF RFC 9190: EAP-TLS 1.3 | https://www.rfc-editor.org/rfc/rfc9190.html | 1 |
| `oauth2` | IETF RFC 6749: The OAuth 2.0 Authorization Framework | https://www.rfc-editor.org/rfc/rfc6749.html | 1 |
| `oidc` | OpenID Connect Core 1.0 incorporating errata set 2 | https://openid.net/specs/openid-connect-core-1_0.html | 1 |
| `kerberos` | IETF RFC 4120: The Kerberos Network Authentication Service (V5) | https://www.rfc-editor.org/rfc/rfc4120.html | 2 |
| `pkix` | IETF RFC 5280: Internet X.509 Public Key Infrastructure Certificate and CRL Profile | https://www.rfc-editor.org/rfc/rfc5280.html | 1 |
| `ocsp` | IETF RFC 6960: X.509 Internet PKI Online Certificate Status Protocol - OCSP | https://www.rfc-editor.org/rfc/rfc6960.html | 1 |
| `rfc3227` | IETF RFC 3227: Guidelines for Evidence Collection and Archiving | https://www.rfc-editor.org/rfc/rfc3227.html | 1 |
| `sqli` | OWASP SQL Injection Prevention Cheat Sheet | https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html | 1 |
| `csrf` | OWASP Cross-Site Request Forgery Prevention Cheat Sheet | https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html | 1 |
| `ssrf` | OWASP Server Side Request Forgery Prevention Cheat Sheet | https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html | 1 |
| `threat_model` | OWASP Threat Modeling Cheat Sheet | https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html | 1 |
| `owasp_api` | OWASP API Security Top 10 (2023) | https://owasp.org/API-Security/editions/2023/en/0x11-t10/ | 1 |
| `llm_owasp` | OWASP LLM01:2025 Prompt Injection | https://genai.owasp.org/llmrisk/llm01-prompt-injection/ | 1 |
| `kev` | CISA Known Exploited Vulnerabilities Catalog | https://www.cisa.gov/known-exploited-vulnerabilities-catalog | 2 |
| `sbom` | CISA Software Bill of Materials (SBOM) | https://www.cisa.gov/sbom | 1 |
| `ot_sec` | NIST SP 800-82 Rev.3: Guide to Operational Technology (OT) Security | https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-82r3.pdf | 1 |
| `sys_eng` | NIST SP 800-160 Vol.1 Rev.1: Engineering Trustworthy Secure Systems | https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-160v1r1.pdf | 5 |
| `ai_rmf` | NIST AI 100-1: Artificial Intelligence Risk Management Framework (AI RMF 1.0) | https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf | 1 |
| `logmgmt` | NIST SP 800-92: Guide to Computer Security Log Management | https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-92.pdf | 2 |
| `patch_mgmt` | NIST SP 800-40 Rev.4: Guide to Enterprise Patch Management Planning | https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-40r4.pdf | 1 |
| `cloud_def` | NIST SP 800-145: The NIST Definition of Cloud Computing | https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-145.pdf | 2 |
| `cm_guide` | NIST SP 800-128: Guide for Security-Focused Configuration Management of Information Systems | https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-128.pdf | 2 |
| `container` | NIST SP 800-190: Application Container Security Guide | https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-190.pdf | 1 |
| `aws_shared` | AWS Shared Responsibility Model | https://docs.aws.amazon.com/whitepapers/latest/aws-risk-and-compliance/shared-responsibility-model.html | 1 |

## 五、新增 100 題總覽表（2026151–2026250）

| ID | Domain | Task | Topic | `item_type` | Ans | Inspiration |
|---:|---:|---|---|---|:-:|---|
| 2026151 | D1 | 1.1 | 道德守則準則的優先順序 | `rule_interpretation` | B | `ethics_canons` |
| 2026152 | D1 | 1.1 | 專業能力邊界與誠實揭露 | `role_assignment` | D | `ethics_draft` |
| 2026153 | D1 | 1.3 | 高階管理層的風險問責與授權界線 | `role_assignment` | A | `governance_gap` |
| 2026154 | D1 | 1.3 | RMF 系統分類與業務衝擊分析的差異 | `evidence_evaluation` | C | `rmf_bia` |
| 2026155 | D1 | 1.4 | GDPR 資料外洩通報的時限與分階段原則 | `rule_interpretation` | B | `gdpr_rules` |
| 2026156 | D1 | 1.5 | 行政調查轉移刑事執法時的證據邊界 | `constraint_analysis` | A | `manager_tech` |
| 2026157 | D1 | 1.6 | 安全標準與指引的強制性分工 | `control_selection` | D | `governance_gap` |
| 2026158 | D1 | 1.7 | 併購後的業務衝擊分析更新 | `process_sequence` | C | `mtd_rto` |
| 2026159 | D2 | 2.4 | 資料處理者逾越授權目的的角色轉變 | `role_assignment` | A | `data_roles` |
| 2026160 | D2 | 2.6 | 假名化資料仍受個資法規約束 | `assurance_limits` | D | `pseudo_anon` |
| 2026161 | D1 | 1.8 | 職位調動時的權限累積治理 | `process_sequence` | C | `governance_gap` |
| 2026162 | D1 | 1.9 | 剩餘風險超出容忍度時的進一步處理 | `risk_tradeoff` | A | `residual_risk` |
| 2026163 | D1 | 1.9 | 互斥安全控制方案的量化效益比較 | `calculation` | D | `residual_risk` |
| 2026164 | D1 | 1.9 | 成本過高業務線的風險規避策略 | `risk_tradeoff` | B | `tlam_confusion` |
| 2026165 | D1 | 1.10 | 威脅建模先建立系統模型與信任邊界 | `process_sequence` | A | `scrm_awareness` |
| 2026166 | D1 | 1.11 | 四方供應商與次級轉包相依風險 | `control_selection` | C | `scrm_awareness` |
| 2026167 | D1 | 1.11 | 供應商股權與託管變更後的再評估 | `evidence_evaluation` | B | `audit_soc2` |
| 2026168 | D1 | 1.12 | 安全意識訓練成效指標的侷限 | `metric_interpretation` | D | `scrm_awareness` |
| 2026169 | D2 | 2.1 | 低分級資料彙總後的敏感度提升 | `constraint_analysis` | C | `data_roles` |
| 2026170 | D2 | 2.5 | 法律保留與例行資料銷毀排程的衝突 | `rule_interpretation` | B | `gdpr_rules` |
| 2026171 | D2 | 2.5 | 固態硬碟離開組織控制時的媒體淨化選擇 | `control_selection` | D | `pseudo_anon` |
| 2026172 | D2 | 2.5 | 密碼學抹除的安全前提條件 | `assurance_limits` | B | `pseudo_anon` |
| 2026173 | D2 | 2.2 | 端點與網路資料外洩防護的互補邊界 | `control_selection` | C | `controller_proc` |
| 2026174 | D2 | 2.3 | 資料管理員與資料所有者的權責區分 | `role_assignment` | A | `controller_proc` |
| 2026175 | D2 | 2.6 | 權杖化縮小敏感資料合規範圍的前提 | `architecture_review` | D | `pseudo_anon` |
| 2026176 | D2 | 2.3 | 雲端快照與影子備份的資產生命週期納管 | `evidence_evaluation` | B | `data_roles` |
| 2026177 | D3 | 3.2 | Bell-LaPadula 模型禁止向下寫入的機密保護 | `model_application` | A | `sec_models` |
| 2026178 | D3 | 3.2 | Clark-Wilson 模型的良構交易與商業完整性 | `model_application` | C | `sec_models` |
| 2026179 | D3 | 3.2 | Brewer-Nash 模型的動態利益衝突隔離 | `model_application` | B | `sec_models` |
| 2026180 | D3 | 3.4 | 硬體安全模組與軟體金鑰庫的保護差異 | `architecture_review` | A | `cert_sig` |
| 2026181 | D3 | 3.6 | OCSP 軟失效盲點與 OCSP 裝訂機制 | `failure_diagnosis` | C | `cert_sig` |
| 2026182 | D3 | 3.6 | 前向保密防止長期私鑰外洩解密歷史流量 | `control_selection` | A | `cert_sig` |
| 2026183 | D3 | 3.6 | 數位憑證與數位簽章的功能邊界 | `assurance_limits` | B | `cert_sig` |
| 2026184 | D3 | 3.7 | 密碼學時序側通道攻擊與常數時間比對 | `failure_diagnosis` | D | `cert_sig` |
| 2026185 | D3 | 3.5 | 工控環境與企業資訊系統的防護優先順序 | `architecture_review` | C | `sdlc_scope` |
| 2026186 | D3 | 3.5 | 雲端基礎設施即服務的責任共擔邊界 | `role_assignment` | D | `governance_gap` |
| 2026187 | D3 | 3.5 | 容器共享宿主核心與特權隔離風險 | `architecture_review` | A | `sdlc_scope` |
| 2026188 | D3 | 3.9 | 資料中心滅火系統與人身安全考量 | `control_selection` | B | `fire_suppress` |
| 2026189 | D3 | 3.8 | 門禁失效安全與失效保密的區域區分 | `constraint_analysis` | D | `fire_suppress` |
| 2026190 | D4 | 4.1 | IPsec AH 與 ESP 的加密與 NAT 相容性差異 | `rule_interpretation` | C | `osi_layers` |
| 2026191 | D4 | 4.1 | IPsec 通道模式與傳輸模式的封裝差異 | `architecture_review` | A | `d4_crypto_net` |
| 2026192 | D4 | 4.1 | DNSSEC 的完整性保護與機密性限制 | `assurance_limits` | C | `osi_layers` |
| 2026193 | D4 | 4.1 | VLAN 邏輯分段與實體隔離的差異 | `assurance_limits` | D | `d4_notes` |
| 2026194 | D4 | 4.2 | 同網段 ARP 偽冒與第 3 層防火牆盲區 | `failure_diagnosis` | B | `osi_layers` |
| 2026195 | D4 | 4.3 | TLS 1.3 0-RTT 早期資料的重播風險 | `architecture_review` | B | `d4_crypto_net` |
| 2026196 | D4 | 4.2 | 企業無線網路從共用密碼升級至憑證驗證 | `control_selection` | D | `d4_notes` |
| 2026197 | D4 | 4.1 | 零信任架構的策略決定點與執行點分工 | `architecture_review` | C | `d4_notes` |
| 2026198 | D4 | 4.1 | 東西向微分段限制資料中心橫向移動 | `architecture_review` | A | `d4_notes` |
| 2026199 | D4 | 4.2 | 軟體定義網路控制平面的集中曝露風險 | `failure_diagnosis` | D | `osi_layers` |
| 2026200 | D4 | 4.3 | 雙向 TLS 用於微服務工作負載身分驗證 | `control_selection` | B | `d4_crypto_net` |
| 2026201 | D4 | 4.2 | 串聯式入侵防禦系統的失效模式與業務取捨 | `risk_tradeoff` | C | `d4_notes` |
| 2026202 | D4 | 4.3 | 遠端 VPN 分割通道的出口控管盲區 | `constraint_analysis` | A | `osi_layers` |
| 2026203 | D5 | 5.4 | 屬性型存取控制因應動態環境條件 | `model_application` | D | `access_models` |
| 2026204 | D5 | 5.4 | 自主存取控制的權限傳播風險 | `rule_interpretation` | B | `dac_nondac` |
| 2026205 | D5 | 5.3 | OAuth 2.0 授權與 OIDC 身分驗證的分工 | `architecture_review` | A | `d5_federation` |
| 2026206 | D5 | 5.6 | Kerberos 時鐘同步偏差引發驗證失敗 | `failure_diagnosis` | C | `d5_federation` |
| 2026207 | D5 | 5.6 | Kerberos KDC 簽發金鑰外洩後的信任重建 | `assurance_limits` | D | `d5_federation` |
| 2026208 | D5 | 5.2 | 抗釣魚多因素驗證抵禦即時反向代理釣魚 | `control_selection` | B | `d5_federation` |
| 2026209 | D5 | 5.2 | 高保證等級身分核驗與後續身分驗證的區別 | `process_sequence` | C | `manager_tech` |
| 2026210 | D5 | 5.5 | 及時特權存取縮減常駐高權限曝露 | `risk_tradeoff` | A | `access_models` |
| 2026211 | D5 | 5.5 | 非人身分與離職者所建長期 API 金鑰治理 | `failure_diagnosis` | B | `access_models` |
| 2026212 | D5 | 5.2 | 生物辨識錯誤接受率與錯誤拒絕率的門檻取捨 | `metric_interpretation` | D | `access_models` |
| 2026213 | D5 | 5.3 | 聯邦單一登入供應商中斷的可用性韌性 | `risk_tradeoff` | A | `d5_federation` |
| 2026214 | D5 | 5.4 | 角色互斥規則與職責分離衝突防範 | `rule_interpretation` | C | `dac_nondac` |
| 2026215 | D5 | 5.1 | 尾隨防範的實體門禁與人員意識整合 | `control_selection` | D | `fire_suppress` |
| 2026216 | D6 | 6.5 | SOC 2 Type I 與 Type II 報告的保證範圍差異 | `evidence_evaluation` | B | `audit_soc2` |
| 2026217 | D6 | 6.1 | 滲透測試前的書面授權與交戰規則 | `process_sequence` | A | `vuln_scan_phase` |
| 2026218 | D6 | 6.2 | 弱點掃描與滲透測試的目的與深度差異 | `risk_tradeoff` | C | `vuln_scan_phase` |
| 2026219 | D6 | 6.2 | 認證式與非認證式弱點掃描的覆蓋盲區 | `test_design` | A | `vuln_scan_phase` |
| 2026220 | D6 | 6.4 | 滲透測試發現重大遠端執行漏洞的即時升級 | `process_sequence` | D | `tlam_confusion` |
| 2026221 | D6 | 6.2 | 陳述句覆蓋率與安全條件分支測試的差異 | `test_design` | D | `second_attempt` |
| 2026222 | D6 | 6.3 | 跨系統稽核日誌的時間同步與防竄改保存 | `evidence_evaluation` | B | `second_attempt` |
| 2026223 | D6 | 6.2 | 有限時程下灰箱測試相較黑箱測試的效率 | `test_design` | C | `second_attempt` |
| 2026224 | D6 | 6.3 | 合成交易主動驗證關鍵業務路徑與安全行為 | `control_selection` | A | `second_attempt` |
| 2026225 | D6 | 6.4 | 弱點修補優先順序不可單靠 CVSS 基礎分數 | `metric_interpretation` | B | `tlam_confusion` |
| 2026226 | D6 | 6.5 | 稽核抽樣獨立性與母體完整性查核 | `evidence_evaluation` | D | `audit_soc2` |
| 2026227 | D6 | 6.1 | 持續安全監測與年度點狀稽核的保證落差 | `assurance_limits` | C | `second_attempt` |
| 2026228 | D7 | 7.1 | 揮發性順序與無檔案惡意程式的證據保全 | `process_sequence` | A | `forensics_step` |
| 2026229 | D7 | 7.6 | 勒索擴散期間網路隔離與證據保留的權衡 | `risk_tradeoff` | C | `forensics_step` |
| 2026230 | D7 | 7.6 | 未完成根除即急於恢復上線的復發風險 | `process_sequence` | B | `ir_first` |
| 2026231 | D7 | 7.6 | 事件分診驗證與相稱遏止範圍判斷 | `failure_diagnosis` | A | `ir_mitigate` |
| 2026232 | D7 | 7.2 | SIEM 告警疲勞與跨來源關聯調校 | `control_selection` | C | `ir_mitigate` |
| 2026233 | D7 | 7.4 | 強制休假與職務輪調的內部舞弊偵測效果 | `control_selection` | B | `governance_gap` |
| 2026234 | D7 | 7.8 | 無法即時套用原廠修補時的補償控制決策 | `risk_tradeoff` | D | `change_steps` |
| 2026235 | D7 | 7.9 | 緊急變更完成後的事後補登與審查 | `process_sequence` | C | `change_steps` |
| 2026236 | D7 | 7.9 | 變更諮詢委員會核准前的衝擊與回退檢核 | `change_readiness` | A | `change_steps` |
| 2026237 | D7 | 7.10 | 依復原時間目標與資料復原點選擇備援站點 | `constraint_analysis` | D | `mtd_rto` |
| 2026238 | D7 | 7.11 | 增量備份與差異備份在災難還原鏈的差異 | `calculation` | B | `mtd_rto` |
| 2026239 | D7 | 7.10 | 不可變與憑證隔離備份防範勒索同步破壞 | `change_readiness` | A | `mtd_rto` |
| 2026240 | D7 | 7.12 | 災難復原演練涵蓋回切與資料同步驗證 | `change_readiness` | C | `mtd_rto` |
| 2026241 | D8 | 8.1 | 軟體開發生命週期早期整合安全需求的效益 | `process_sequence` | B | `sdlc_scope` |
| 2026242 | D8 | 8.1 | 技術安全評估認證與管理層上線授權的權責區分 | `role_assignment` | D | `accreditation` |
| 2026243 | D8 | 8.3 | 使用者驗收測試環境使用正式客戶個資的風險 | `test_design` | A | `sdlc_uat` |
| 2026244 | D8 | 8.2 | CI/CD 管線機密憑證管理與管線完整性保護 | `change_readiness` | C | `sdlc_scope` |
| 2026245 | D8 | 8.4 | 軟體物料清單用於快速盤點第三方元件弱點 | `evidence_evaluation` | D | `scrm_awareness` |
| 2026246 | D8 | 8.5 | 參數化查詢分離資料與 SQL 指令語法 | `code_review` | B | `threat_model` |
| 2026247 | D8 | 8.5 | 跨站請求偽造防禦不可僅依賴瀏覽器 Cookie | `code_review` | C | `threat_model` |
| 2026248 | D8 | 8.5 | 伺服器端請求偽造與雲端中繼資料保護 | `code_review` | A | `threat_model` |
| 2026249 | D8 | 8.5 | 資料庫統計查詢的推論攻擊防範 | `failure_diagnosis` | B | `threat_model` |
| 2026250 | D8 | 8.5 | 生成式 AI 應用的間接提示詞注入與工具最小權限 | `architecture_review` | D | `threat_model` |

## 六、自我複審修改紀錄（與撰寫分開執行）

每批撰寫完成後，改以獨立編輯審查者角度重新不看答案作答，逐題檢驗單一最佳答案、干擾項合理性與排除條件、中英對等、台灣術語與正式來源章節，以及選項長度提示，具體修正如下：

### 1. 重大內容／答案鍵與設計修正
- **Q2026199（Batch 10，SDN 控制平面曝露）**：盲答複審時發現草稿將正確敘述放在第三選項（C）卻將 `ans` 誤標為 `D`。已交換選項位置使正確答案確實位於 `D` 並與 `opt_d_exp` 及 `exp` 完全一致。
- **Q2026188（Batch 9，資料中心滅火系統）**：初稿正確選項同時並列預動式灑水與潔淨氣體兩種方案，易構成「二合一」答題提示。重寫題幹明確限定為水基灑水系統選型，將正確選項精煉為「雙重偵測觸發的預動式（Pre-Action）灑水系統」，干擾項對照雨淋、濕管與無延遲高濃度 CO2。

### 2. 語文、台灣術語與中英一致性修正
- **Q2026155（Batch 6）**：修正正解「於知悉後不當延遲地」遺漏否定詞「無」之語意錯誤，改為「知悉後無不當延遲且可行時於 72 小時內先通報，後續分階段補充」。
- **Q2026167（Batch 7）**：修正干擾項說明中混入英文詞 `abrupt`，改為自然中文「貿然」。
- **Q2026173（Batch 8）**：修正選項說明違反用語表之「使用者端」，改為已裁定術語「用戶端」。
- **Q2026177（Batch 8）**：修正題幹「研究數據」為台灣資安用語「研究資料」。
- **Q2026235（Batch 14）**：修正選項說明殘留英文詞 `undocumented`，改為「未文件化」。

### 3. 消除正確選項長度提示（`answer_length_cue`）
- 初稿檢查發現 73 題（Batch 6–10 35 題、Batch 11–15 38 題）的正確選項中文偏長。複審時逐題精簡正確選項措辭並保持英文同步精簡，同時維持干擾項具體度與說服力，最終將新 100 題的 `answer_length_cue` 壓低至 **2 題**（`2026193`、`2026196`），遠低於規格 15 題上限。

### 4. 各批 `batch_reviews.json` 摘要
- **第 6 批（2026151–2026160）**：已逐題複審 2026151 至 2026160。修正 2026155 正解「無不當延遲地」語句缺失；精簡 2026151、2026153、2026154、2026155、2026156、2026157、2026158、2026160 正確選項中文長度以消除長度提示並維持中英對等；核對 ISC2 道德守則、NIST SP 800-37 Rev.2、GDPR 第 4／28／33 條與討論出處，無未解決競爭答案。
- **第 7 批（2026161–2026170）**：已逐題複審 2026161 至 2026170。修正 2026167 選項說明混入英文詞 abrupt 為「貿然」；驗證 2026163 量化效益計算（SLE=200 萬、原 ALE=100 萬，甲淨效益 30 萬對比乙 25 萬）；精簡 2026161、2026162、2026163、2026164、2026167、2026168、2026169、2026170 正確選項長度並確認單一最佳答案與 NIST／GDPR 來源一致。
- **第 8 批（2026171–2026180）**：已逐題複審 2026171 至 2026180。修正兩處台灣用語：2026173 選項說明「使用者端」改為「用戶端」、2026177 題幹「研究數據」改為「研究資料」；精簡 2026171、2026174、2026175、2026176、2026178 正確選項長度以消除長度線索；核對 NIST SP 800-88 Rev.2、FIPS 140-3 與 Bell-LaPadula／Clark-Wilson／Brewer-Nash 模型規則，無未解決競爭答案。
- **第 9 批（2026181–2026190）**：已逐題複審 2026181 至 2026190。重整 2026188 題幹與選項，聚焦水基滅火選型（預動式灑水對比雨淋、濕管與無延遲 CO2）以移除雙解合併線索；精簡 2026181、2026182、2026183、2026185、2026186、2026187、2026189、2026190 正確選項長度並核對 RFC 4301／4302／4303／6960／8446、NIST SP 800-82 Rev.3 與 SP 800-190 章節。
- **第 10 批（2026191–2026200）**：已逐題複審 2026191 至 2026200。獨立重答時抓出 2026199 正確選項位置與答案鍵錯置（原列於第三選項卻標記 D），已對調選項位置使答案鍵與說明完全一致；精簡 2026191、2026192、2026193、2026194、2026195、2026196、2026197、2026198、2026199、2026200 正確選項長度，核對 RFC 4303／8446／9190／9325／9364 與 NIST SP 800-207。
- **第 11 批（2026201–2026210）**：已逐題複審 2026201 至 2026210。精簡 2026206、2026207、2026208、2026209 正確選項長度以消除長度線索；確認 2026205（OAuth 2.0 授權與 OIDC ID Token 驗證）、2026207（Kerberos krbtgt 兩次輪替）與 2026208／2026209（NIST SP 800-63-4 AAL 與 IAL 分工）之單一最佳答案與中英對等。
- **第 12 批（2026211–2026220）**：已逐題複審 2026211 至 2026220。精簡 2026211、2026212、2026214、2026215、2026216、2026217、2026218、2026219、2026220 正確選項長度以平衡各選項字數；確認 FAR／FRR 方向、SOC 2 Type I／II 差異、滲透測試交戰規則與重大 RCE 即時升級等判斷均符合 NIST SP 800-53A／800-115／800-63B-4。
- **第 13 批（2026221–2026230）**：已逐題複審 2026221 至 2026230。精簡 2026221、2026222、2026223、2026224、2026225、2026227、2026228、2026229、2026230 正確選項長度；確認 2026228（RFC 3227 揮發性順序）與 2026229（高速勒索擴散不斷電受控網路隔離）情境限制互斥且清晰，無未解決競爭答案。
- **第 14 批（2026231–2026240）**：已逐題複審 2026231 至 2026240。修正 2026235 選項說明殘留英文詞 undocumented 為「未文件化」；核驗 2026238 增量與差異備份還原組數（6 份對比 2 份）；精簡 2026232、2026233、2026234、2026235、2026236、2026237、2026238、2026239、2026240 正確選項長度並核對 NIST SP 800-34／40 Rev.4／61 Rev.3／92／128。
- **第 15 批（2026241–2026250）**：已逐題複審 2026241 至 2026250。精簡 2026242、2026243、2026245、2026247、2026248、2026249、2026250 正確選項長度；逐題檢視 OWASP SQLi／CSRF／SSRF／API Top 10／LLM01:2025、CISA SBOM、NIST SSDF 與 RMF 章節依據，確認中英對等與台灣術語一致，無未解決競爭答案。
