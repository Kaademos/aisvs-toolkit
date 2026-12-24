<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# AISVS Toolkit

<div align="center">

[![CircleCI](https://dl.circleci.com/status-badge/img/gh/Kaademos/aisvs-toolkit/tree/main.svg?style=shield)](https://dl.circleci.com/status-badge/redirect/gh/Kaademos/aisvs-toolkit/tree/main)
[![AISVS version](https://img.shields.io/badge/OWASP%20AISVS-v1.01-blue)](https://github.com/OWASP/AISVS/tree/v1.01/1.01/en)
[![PyPI](https://img.shields.io/pypi/v/aisvs-toolkit)](https://pypi.org/project/aisvs-toolkit/)
[![Code licence](https://img.shields.io/badge/code%20licence-Apache%202.0-blue)](LICENSES/Apache-2.0.txt)
[![Content licence](https://img.shields.io/badge/content%20licence-CC%20BY--SA%204.0-green)](LICENSES/CC-BY-SA-4.0.txt)
[![REUSE 3.3](https://img.shields.io/badge/REUSE-3.3%20checked%20in%20CI-brightgreen)](LICENSING.md#how-licences-are-recorded)

</div>

<div align="center">

**Practical tools that help development teams adopt the
[OWASP AI Security Verification Standard (AISVS)](https://github.com/OWASP/AISVS).**

</div>

AISVS is a list of testable security requirements for applications that use AI. It is
thorough, but it ships as a PDF and Markdown. AISVS Toolkit turns it into things a team
can use directly: a guided assessment in your browser or a spreadsheet, plain-English
guidance for each requirement, and a check that runs in your own repository.

> [!NOTE]
> This is an independent community project. It is **not** an official OWASP project and
> is not endorsed by OWASP. It complements the official standard and does not replace it.

## Pick a way to start

You do not need to read the standard first. Choose the path that fits how your team
works. Each takes a few minutes, and you can switch later because all three use the
same file format.

| I want to... | Use | Needs |
| --- | --- | --- |
| Try it now, with nothing to install | [The portal](#1-in-your-browser) | A web browser |
| Work in a spreadsheet with my team | [The workbook](#2-in-a-spreadsheet) | Excel or Google Sheets |
| Keep the assessment next to my code and check it automatically | [The `aisvs` command](#3-in-your-repository) | Python 3.11 or newer |

New to AISVS? The [start here guide](docs/start-here.md) explains the idea in one page,
and the [ten-minute walkthrough](docs/walkthrough.md) shows a finished assessment.

### 1. In your browser

1. Download [`aisvs-portal-v1.01.html`](portal/aisvs-portal-v1.01.html) (open the link,
   then choose **Download raw file**).
2. Double-click the file. It opens in your browser.
3. Choose **New application** and follow the four steps.

![The portal listing three applications with their coverage](docs/images/portal-portfolio.png)

Nothing is uploaded. Your answers stay in your browser until you download them. The
[portal guide](docs/portal.md) covers every step, including how to set it up for a
whole team.

### 2. In a spreadsheet

1. Download
   [`AISVS-Assessment-Toolbox-v1.01.xlsx`](toolbox/excel/AISVS-Assessment-Toolbox-v1.01.xlsx).
   For Google Sheets, follow [these steps](toolbox/google-sheets/README.md).
2. Fill in the **Application Profile** and **Applicability** sheets.
3. Set a status and link evidence for each requirement on the **Self-Assessment** sheet.
4. Read your result on the **Scorecard** sheet.

The [workbook guide](docs/assessment-toolbox.md) explains each sheet.

### 3. In your repository

```bash
pip install aisvs-toolkit

aisvs init --ci circleci     # asks a few questions, then creates the files
aisvs scope                  # what to review first
aisvs show C2.1.4            # what one requirement means and how to test it
aisvs assess C2.1.4 --status verified --evidence tests/test_limits.py
aisvs validate               # the same check your CI now runs
```

![A terminal session: pip install aisvs-toolkit, then aisvs init, aisvs show and aisvs validate](docs/images/terminal-quickstart.png)

`aisvs init` creates a short profile of your application, an assessment file and a CI
check. Use `--ci github` for GitHub Actions. The
[repository guide](docs/repository-integration.md) walks through it, and the
[command reference](docs/cli.md) lists everything else, such as reports and linking
tests to requirements.

## What you get

| Part | What it does |
| --- | --- |
| [Portal](docs/portal.md) | Runs an assessment in your browser and shows all your applications side by side |
| [Workbook](docs/assessment-toolbox.md) | The same assessment in Excel or Google Sheets |
| [`aisvs` command](docs/cli.md) | Creates, checks and reports on an assessment kept in your repository |
| [Developer guidance](docs/developer-guidance.md) | For every requirement: what to build, why, how to test it and what evidence to keep |
| [Architecture profiles](profiles/architectures/README.md) | Where to start for an LLM application, RAG, agents or MCP |
| [Verification examples](examples/verification/README.md) | Automated tests linked to requirements, to copy |
| [Requirements catalogue](catalog/README.md) | Every AISVS v1.01 requirement as JSON, YAML and CSV, for your own tooling |

Version 1.0.0 was the first stable release. The
[compatibility policy](docs/compatibility.md) says what stays the same when you upgrade.

## How a result is counted

- A requirement counts as **verified** only when you link evidence.
- **Not applicable** counts only with a reason.
- The score is **evidence-backed coverage**: verified requirements divided by the
  requirements that apply to you. AISVS itself defines no score, and coverage does not
  mean the application is secure.
- An accepted risk never turns a failed requirement into a pass.

The guidance is written by this project. It is not part of OWASP AISVS and never
replaces the requirement text, which is shown unchanged.

## Which level should we aim for?

AISVS has three levels, and each one builds on the levels before it. Level 2 includes
everything in Level 1. Level 3 includes everything in Levels 1 and 2.

| Level | Meant for | Requirements |
| :---: | --- | :---: |
| 1 | Every AI application, including internal and low-risk tools | 79 |
| 2 | Production systems, sensitive data, consequential decisions | The 79 of Level 1, plus 141 more (220) |
| 3 | High-assurance and safety-critical systems | The 220 of Level 2, plus 62 more (282) |

Start with Level 1. The tools suggest a level from your answers, and you make the
choice.

Two points that often cause confusion:

- **AISVS sits on top of ASVS.** It covers the AI-specific parts of your application.
  Verify the rest against
  [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/)
  at the same level.
- **Using an AI coding assistant does not make your product an "AI application".** If
  your developers use AI tools but the product has no AI features, look at Appendix C
  (`AC.*` requirements) only.

## Documentation

| I want to... | Read |
| --- | --- |
| Understand the idea in one page | [Start here](docs/start-here.md) |
| See a finished assessment in ten minutes | [Walkthrough](docs/walkthrough.md) |
| Look up a word | [Glossary](docs/glossary.md) |
| Find every other guide | [Documentation index](docs/README.md) |
| Know what I may do with the files | [Licensing](LICENSING.md) |
| See what changed or what is planned | [Changelog](CHANGELOG.md), [roadmap](ROADMAP.md) |
| Contribute or report a vulnerability | [Contributing guide](CONTRIBUTING.md), [security policy](SECURITY.md) |

## Principles

- **Developer-first.** Guidance is written for the people who build the system.
- **Evidence over opinion.** A requirement counts as verified only when there is evidence.
- **Faithful to the standard.** Requirement wording is never changed. Our own guidance is
  always kept separate and labelled as ours.
- **Pinned versions.** Everything refers to an exact AISVS release, such as `v1.01-C9.1.1`.
- **Automate where it is honest to do so.** Some requirements need human review, and the
  toolkit says so instead of claiming a pass.

## Contributing

Contributions are welcome. Please read the [contributing guide](CONTRIBUTING.md) and the
[code of conduct](CODE_OF_CONDUCT.md) first. Changes are recorded in the
[changelog](CHANGELOG.md).

## Licence

Licensing is by component. Each file has one licence:

| Material | Licence |
| --- | --- |
| Software: code, tests, CI configuration, schemas | [Apache License 2.0](LICENSES/Apache-2.0.txt) |
| Starter kit templates you copy into your own repository | [CC0 1.0](LICENSES/CC0-1.0.txt): no attribution needed |
| Content: the workbook, the requirements catalogue, developer guidance, profiles, documentation, and anything containing AISVS text | [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt) |

AISVS requirement text is © The AISVS Project and is used under CC BY-SA 4.0, the licence
of the standard itself. Using the toolkit inside your organisation does not require you
to publish your assessments.

GitHub's sidebar shows only the software licence. [LICENSING.md](LICENSING.md) explains the
full picture, and [NOTICE](NOTICE) carries the attribution.
