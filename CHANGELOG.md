<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this
project follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

Work towards **v0.1.0: Project foundation**.

### Added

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

### Changed

- Rewrote the README around what is available today and how to use it.

[Unreleased]: https://github.com/Kaademos/aisvs-toolkit/commits/develop
