<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Glossary

The words used in AISVS Toolkit, in plain English.

| Word | Meaning |
| --- | --- |
| **AISVS** | The OWASP AI Security Verification Standard: a list of security requirements for applications that use AI. Published by OWASP, not by this project |
| **ASVS** | The OWASP Application Security Verification Standard: the same idea for applications in general. AISVS adds the AI-specific parts on top of it |
| **Requirement** | One item in AISVS that you can check, such as "Verify that input length limits are enforced". Each has an ID |
| **Requirement ID** | The name of a requirement, for example `C2.1.4`: chapter 2, section 1, requirement 4. With the AISVS version in front it is `v1.01-C2.1.4` |
| **Chapter** | A group of requirements on one topic, such as C2 (input validation) or C9 (agents). There are 12 chapters and one appendix, AC, on AI coding tools |
| **Level** | How demanding the checklist is. Level 1 is for every AI application, Level 2 for production systems and sensitive data, Level 3 for high-assurance systems. Level 2 includes everything in Level 1, and Level 3 includes everything in Levels 1 and 2 |
| **Target level** | The level your team has chosen to aim for |
| **Assessment** | Your record, for one application, of which requirements you meet |
| **Application profile** | A short description of the application: its name, owner, target level and what AI features it has |
| **Capability** | One AI feature of your application, answered yes or no. For example: uses documents to answer questions (RAG), can take actions (agentic), handles sensitive data |
| **Architecture profile** | A starting point for a common kind of application (LLM application, RAG, agents, MCP) that lists the requirements to look at first |
| **In scope** | A chapter or requirement that applies to you at your target level |
| **Out of scope** | A whole chapter that does not apply to your application. Needs a one-line reason |
| **Status** | Your answer for one requirement: verified, partial, failed, not assessed or not applicable |
| **Verified** | You meet the requirement and have linked evidence. Without evidence it counts as not assessed |
| **Partial** | You meet part of the requirement. Counts as a gap |
| **Failed** | You do not meet the requirement. Counts as a gap |
| **Not assessed** | Nobody has checked yet. Counts as a gap |
| **Not applicable** | This one requirement does not apply to your application. Needs a reason in the notes |
| **Evidence** | What shows a requirement is met: a link to a test, a configuration file, a design document or a review record |
| **Automated evidence** | Results from tests that are linked to requirements. A passing test supports a "verified" status but never sets it: a person does |
| **Gap** | An applicable requirement that is not verified |
| **Coverage** | Verified requirements divided by applicable requirements. The toolkit's own measure of how much is checked and proven. It is not a security grade, and AISVS itself defines no score |
| **Remediation** | The plan to close a gap: what will be done, by whom and by when |
| **Accepted risk** (also "exception") | A decision by a named person to live with a gap until a set date. It never changes the status of the requirement |
| **Guidance** | This project's plain-English explanation of a requirement. It is not part of AISVS |
| **Catalogue** | Every AISVS requirement as data files (JSON, YAML, CSV), for building your own tools |
| **Portal** | A single web page file that runs an assessment in your browser, with no server |
| **Workbook** | The spreadsheet for Excel and Google Sheets that runs the same assessment |
| **CI check** | An automatic check that runs whenever your code changes. Here it runs `aisvs validate` to confirm your assessment records are consistent |
| **Starter kit** | Ready-made files for your repository: the profile, the assessment file, the CI check and templates |
