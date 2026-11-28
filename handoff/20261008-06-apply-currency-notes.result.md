# 06 Apply Currency Notes 結果

## 加上註記的題數
共 26 題加上了註記。

## Q2015 修改前後的對照

### 修改前
**Q:** An agency is evaluating a SaaS provider that holds a FedRAMP Provisional Authority to Operate (P-ATO) from the Joint Authorization Board (JAB). The agency's security officer must decide whether to allow the provider to process highly sensitive, unclassified mission data. According to the FedRAMP framework, what is the agency's PRIMARY responsibility?
- **A:** To require the SaaS provider to store all data exclusively on on-premises agency servers
- **B:** To conduct a completely new, independent penetration test on the SaaS provider
- **C:** To accept the JAB P-ATO and issue their own agency-level Authority to Operate (ATO)
- **D:** To issue a new P-ATO on behalf of the Joint Authorization Board

### 修改後
**Q:** An agency is evaluating a SaaS provider listed on the FedRAMP Marketplace with an existing FedRAMP authorization. The agency plans to use this cloud service to process highly sensitive, unclassified mission data. According to the current FedRAMP framework guidelines, what is the agency's PRIMARY responsibility before deploying the service?
- **A:** Require the SaaS provider to architect the solution so that all mission data is stored exclusively on on-premises agency servers
- **B:** Mandate and conduct a completely new, independent third-party penetration test and vulnerability assessment on the SaaS provider
- **C:** Review the existing FedRAMP authorization package and issue an internal Authority to Operate based on the agency risk tolerance
- **D:** Request the FedRAMP Program Management Office (PMO) to formally issue the final Authority to Operate on behalf of the agency

## 驗收指令的輸出

### 1. `python handoff/check_06_currency_notes.py`
```
annotated: 26
ALL CHECKS PASSED
```

### 2. `python handoff/check_04_currency_audit.py`
```
reviewed: 1350 / 1350 | severities: {'outdated_detail': 22, 'minor': 13, 'answer_wrong_now': 1}
ALL CHECKS PASSED
```

### 3. `python handoff/check_02_new_topics.py`
```
topics: {'SBOM': 3, 'Supply chain hardware (silicon root of trust / PUF)': 2, 'NIST CSF 2.0': 3, 'Cyber insurance': 2, 'AI risk': 3, 'FedRAMP': 2, 'SASE': 2, 'Zero trust': 3, 'OT/ICS': 2, 'Key rotation': 2, 'Quantum key distribution': 2, 'SD-WAN / VPC': 3, 'Passwordless / FIDO2': 3, 'PDP / PEP': 2, 'Service account management': 2, 'Red / blue / purple team': 3, 'MFA fatigue': 2, 'UEBA': 2, 'Cloud backup and DR communications': 2, 'SCA / IAST': 3, 'Scaled Agile (SAFe)': 2}
answer letters: {'A': 13, 'B': 13, 'C': 12, 'D': 12} | correct-is-longest: 15
ALL CHECKS PASSED
```

### 4. `node --test tests/quiz-core.test.cjs`
```
✔ shuffle preserves answer text, bilingual options and explanation references (0.9645ms)
✔ unresolved and position-dependent choices retain canonical order (0.1026ms)
✔ all published items preserve correct option through permutations (12.8762ms)
✔ legacy Domain 7 labels merge without losing counts (1.0025ms)
✔ new day clears daily counters and broken streak (0.1077ms)
✔ backup schema validates before any caller writes (0.332ms)
✔ explanation formatting never renders injected HTML (0.1674ms)
✔ alias migration merges duplicate records and preserves excluded IDs (0.2354ms)
✔ storage transaction rolls back an intermediate failure (0.1864ms)
✔ same-length stale bank and duplicate IDs fail version validation (0.4145ms)
ℹ tests 10
ℹ suites 0
ℹ pass 10
ℹ fail 0
ℹ cancelled 0
ℹ skipped 0
ℹ todo 0
ℹ duration_ms 97.6902
```
