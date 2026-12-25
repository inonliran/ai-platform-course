# Baseline: naive RAG

Setup: PyMuPDF, fixed-size chunks (~500 tokens, ~50 overlap), voyage-3.5-lite embeddings,
pgvector cosine top 5, claude-sonnet-5-5 answers. No metadata, keyword search or reranking.

- Chunks in index: **1117**
- Answer accuracy: **24/30 (80%)**
- Retrieval hit (expected page ±1 in top 5): **26/30**
- Tokens: 149974 in / 7391 out, avg 3.6s per question

| Type | Correct | Retrieval hit |
|---|---|---|
| comparison | 8/10 | 9/10 |
| identifier | 7/10 | 7/10 |
| plain | 9/10 | 10/10 |

## Per question

| ID | Type | Correct | Hit | Answer |
|---|---|---|---|---|
| q01 | plain | yes | yes | According to NIST SP 800-171r3 (nist_800_171r3.pdf, page 58, requirement 03.09.02), when employment is terminated the or |
| q02 | plain | yes | yes | AU-6 does not set a fixed frequency. It says to review and analyze system audit records at an "[Assignment: organization |
| q03 | plain | yes | yes | A system security plan describes how an organization meets or plans to meet the security requirements for a system. It c |
| q04 | plain | yes | yes | Per NIST SP 800-171r3 (nist_800_171r3.pdf, page 96), controlled unclassified information is information that law, regula |
| q05 | plain | no | yes | The context gives no portable-storage-specific protection requirement for CUI, but it does describe related controls. Un |
| q06 | plain | yes | yes | According to the documents, multi-factor authentication is required for access to both privileged and non-privileged acc |
| q07 | plain | yes | yes | At the Preliminary Design Review (PDR), the project shows that the preliminary design meets all system requirements with |
| q08 | plain | yes | yes | Verification shows that the product was built right: it proves compliance with the approved requirements, meaning every  |
| q09 | plain | yes | yes | According to the OWASP ASVS 4.0.3 (page 23), user-set passwords must be at least 12 characters long after multiple space |
| q10 | plain | yes | yes | According to the OWASP ASVS 4.0.3 (page 32, requirement 3.3.1), logout and expiration must invalidate the session token. |
| q11 | identifier | no | no | Not found in the documents. The context only lists AC-02 Account Management in the tailoring table (nist_800_171r3.pdf,  |
| q12 | identifier | no | no | Not found in the documents. The context never gives the AU-6 control text. The only hint is on page 99 of nist_800_53r5. |
| q13 | identifier | yes | yes | IA-5 requires organizations to manage system authenticators by verifying identity before initial distribution, setting i |
| q14 | identifier | yes | yes | AC-2(3) is the control enhancement "Disable Accounts" under AC-2 (Account Management). In nist_800_53r5.pdf (Appendix C, |
| q15 | identifier | yes | yes | SC-7 requires an organization to (a) monitor and control communications at the external managed interfaces to the system |
| q16 | identifier | yes | yes | According to nist_800_171r3.pdf (pages 15–16), requirement 03.01.01 Account Management says to:  - Define the allowed an |
| q17 | identifier | yes | yes | NIST SP 800-171r3 requirement 03.05.03 requires organizations to implement multi-factor authentication for access to bot |
| q18 | identifier | no | no | Requirement 03.13.11 contains an organization-defined parameter: "[Assignment: organization-defined types of cryptograph |
| q19 | identifier | yes | yes | ASVS requirement 2.1.1 says to verify that user-set passwords are at least 12 characters in length, after multiple space |
| q20 | identifier | yes | yes | The Technical Requirements Definition Process turns stakeholder expectations into a problem definition and then into a c |
| q21 | comparison | yes | yes | According to the Appendix C tailoring table, requirement 03.01.01 Account Management maps to four SP 800-53 controls: AC |
| q22 | comparison | yes | yes | The main difference in the context is composition rules. OWASP ASVS requires that there be no composition rules (2.1.9)  |
| q23 | comparison | yes | yes | Yes, both documents address audit logging. NIST SP 800-53 Rev. 5 includes the Audit and Accountability controls AU-2 (Ev |
| q24 | comparison | no | yes | The context only partly answers this. In the tailoring table (nist_800_171r3.pdf, page 102), AC-2 is titled "Account Man |
| q25 | comparison | yes | yes | Per nasa_se_handbook.pdf (page 171), the Preliminary Design Review (PDR) shows that the preliminary design meets all sys |
| q26 | comparison | yes | yes | Only NIST SP 800-171r3 clearly requires MFA. Requirement 03.05.03 says to implement multi-factor authentication for acce |
| q27 | comparison | no | no | **NIST SP 800-53 Rev. 5 (page 122):** Configuration management is a control family (CM). Control CM-1 requires an organi |
| q28 | comparison | yes | yes | Incident response is covered by the IR (Incident Response) family, and contingency planning by the CP controls (e.g., CP |
| q29 | comparison | yes | yes | According to the OWASP ASVS 4.0.3 (page 12, with supporting detail on page 11), Level 1 is the bare minimum for all appl |
| q30 | comparison | yes | yes | SC-28 requires organizations to protect the [Selection: confidentiality; integrity] of organization-defined information  |

Grades are drafted by an LLM judge, for review by hand.
