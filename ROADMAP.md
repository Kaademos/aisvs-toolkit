<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Roadmap

AISVS Toolkit is built in small releases. Each one is useful by itself, and later ones
build on the same requirements catalogue.

This is a plan, not a promise. Dates are deliberately left out.

Work is merged on the `develop` branch as each stage is completed. The first tagged
release will be v1.0.0; until then, the version numbers below mark stages of work.

## Where we are

| Release | Theme | Status |
| --- | --- | --- |
| v0.1.0 | Project foundation | Complete |
| v0.2.0 | Assessment toolbox | Complete |
| v0.3.0 | Developer enablement | Complete |
| v0.4.0 | Repository integration | Next |
| v0.5.0 | Security as code | Planned |
| v0.6.0 | Self-service portal | Planned |
| v1.0.0 | First stable release | Planned |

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

- [ ] Application profile file (`security/aisvs-profile.yml`) and its schema
- [ ] Issue templates for failed or partial requirements
- [ ] Reusable CI configuration for adopting teams: CircleCI first, then GitHub Actions.
      This repository itself runs no GitHub Actions
- [ ] Pull request template

### v0.5.0: Security as code

- [ ] `aisvs` command line tool (`init`, `scope`, `assess`, `validate`, `report`,
      `export`, `diff`)
- [ ] Clear separation of automated evidence and manually reviewed evidence
- [ ] Mapping of example tests to exact requirements

### v0.6.0: Self-service portal

- [ ] Local-first, browser-based assessment (no backend required)
- [ ] Portfolio view across applications

### v1.0.0: First stable release

- [ ] All modules integrated, documented and tested
- [ ] Stable file formats with a documented compatibility policy

## Following new AISVS releases

The toolkit pins a released AISVS version (currently v1.01). AISVS 1.02 is in development
upstream. When it is released, a new catalogue will be added next to the existing one;
the v1.01 files will not change. See
[maintaining the catalogue](docs/maintaining-the-catalogue.md).

## Suggesting changes

Open a [feature request](https://github.com/Kaademos/aisvs-toolkit/issues/new/choose) to
propose something for the roadmap.
