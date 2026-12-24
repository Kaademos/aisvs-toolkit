<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Assessment toolbox

A spreadsheet your team fills in to assess an AI application against OWASP AISVS. It
works in Excel, Google Sheets and LibreOffice, and needs no installation.

It is inspired by the OWASP SAMM assessment toolbox, with one important difference: it
reports **verification coverage backed by evidence**, not a maturity score.

## Get the workbook

| File | Use it for |
| --- | --- |
| [`AISVS-Assessment-Toolbox-v1.01.xlsx`](../toolbox/excel/AISVS-Assessment-Toolbox-v1.01.xlsx) | A blank workbook for your own assessment |
| [`customer-support-assistant-assessment.xlsx`](../examples/customer-support-assistant/customer-support-assistant-assessment.xlsx) | A filled-in example to see how it looks |

On GitHub, open the file and choose **Download raw file**.

Using Google Sheets? See [Google Sheets instructions](../toolbox/google-sheets/README.md).

> [!TIP]
> Save your copy with a name ending in `.local.xlsx` if you keep it inside a clone of
> this repository. Git ignores those files, so findings are not pushed by accident.

## What is in the workbook

| Sheet | What you do there |
| --- | --- |
| Start Here | Read the instructions |
| Application Profile | Describe the application and choose the target level |
| Applicability | Answer ten questions and confirm which chapters are in scope |
| Self-Assessment | Set a status and link evidence for each requirement |
| Developer Guidance | Look up what a requirement means: what to build, how to test it, what evidence to keep, and how we read unclear wording |
| Scorecard | Read the results. Everything here is calculated |
| Evidence Register | Optional list of evidence used by several requirements |
| Remediation Roadmap | Plan the work for Partial and Failed requirements |
| Risk Exceptions | Record formally accepted risks and their expiry dates |
| AISVS Requirements | Reference copy of the full catalogue |
| Change Log | Version information and your own change notes |
| About & License | Attribution and licence. Keep it with the workbook |

Yellow cells are for you to fill in. Grey cells are calculated; please leave them alone.

## How to run an assessment

### 1. Describe the application

On **Application Profile**, fill in the name, repository, owner and a short summary of
the AI architecture. Then choose the **target level**:

| Level | Choose it when |
| :---: | --- |
| 1 | Baseline for any AI application |
| 2 | Production systems, sensitive data or consequential decisions. AISVS suggests most production systems aim for at least this level |
| 3 | High-assurance or safety-critical systems |

A level includes the levels below it. Agree the level with your AppSec team and the
system owner.

### 2. Decide what is in scope

On **Applicability**, answer the ten yes/no questions about what the application
does. For each chapter the sheet then shows a suggestion:

- **Review**: the chapter is relevant to what you described.
- **Confirm scope**: the chapter is probably not relevant, but check before excluding it.

Every chapter starts **in scope**. To exclude one, set "In scope?" to `No` **and** write
a justification. Without a justification the chapter stays in scope and the sheet shows
"Add a justification".

> [!IMPORTANT]
> The suggestions are AISVS Toolkit guidance, not an OWASP rule. They help you decide
> where to start. They do not decide for you. Skim the requirements of a chapter
> before you exclude it.

If only your developers use AI tools and the product has no AI features, expect
"Confirm scope" for every core chapter and "Review" for Appendix C (`AC`).

### 3. Assess each requirement

On **Self-Assessment**, filter the **In scope** column to `Yes`. For each row:

1. Read the requirement. The text is the official AISVS wording. If it is not clear
   what it asks for, find the same ID on the **Developer Guidance** sheet or in the
   [guidance pages](../guidance/v1.01/README.md).
2. Choose a **Status**.
3. Choose the **Verification method** and add the **Evidence**: a link to a test, a
   pull request, a configuration file, a review record or a vendor document.
4. Add an owner, ticket and review date where they help.

| Status | Use it when | What the scorecard needs |
| --- | --- | --- |
| Verified | The requirement is met and someone has reviewed the evidence | Evidence must be filled in |
| Partial | Something exists but the requirement is not fully met | |
| Failed | The requirement is not met | |
| Not assessed | Nobody has checked yet (the starting value) | |
| Not applicable | The requirement cannot apply to this application | A justification in the notes column |

The **Counted as** column shows how the scorecard treats each row. If you mark a row
Verified without evidence, or Not applicable without a justification, it is counted as
Not assessed and the missing cell turns red.

### 4. Plan the fixes

On **Remediation Roadmap**, add a row for each piece of work. Pick the requirement ID
from the list; its level, text and current status fill in automatically. Add the gap,
the action, an owner, a ticket and a due date.

### 5. Record accepted risks

If a gap will not be fixed for now and the risk has been formally accepted, record it
on **Risk Exceptions** with who approved it and an **expiry date**.

An accepted risk does **not** change a status. A Failed requirement stays Failed and
still counts as a gap. Expired exceptions are flagged in red and counted on the
scorecard.

### 6. Read the scorecard

| Line | Meaning |
| --- | --- |
| In scope at target level | Requirements at or below your target level in chapters that are in scope |
| Not applicable | Justified exclusions. They are left out of the calculation |
| Applicable | In scope minus not applicable |
| Verified, Partial, Failed, Not assessed | Where the applicable requirements stand |
| Outstanding verification gaps | Applicable minus verified |
| Verification coverage | Verified ÷ applicable |

```text
coverage = verified requirements ÷ applicable requirements
```

The scorecard also breaks the numbers down by chapter and by level, and lists things to
tidy up in the assessment itself, such as "Verified without evidence".

> [!WARNING]
> Coverage of 90% does not mean the target level has been reached. The level is
> demonstrated only when every applicable requirement is verified. Until then, report
> the remaining gaps openly.

## Who does what

| Step | Usually done by |
| --- | --- |
| Profile and questionnaire | Development team |
| Target level | AppSec and the system owner |
| Scope decisions | Security champion with AppSec |
| Assessment and evidence | Development team |
| Remediation | Development team |
| Review of evidence and exceptions | AppSec |

## Keep it up to date

Reassess when the application changes in a way that matters: a new model, a new data
source, tool calling, MCP, or a higher target level. Use the "Next review date" on the
profile sheet as a reminder.

## Prefer files to spreadsheets?

The same assessment can be written as a YAML file and turned into a workbook. See
[assessment file format](assessment-file.md).

## Sharing and licence

The workbook contains AISVS text, so it is licensed under CC BY-SA 4.0. Keep the
**About & License** sheet when you copy or share it. Your assessment results are yours:
using the workbook internally does not oblige you to publish anything. See
[licensing](../LICENSING.md).
