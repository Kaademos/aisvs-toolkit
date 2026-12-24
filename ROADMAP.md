<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Roadmap

AISVS Toolkit is built in small releases. Each one is useful by itself, and later ones
build on the same requirements catalogue.

This is a plan, not a promise. Dates are deliberately left out.

v1.0.0 is the first tagged release. The earlier version numbers below mark the stages
of work that led to it; they were never released separately. From here on the project
follows its [compatibility policy](docs/compatibility.md).

## Where we are

| Release | Theme | Status |
| --- | --- | --- |
| v0.1.0 | Project foundation | Complete |
| v0.2.0 | Assessment toolbox | Complete |
| v0.3.0 | Developer enablement | Complete |
| v0.4.0 | Repository integration | Complete |
| v0.5.0 | Security as code | Complete |
| v0.6.0 | Self-service portal | Complete |
| v1.0.0 | First stable release | Complete |
| v1.1.0 | Easier to adopt | Complete |

## Releases in detail

### v0.1.0: Project foundation

- [x] Requirements catalogue for AISVS v1.01 in JSON, YAML and CSV
- [x] Catalogue pinned to an exact upstream commit, with checksums
- [x] JSON Schema for the catalogue
- [x] Component-based licensing (Apache-2.0 software, CC BY-SA 4.0 content) with
      attribution, following the REUSE specification
- [x] Project documentation, contribution guide and security policy
- [x] Continuous integration on CircleCI (lint, tests, catalogue freshness check,
      licence check)

### v0.2.0: Assessment toolbox

A self-assessment workbook in the spirit of the OWASP SAMM toolbox.

- [x] Assessment data model (statuses, evidence, owners, exceptions) with a JSON Schema
- [x] Applicability questionnaire that suggests which chapters to review first
- [x] Excel workbook generated from the catalogue
- [x] Google Sheets support: the same workbook, with import instructions
- [x] Scorecard that reports evidence-backed verification coverage
- [x] "About & License" sheet in every workbook, so licence and attribution travel
      with the file
- [x] One worked example
- [x] Tests that check the workbook formulas against the Python scoring rules

The scorecard reports **coverage** (verified ÷ applicable requirements). It is not a
maturity score, and a high percentage does not by itself mean a level has been achieved.

### v0.3.0: Developer enablement

- [x] Plain-English guidance for all 282 active requirements: what to build, why it
      matters, when it applies, how to test it and what evidence to keep
- [x] Guidance published as pages per chapter, as JSON and through
      `aisvs-guidance show`
- [x] "Developer Guidance" sheet in the assessment workbook
- [x] Architecture profiles (LLM application, RAG, agentic, MCP) with a Level 1
      checklist each
- [x] Verification examples: six runnable tests linked to requirements, with an
      evidence summary

The guidance is a first edition written by this project. Review by practitioners and
by the AISVS community is welcome and will continue in later stages.

### v0.4.0: Repository integration

A [starter kit](starter-kit/README.md) that a team copies into its own repository.

- [x] Application profile file (`security/aisvs-profile.yml`) and its schema
- [x] `aisvs validate`: checks the profile and assessment for integrity problems, for
      use in CI
- [x] CI templates for adopting teams: CircleCI and GitHub Actions. This repository
      itself runs no GitHub Actions, so the GitHub template is checked for syntax only
- [x] `aisvs issues`: drafts an issue for each failed or partial requirement, plus an
      issue form for writing one by hand
- [x] Pull request template with an AI security checklist
- [x] The toolkit's data ships inside the Python package, so the command works without
      a clone

Not included: a CircleCI orb and a reusable GitHub workflow. Both need publishing under
an account. The templates pin a release tag instead.

### v0.5.0: Security as code

- [x] `aisvs` commands: `init`, `scope`, `show`, `assess`, `report`, `export` and
      `diff`, next to `validate` and `issues` from v0.4.0
- [x] Automated evidence kept apart from reviewed status: test results live in an
      evidence file, a passing test never changes a status, a failing test contradicts
      "verified"
- [x] Tests mapped to exact requirements with a pytest marker that ships with the
      package and rejects unknown or retired IDs
- [x] Evidence file format with a JSON Schema, so other test runners can write it

Not included: a command that runs your tests for you. Your test runner does that; the
evidence file is the interface. Ready-made adapters for other tools are not included
either.

### v0.6.0: Self-service portal

- [x] Local-first, browser-based assessment (no backend required)
- [x] Portfolio view across applications

The portal is a single HTML file with no server. Shared editing, accounts and a hosted
service are deliberately left out: they would need a backend, and the repository is the
place to share and review an assessment.

### v1.0.0: First stable release

- [x] All modules integrated, documented and tested: one assessment is taken through
      the command line tool, the report, the exports, the workbook and the portal in an
      automated test, and all must give the same numbers
- [x] Stable file formats with a documented
      [compatibility policy](docs/compatibility.md): every format carries a version,
      and the tools refuse a file they cannot read correctly instead of guessing
- [x] `aisvs schema` prints the JSON Schema of each format
- [x] Starter kit and install instructions pin the release tag
- [x] The package is built and installed in CI on every change

### v1.1.0: Easier to adopt

- [x] Package on PyPI: `pipx install aisvs-toolkit`
- [x] `aisvs init --ci circleci|github` sets up the profile, the assessment and the CI
      check in one command, and `--github-templates` adds the checklist and issue form
- [x] README rebuilt around three ways to start: browser, spreadsheet, repository
- [x] [Start here](docs/start-here.md) page, [ten-minute walkthrough](docs/walkthrough.md)
      and [glossary](docs/glossary.md), written for people new to AISVS
- [x] Step-by-step portal setup, including how a team hosts its own copy

Not included: a hosted copy of the portal. This project has nowhere to host one.
Hosting your own takes a few minutes; see the [portal guide](docs/portal.md#set-it-up-for-a-team).

## Later

Not scheduled. Ideas that have come up while building:

- Security practitioner sign-off of the guidance, chapter by chapter (every chapter is
  marked Draft today)
- AISVS 1.02 when it is released upstream
- Evidence adapters for test runners other than pytest
- A CircleCI orb and a reusable GitHub workflow

## Following new AISVS releases

The toolkit pins a released AISVS version (currently v1.01). AISVS 1.02 is in development
upstream. When it is released, a new catalogue will be added next to the existing one;
the v1.01 files will not change. See
[maintaining the catalogue](docs/maintaining-the-catalogue.md).

## Suggesting changes

Open a [feature request](https://github.com/Kaademos/aisvs-toolkit/issues/new/choose) to
propose something for the roadmap.
