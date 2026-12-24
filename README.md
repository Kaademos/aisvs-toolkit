<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# AISVS Toolkit

<div align="center">

[![CircleCI](https://dl.circleci.com/status-badge/img/gh/Kaademos/aisvs-toolkit/tree/main.svg?style=shield)](https://dl.circleci.com/status-badge/redirect/gh/Kaademos/aisvs-toolkit/tree/main)
[![AISVS version](https://img.shields.io/badge/OWASP%20AISVS-v1.01-blue)](https://github.com/OWASP/AISVS/tree/v1.01/1.01/en)
[![Release](https://img.shields.io/badge/release-v1.0.0-brightgreen)](CHANGELOG.md)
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
can use directly: an assessment workbook, plain-English guidance for developers, data
files and checks that run in your own repository.

> [!NOTE]
> This is an independent community project. It is **not** an official OWASP project and
> is not endorsed by OWASP. It complements the official standard and does not replace it.

## What is available today

Version 1.0.0 is the first stable release. Its file formats and commands are covered by
a [compatibility policy](docs/compatibility.md).

| Module | What it gives you | Status |
| --- | --- | --- |
| [Assessment toolbox](docs/assessment-toolbox.md) | Workbook for Excel and Google Sheets with applicability questionnaire, evidence tracking and scorecard | **Available** |
| [Requirements catalogue](catalog/README.md) | Every AISVS v1.01 requirement as JSON, YAML and CSV | **Available** |
| [Developer guidance](docs/developer-guidance.md) | For each requirement: what to build, why, how to test it and what evidence to keep. Plus architecture profiles and verification examples | **Available** |
| [Starter kit for your repository](docs/repository-integration.md) | Application profile, a CI check for CircleCI and GitHub Actions, issue drafts for gaps, and a pull request checklist | **Available** |
| [`aisvs` command line tool](docs/cli.md) | Create, scope, record, check, report on and export an assessment, and compare AISVS versions. Keeps automated test results apart from reviewed status | **Available** |
| [Self-service portal](docs/portal.md) | One HTML file that runs an assessment in your browser, with no server, and shows all your applications side by side | **Available** |

See the [roadmap](ROADMAP.md) for details.

## Quick start: assess your application

You do not need to install anything.

1. Download the workbook:
   [`AISVS-Assessment-Toolbox-v1.01.xlsx`](toolbox/excel/AISVS-Assessment-Toolbox-v1.01.xlsx).
   For Google Sheets, follow [these steps](toolbox/google-sheets/README.md).
2. **Application Profile** sheet: describe the application and choose a target level.
3. **Applicability** sheet: answer ten yes/no questions to see which chapters to
   review.
4. **Self-Assessment** sheet: set a status and link evidence for each requirement.
   The **Developer Guidance** sheet explains each one in plain English.
5. **Scorecard** sheet: read your verification coverage and remaining gaps.

The [user guide](docs/assessment-toolbox.md) explains each step. To see a finished
assessment first, open the [worked example](examples/README.md).

The scorecard reports **coverage backed by evidence** (verified ÷ applicable
requirements). It is not a maturity score, and an accepted risk never counts as a pass.

## Understand a requirement

Not sure what a requirement asks for, or how to prove you meet it? The
[developer guidance](docs/developer-guidance.md) answers five questions for every
requirement: what to build, why it matters, when it applies, how to test it and what
evidence to keep.

- **Browse it** by chapter in [`guidance/v1.01/`](guidance/v1.01/README.md).
- **Start from your architecture.** Pick a profile and work through its Level 1
  checklist: [LLM application](profiles/architectures/llm-application.md),
  [RAG](profiles/architectures/rag.md), [agentic](profiles/architectures/agentic.md) or
  [MCP](profiles/architectures/mcp.md).
- **Copy a test.** The [verification examples](examples/verification/README.md) show how
  to check a requirement with an automated test and keep the result as evidence.

The guidance is written by this project. It is not part of OWASP AISVS and does not
replace the requirement text.

## Add AISVS to your repository

Once the first assessment is done, keep it next to the code so it stays current.

1. Copy the [starter kit](starter-kit/README.md) into your repository: a short profile
   of the application, an assessment file and a CI job.
2. CI runs `aisvs validate` on every change. It fails when a requirement is marked
   verified without evidence, an exclusion has no reason, the two files disagree or an
   accepted risk has expired.
3. `aisvs issues` drafts an issue for every failed or partial requirement, with the
   requirement text and acceptance criteria.

The [repository integration guide](docs/repository-integration.md) walks through each
step. The check looks at the integrity of your records. It does not set a pass mark.

## Assess in the browser

Download [`portal/aisvs-portal-v1.01.html`](portal/aisvs-portal-v1.01.html) and open
it. It is one file with no server. It walks you through the profile, scope, each
requirement and the scorecard, and lists all your applications side by side. Nothing is
uploaded: your answers stay in your browser until you download them. See the
[portal guide](docs/portal.md).

## Work from the command line

```bash
pipx install "git+https://github.com/Kaademos/aisvs-toolkit@v1.0.0"

aisvs init --name my-app --owner "My team" --architecture rag   # create the files
aisvs scope --level 1                                           # what to review first
aisvs show C2.1.4                                               # what a requirement means
aisvs assess C2.1.4 --status verified --evidence tests/test_limits.py
aisvs validate                                                  # the check CI runs
aisvs report --output aisvs-report.md
```

Link your tests to requirements with `@pytest.mark.aisvs("C2.1.4")` and the report shows
test results next to the status a person recorded. A passing test never marks a
requirement as verified by itself. See the [command reference](docs/cli.md).

## Use the requirements catalogue

Building your own tooling? The requirements are available as data:

| Format | File | Good for |
| --- | --- | --- |
| CSV | [`catalog/csv/aisvs-v1.01.csv`](catalog/csv/aisvs-v1.01.csv) | Spreadsheets, quick filtering |
| JSON | [`catalog/json/aisvs-v1.01.json`](catalog/json/aisvs-v1.01.json) | Scripts and integrations |
| YAML | [`catalog/yaml/aisvs-v1.01.yaml`](catalog/yaml/aisvs-v1.01.yaml) | Configuration-style tooling |

The catalogue contains 282 active requirements: 213 in the 12 core chapters and 69 in
Appendix C (AI-assisted secure coding).

For example, list every Level 1 requirement for agents (chapter C9) with
[`jq`](https://jqlang.org/):

```bash
jq -r '.chapters[] | select(.id == "C9") | .sections[].requirements[]
       | select(.level == 1) | "\(.versioned_id)  \(.description)"' \
  catalog/json/aisvs-v1.01.json
```

```text
v1.01-C9.1.1  Verify that per-tool quotas and timeouts (e.g., CPU, memory, disk, egress, and execution time) are enforced by the runtime.
v1.01-C9.1.2  Verify that per-execution budgets (e.g., max recursion depth, token use, and monetary spend) are enforced by the runtime.
...
```

More examples are in the [getting started guide](docs/getting-started.md).

## Which requirements apply to my team?

AISVS has three verification levels. Each level includes the one below it.

| Level | Meant for | Active requirements at this level (core chapters + Appendix C) |
| :---: | --- | :---: |
| 1 | Every AI application, including internal and low-risk tools | 79 |
| 2 | Production systems, sensitive data, consequential decisions | 141 more |
| 3 | High-assurance and safety-critical systems | 62 more |

Two points that often cause confusion:

- **AISVS sits on top of ASVS.** It covers the AI-specific parts of your application.
  Verify the rest of the application against
  [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/)
  at the same level.
- **Using an AI coding assistant does not make your application an "AI application".**
  If your developers use AI tools but the product has no AI features, look at
  Appendix C (`AC.*` requirements) rather than the core chapters.

## Documentation

| I want to... | Read |
| --- | --- |
| Assess an application in the browser | [Portal](docs/portal.md) |
| Assess an application with the workbook | [Assessment toolbox](docs/assessment-toolbox.md) |
| Use the workbook in Google Sheets | [Google Sheets instructions](toolbox/google-sheets/README.md) |
| See a finished assessment | [Examples](examples/README.md) |
| Understand what a requirement means and how to test it | [Developer guidance](docs/developer-guidance.md) |
| Find where to start for my kind of application | [Architecture profiles](profiles/architectures/README.md) |
| Write an automated test for a requirement | [Verification examples](examples/verification/README.md) |
| Keep an assessment in my repository and check it in CI | [Repository integration](docs/repository-integration.md) |
| Copy the profile, CI and issue templates | [Starter kit](starter-kit/README.md) |
| Use the `aisvs` command, link tests to requirements, write a report | [Command reference](docs/cli.md) |
| Know every field of the assessment file | [Assessment file format](docs/assessment-file.md) |
| Use the requirements as data | [Getting started with the catalogue](docs/getting-started.md) |
| Understand every field in the data files | [Catalogue format](docs/catalogue-format.md) |
| Know what I may do with the files | [Licensing](LICENSING.md) |
| Update the catalogue to a new AISVS release | [Maintaining the catalogue](docs/maintaining-the-catalogue.md) |
| See what is coming next | [Roadmap](ROADMAP.md) |
| Contribute | [Contributing guide](CONTRIBUTING.md) |
| Report a vulnerability | [Security policy](SECURITY.md) |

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
