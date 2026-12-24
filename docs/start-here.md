<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Start here

One page on what this is and how to begin. No security background needed.

## The idea in five sentences

1. [OWASP AISVS](https://github.com/OWASP/AISVS) is a checklist of security
   requirements for applications that use AI. Each one starts with "Verify that...".
2. An **assessment** is you going through that checklist for one application and
   recording, for each requirement, whether you meet it.
3. You only count a requirement as met when you can point to **evidence**: a test, a
   configuration file, a design document.
4. The result is a list of **gaps** to fix and a **coverage** figure that shows how much
   you have checked and proven.
5. AISVS Toolkit gives you the checklist in a form you can fill in, explains each
   requirement in plain English, and keeps your records honest.

Words in bold are in the [glossary](glossary.md).

## Choose how to work

All three ways record the same information in the same file format, so you can start
with one and move to another.

| | Portal | Workbook | Command line |
| --- | --- | --- | --- |
| Best for | Trying it out, or teams that do not want to install anything | Teams that already share spreadsheets | Developers who want the assessment in the repository |
| You need | A web browser | Excel or Google Sheets | Python 3.11 or newer |
| Time to first result | 2 minutes | 5 minutes | 5 minutes |
| Explains each requirement | Yes | Yes | Yes |
| Shows several applications together | Yes | No | No |
| Checks your records automatically on every change | No | No | Yes |
| Guide | [Portal](portal.md) | [Workbook](assessment-toolbox.md) | [Repository integration](repository-integration.md) |

Not sure? Use the portal first. You can download your work as a file and carry on with
the command line later.

## Your first assessment

Whichever way you choose, the steps are the same.

1. **Describe the application.** Give it a name and an owner, and answer ten yes/no
   questions, such as "Does it use documents to answer questions?".
2. **Pick a level.** Level 1 is the starting point for every AI application. The tool
   suggests a level from your answers. You decide.
3. **Confirm what applies.** Some chapters will not apply to you. For example, if you
   never train a model, the chapter on training data does not apply. Take those out
   and write one line saying why.
4. **Go through the requirements.** For each one, read the guidance, then record a
   status. If you meet it, link the evidence. If you are not sure, leave it as "not
   assessed" and move on.
5. **Read the scorecard.** It shows your coverage and your gaps.
6. **Plan the gaps.** Open a ticket for each failed requirement, or record who accepted
   the risk and until when.

A first pass at Level 1 is 79 requirements at most. Most teams do not finish in one
sitting, and that is fine: your work is saved.

## Tips for a first pass

- **Be honest, not optimistic.** "Not assessed" is a better answer than a "verified"
  you cannot back up. The tools do not count "verified" without evidence anyway.
- **Start with what you know.** Sort out the easy answers first, then come back.
- **Link, do not paste.** Evidence should be a link or a file path. Never paste
  passwords, keys or customer data.
- **Coverage is not a grade.** It tells you how much is checked and proven. It does not
  say the application is secure.
- **AISVS covers the AI parts only.** Check the rest of the application against
  [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/).

## Next

- See a finished assessment: [ten-minute walkthrough](walkthrough.md).
- Find the requirements that matter most for your kind of application:
  [architecture profiles](../profiles/architectures/README.md).
- Understand a requirement: [developer guidance](developer-guidance.md).
- Every guide: [documentation index](README.md).
