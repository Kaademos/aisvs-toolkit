<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this
project follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- Install instructions use `pip install aisvs-toolkit`. `pipx` and `uv` are mentioned as
  alternatives in the command reference
- The README and glossary spell out how levels build on each other: Level 2 includes
  Level 1, and Level 3 includes Levels 1 and 2, with the running totals (79, 220, 282)

### Added

- Terminal screenshot in the README showing the install and the first commands, drawn
  from a recorded session against the package on PyPI

## [1.1.0] - 2026-12-24

Makes the toolkit easier to start with. Nothing that worked in 1.0.0 changes.

### Added

- Package on PyPI: `pipx install aisvs-toolkit`
- `aisvs init --ci circleci|github` also adds a CI check, and `--github-templates`
  adds the pull request checklist and the issue form. Asked as a question when run in
  a terminal. A file that already exists is never replaced
- [Start here](docs/start-here.md) page, [ten-minute walkthrough](docs/walkthrough.md)
  and [glossary](docs/glossary.md)
- Step-by-step portal setup, for one person and for a team, including hosting on GitHub
  Pages or an internal web server
- Portal screenshots in the documentation

### Changed

- README rebuilt around three ways to start: browser, spreadsheet and repository
- The starter kit's CI templates and all install instructions use PyPI and an exact
  version, instead of installing from GitHub by tag. The template variable is now
  `aisvs-toolkit-version` (CircleCI) and `AISVS_TOOLKIT_VERSION` (GitHub Actions).
  Copies you already made keep working
- The package's licence metadata now names every licence of the material inside it:
  Apache-2.0, CC BY-SA 4.0, CC0 1.0 and MIT. Version 1.0.0 named Apache-2.0 only. The
  licences themselves have not changed
- The README shown on PyPI has working links

### Fixed

- The portal and its guide said that data is kept "for this copy of the file only".
  That is wrong for Chrome and Edge when the portal is opened as a file from disk:
  those browsers keep one storage area for all local files, so another local web page
  could read it. The text is corrected, with advice to use a web address of its own
  for regular or team use. The portal's behaviour has not changed

## [1.0.0] - 2026-12-24

The first release. It was built in stages, shown by the headings below. The stage
numbers were never released separately. From this release on, the
[compatibility policy](docs/compatibility.md) applies.

### Stage v1.0.0: First stable release

#### Added

- [Compatibility policy](docs/compatibility.md): what stays the same between releases
  for file formats, commands, exit codes, exports, AISVS versions and Python versions
- Format version rule in every reader. A file with the same major format version and
  the same or an older minor version is read. A newer file is refused with a message
  asking to upgrade, instead of being read in part. The portal applies the same rule
  on import
- `aisvs schema`: lists the file formats and their versions, or prints the JSON Schema
  of one. The catalogue schema now ships inside the package
- Integration test that takes one assessment through the command line tool, the
  report, the JSON and CSV exports, the issue drafts, the workbook and the portal, and
  requires the same numbers from each
- CircleCI job that builds the package, installs it on its own and runs it outside the
  repository
- [Release guide](docs/releasing.md) for maintainers

#### Changed

- The starter kit's CI templates and all install instructions use the release tag
  `v1.0.0` instead of the `develop` branch
- The profile and evidence schemas accept any 1.x format version instead of exactly
  `1.0.0`, so that later 1.x releases can read today's files and add optional fields.
  The assessment schema, which accepted any version, now accepts 1.x only
- Package metadata: version 1.0.0, status "Production/Stable"

### Stage v0.6.0: Self-service portal

#### Added

- Portal (`portal/aisvs-portal-v1.01.html`): one HTML file that runs an assessment in
  the browser. Profile, scope, requirement-by-requirement assessment with the guidance,
  remediation plan, accepted risks, scorecard and checks
- Portfolio view: every application in one sortable table, with CSV export
- Import of `aisvs-assessment.yml` files and export in the same format, plus CSV, JSON
  and a backup of all applications
- No backend and no network access: the page's Content-Security-Policy blocks every
  request and allows only the code built into the file
- `aisvs portal` writes the file; `aisvs-portal build` and `check` maintain the copy in
  the repository
- CircleCI jobs that compare the portal's logic with the Python implementation and
  drive it in a real browser

#### Changed

- Third-party code for the first time: js-yaml 4.3.3 (MIT) is built into the portal to
  read YAML files. Licence text added under `LICENSES/MIT.txt`

### Review of stages v0.1.0 to v0.5.0

#### Changed

- Developer guidance: all 282 entries checked against the requirement text, and the MCP
  chapter against MCP specification revision 2026-07-28. 75 entries corrected
- Applicability questionnaire: ten questions instead of eight. The level hint now
  follows the typical use AISVS gives for each level and can suggest Level 2 or 3.
  C9 is suggested for review when MCP is used
- Architecture profiles: more risks and focus sections, taken from public OWASP and MCP
  sources

#### Added

- Review status for each guidance chapter (`review` in the chapter file). All chapters
  are marked Draft until a named practitioner reviews them
- "How we read the requirement" note (`interpretation`) on 49 entries whose requirement
  wording is open to more than one reading
- Requirements that apply to every AI application are named next to a chapter that may
  not apply as a whole (`check_anyway` in the questionnaire)
- "Further reading" links on each architecture profile (`references`)
- Statement of what AISVS itself says about scope, levels and scoring

#### Verified

- Workbook formulas recalculated in LibreOffice Calc: same results, no errors
- Mermaid diagrams rendered with the Mermaid command line tool
- Starter kit CircleCI steps run in the CircleCI Python image, installing from GitHub
- Starter kit GitHub Actions workflow checked with `actionlint`

### Stage v0.5.0: Security as code

#### Added

- `aisvs init`: create the profile and assessment files, from options or by answering
  questions in a terminal.
- `aisvs scope`: list the requirements in scope, with the architecture profile's focus
  sections first.
- `aisvs show`: explain one requirement using the developer guidance.
- `aisvs assess`: record results in the assessment file while keeping its comments and
  layout.
- `aisvs report`: Markdown report with coverage, verification methods, automated test
  results, gaps, accepted risks and validation findings.
- `aisvs export`: CSV, JSON or the Excel workbook.
- `aisvs diff`: compare two catalogue versions and mark requirements already assessed.
- pytest plugin shipped with the package: the `aisvs` marker links a test to
  requirements and `--aisvs-evidence` writes results per requirement.
- Evidence file format with a JSON Schema.
- `aisvs validate --evidence`: fails when a requirement is marked verified but a linked
  test is failing, and warns when a claimed automated test did not run.
- Documentation: command reference (`docs/cli.md`).

#### Changed

- The verification examples use the packaged pytest plugin. Their local `conftest.py`
  is removed.
- The marker now rejects IDs that are not active requirements, including retired ones.
- The evidence file has `schema_version`, `standard` and `tool` fields.

### Stage v0.4.0: Repository integration

#### Added

- Application profile file format (`security/aisvs-profile.yml`) with a JSON Schema.
- `aisvs` command with two subcommands:
  - `aisvs validate` checks the profile and assessment: schema, agreement between the
    two files, evidence for every "verified", a justification for every exclusion,
    expired or expiring accepted risks, gaps without a plan and overdue dates. It
    supports `--strict` and GitHub Actions annotations.
  - `aisvs issues` drafts one issue per failed or partial requirement, with the
    requirement text, the gap, suggested implementation and acceptance criteria.
- Starter kit (`starter-kit/`) to copy into an application repository: profile,
  assessment file, CircleCI job, GitHub Actions workflow, issue form and pull request
  template.
- The catalogue, questionnaire, guidance and profiles are now included in the Python
  package, so `aisvs` works when installed from GitHub without a clone.
- Starter kit templates are dedicated to the public domain under CC0 1.0, so adopters
  can copy them with no attribution. Licence text added to `LICENSES/`.
- Profile file for the worked example.
- Documentation: repository integration guide and starter kit page.

#### Changed

- Worked example: the retrieval permission gap is now recorded against `C5.2.2`, the
  requirement it describes, instead of `C5.2.3`. Totals are unchanged.

### Stage v0.3.0: Developer enablement

#### Added

- Developer guidance for all 282 active requirements of AISVS v1.01
  (`guidance/v1.01/`): what to build, why it matters, when it applies, how to test it
  and what evidence to keep. Labelled as toolkit guidance, not part of the standard.
- Generated guidance pages per chapter, an index, and `guidance.json` for tooling.
- `aisvs-guidance` command with `build`, `check` and `show <requirement>`.
- "Developer Guidance" sheet in the assessment workbook.
- Architecture profiles (`profiles/architectures/`): LLM application, RAG, agentic and
  MCP. Each has a diagram, trust boundaries, main risks, questionnaire answers, the
  sections to start with and a Level 1 checklist.
- Verification examples (`examples/verification/`): six runnable tests against a toy
  application with a fake model, a `@pytest.mark.aisvs` marker that links a test to a
  requirement, and an `--aisvs-evidence` option that writes results per requirement.
- JSON Schemas for guidance files and architecture profiles.
- Tests for guidance completeness, style rules, profiles, generated pages and the
  verification examples.
- CircleCI step that fails when guidance is incomplete or generated pages are stale.
- Documentation: developer guidance guide, guidance and profile folder pages, and
  guidance style rules in the contributing guide.

#### Changed

- The assessment workbook now has twelve sheets.
- README lists developer guidance as available and adds an "Understand a requirement"
  section.

### Stage v0.2.0: Assessment toolbox

#### Added

- Assessment workbook for Excel, Google Sheets and LibreOffice
  (`toolbox/excel/AISVS-Assessment-Toolbox-v1.01.xlsx`) with eleven sheets: instructions,
  application profile, applicability, self-assessment, scorecard, evidence register,
  remediation roadmap, risk exceptions, requirements reference, change log, and
  "About & License".
- Scorecard that reports evidence-backed verification coverage overall, by chapter and
  by level. "Verified" needs evidence and "Not applicable" needs a justification to
  count; accepted risks never change a status.
- Applicability questionnaire (`profiles/applicability.yaml`): eight questions that
  suggest which chapters to review. Labelled as toolkit guidance, not an OWASP rule.
- Assessment file format (YAML) with a JSON Schema, and Python scoring rules that match
  the workbook formulas.
- `aisvs-toolbox` command with `build` (blank workbook, or filled in from an assessment
  file) and `check`.
- Worked example: `examples/customer-support-assistant/`.
- Tests that calculate the workbook formulas with an independent engine and compare the
  result with the Python scoring.
- Documentation: assessment toolbox user guide, assessment file format, Google Sheets
  instructions, examples and profiles pages.
- CircleCI step that fails when the committed workbooks are out of date.

#### Changed

- README quick start now leads with the assessment workbook.

### Stage v0.1.0: Project foundation

#### Added

- Requirements catalogue for OWASP AISVS v1.01 in JSON, YAML and CSV: 282 active
  requirements across 12 core chapters and Appendix C, plus one identifier that upstream
  retired (`C10.2.6`).
- Vendored copy of the upstream AISVS v1.01 chapters, pinned to commit
  `3ae3af45c363467b8ad823ef79219236e67ca22f` with SHA-256 checksums.
- JSON Schema for the catalogue (`catalog/schema/catalog.schema.json`).
- `aisvs-catalog` maintenance command with `fetch`, `build` and `check`.
- Test suite for the parser and the committed catalogue.
- CircleCI pipeline (`.circleci/config.yml`): lint, format check, tests on Python 3.11
  and 3.13, catalogue freshness check, licence metadata check and Markdown lint.
- Dependabot configuration for Python dependencies.
- Documentation: getting started, catalogue format, and maintaining the catalogue.
- Community files: contributing guide, code of conduct, security policy, issue and pull
  request templates, roadmap.
- Component-based licensing: Apache-2.0 for software, CC BY-SA 4.0 for content and
  AISVS-derived material. Explained in `LICENSING.md`, with attribution in `NOTICE`.
- [REUSE 3.3](https://reuse.software/spec-3.3/) compliance: SPDX headers on source and
  documentation files, `REUSE.toml` for data files, licence texts in `LICENSES/`, and a
  `reuse lint` check in CI.
- Licence and provenance metadata inside the catalogue files, including the upstream
  copyright notice.
- `.gitignore` covering local environments, caches, secrets, editor and operating system
  files, and local assessment working files.

#### Changed

- Rewrote the README around what is available today and how to use it.

[Unreleased]: https://github.com/Kaademos/aisvs-toolkit/compare/v1.1.0...develop
[1.1.0]: https://github.com/Kaademos/aisvs-toolkit/releases/tag/v1.1.0
[1.0.0]: https://github.com/Kaademos/aisvs-toolkit/releases/tag/v1.0.0
