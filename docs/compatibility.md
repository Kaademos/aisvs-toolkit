<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Compatibility policy

This page says what you can rely on when you upgrade AISVS Toolkit, and what may change.
It applies from version 1.0.0.

## Three version numbers

They are separate, and they change for different reasons.

| Number | Example | What it is |
| --- | --- | --- |
| Toolkit version | `1.0.0` | The release of AISVS Toolkit. Shown by `aisvs --version` |
| Format version | `schema_version: "1.0.0"` | The version of one file format. Written inside each file |
| AISVS version | `1.01` | The OWASP AISVS release the requirements come from. Written inside each file as `standard.version` |

## What a release may change

AISVS Toolkit follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

| Release | Example | May contain |
| --- | --- | --- |
| Patch | 1.0.0 to 1.0.1 | Bug fixes and corrections. Nothing you rely on changes |
| Minor | 1.0.0 to 1.1.0 | New commands, options, optional fields, checks that report warnings, and new AISVS versions. Existing files and scripts keep working |
| Major | 1.x to 2.0.0 | Changes that can break existing files or scripts. The changelog explains how to move over |

One exception: a fix for a security problem, or for a requirement that does not match
the pinned AISVS text, may be released as a patch even if it changes behaviour. The
changelog will say so.

## What is covered

These are the stable interface. They change only as the table above allows.

- **The file formats** listed [below](#file-formats).
- **The `aisvs` command**: the command names, their options and the
  [exit codes](cli.md#exit-codes).
- **The codes of `aisvs validate` findings**, such as `verified-without-evidence`. A
  minor release may add new codes as warnings. A new check that reports an error is a
  major change, because it could fail a build that passed before.
- **The pytest integration**: the `aisvs` marker and the `--aisvs-evidence` option.
- **Exports**: the column names of the CSV export and the keys of the JSON export. New
  columns and keys may be added. Read columns by name, not by position.
- **The scoring rules**: evidence-backed coverage is verified requirements divided by
  applicable requirements; "verified" counts only with evidence; "not applicable"
  counts only with a reason; an excluded chapter counts only with a justification; an
  accepted risk never changes a status.
- **Requirement identifiers and catalogue file paths**, for example `C2.1.4`,
  `v1.01-C2.1.4` and `catalog/json/aisvs-v1.01.json`.
- **The portal**: it reads and writes the assessment file format. A newer 1.x portal
  opened from the same place reads what an older 1.x portal saved in the browser, and
  restores its backups.

## What is not covered

These may change in any release.

- **The Python modules.** `aisvs_toolkit` is not a library with a stable API. Use the
  command line and the files. If you import from it, pin an exact version.
- **Wording**: guidance text, report text, messages, issue drafts and the workbook's
  instructions. Do not parse them in scripts; use the JSON export.
- **The workbook layout**: sheet order, cell positions and formulas.
- **The guidance content.** It is our reading of each requirement, not part of AISVS,
  and it improves over time. Every chapter is marked Draft until a named security
  practitioner signs it off. See
  [how the guidance is written and reviewed](developer-guidance.md#how-the-guidance-is-written-and-reviewed).
- **The applicability questionnaire.** Questions and chapter suggestions may be
  refined. A capability your files already use will not be removed in a minor release.
- **The maintainer commands** `aisvs-catalog`, `aisvs-guidance`, `aisvs-toolbox` and
  `aisvs-portal`, and everything used to build this repository.

The requirement text itself is never reworded by this project. It changes only when
OWASP publishes a new AISVS version.

## File formats

| Format | Version | Schema | Guide |
| --- | :---: | --- | --- |
| Assessment file, `security/aisvs-assessment.yml` | 1.0.0 | `aisvs schema assessment` | [Assessment file](assessment-file.md) |
| Application profile, `security/aisvs-profile.yml` | 1.0.0 | `aisvs schema profile` | [Repository integration](repository-integration.md) |
| Automated evidence file | 1.0.0 | `aisvs schema evidence` | [The `aisvs` command](cli.md#the-evidence-file) |
| Requirements catalogue (JSON, YAML, CSV) | 1.0.0 | `aisvs schema catalog` | [Catalogue format](catalogue-format.md) |
| Guidance data, `guidance/v1.01/guidance.json` | 1.0.0 | `aisvs schema guidance` | [Developer guidance](developer-guidance.md) |
| Architecture profile | 1.0.0 | `aisvs schema architecture-profile` | [Architecture profiles](../profiles/architectures/README.md) |

`aisvs schema` lists the versions your installed copy understands.

### How format versions change

- **Patch** (1.0.0 to 1.0.1): the description changes, the files do not.
- **Minor** (1.0 to 1.1): something optional is added, for example a new optional
  field. Every 1.0 file is still a valid 1.1 file.
- **Major** (1.x to 2.0): a field is removed or renamed, or its meaning changes.

### What the tools do with a file

| The file's format version is | The tool |
| --- | --- |
| The same major version, and the same or an older minor version | Reads it |
| The same major version, but a newer minor version | Stops and asks you to upgrade AISVS Toolkit |
| A different major version | Stops and explains |

The tools stop on a newer file on purpose. A newer file may hold fields an older tool
does not understand, and a security record that is half read is worse than one that is
not read. Upgrading the toolkit fixes it.

In practice:

- **Upgrading the toolkit never requires you to edit your files** within a major
  version. Files written for 1.0 are read by every 1.x release.
- **Upgrade the tool before the files.** If one team starts using a field added in
  format 1.1, everyone who reads those files needs a toolkit release that knows 1.1.
  That includes CI and the portal.
- The tools do not change `schema_version` in a file you already have.

## AISVS versions

- This release holds AISVS 1.01, pinned to an exact upstream commit.
- A new AISVS version is added in a minor release, next to the existing one. The files
  for an existing version do not change, except to correct a difference from the
  official text. Such a correction is listed in the changelog.
- Support for an AISVS version is removed only in a major release.
- An assessment stays on the AISVS version it names until you move it.
  [`aisvs diff`](cli.md#aisvs-diff) shows what changed between two versions.

## Python versions

AISVS Toolkit 1.0 needs Python 3.11 or newer. Support for a Python version that has
reached its end of life may be dropped in a minor release, and the changelog will say
so.

## Removing something

Before something covered by this policy is removed:

1. It is marked as deprecated in the changelog and the documentation.
2. Where possible, the tool prints a warning when it is used.
3. It keeps working until the next major release.

## Which releases get fixes

Only the latest release receives fixes, including security fixes. See the
[security policy](../SECURITY.md).

## Checking what you have

```bash
aisvs --version     # toolkit version
aisvs schema        # format versions this copy reads and writes
```
