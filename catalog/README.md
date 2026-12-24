<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# AISVS requirements catalogue

The requirements of [OWASP AISVS](https://github.com/OWASP/AISVS) as data files, so that
spreadsheets, scripts and tools can all read from the same source.

| | |
| --- | --- |
| AISVS version | 1.01 (latest stable release) |
| Upstream source | [`OWASP/AISVS` tag `v1.01`](https://github.com/OWASP/AISVS/tree/v1.01/1.01/en), commit `3ae3af45c363467b8ad823ef79219236e67ca22f` |
| Active requirements | 282 (213 in core chapters C1 to C12, 69 in Appendix C) |
| By level | Level 1: 79, Level 2: 141, Level 3: 62 |
| Retired identifiers | 1 (`C10.2.6`, kept and marked `removed`) |
| Licence | [CC BY-SA 4.0](../LICENSES/CC-BY-SA-4.0.txt). Requirement text © 2025-2026 The AISVS Project |

## Files

| Path | Contents |
| --- | --- |
| [`json/aisvs-v1.01.json`](json/aisvs-v1.01.json) | Full catalogue, nested: chapters → sections → requirements |
| [`yaml/aisvs-v1.01.yaml`](yaml/aisvs-v1.01.yaml) | Same content as the JSON file |
| [`csv/aisvs-v1.01.csv`](csv/aisvs-v1.01.csv) | One row per requirement |
| [`schema/catalog.schema.json`](schema/catalog.schema.json) | JSON Schema for the JSON and YAML files (Apache-2.0) |
| [`sources/v1.01/`](sources/v1.01/) | Exact copies of the upstream Markdown, with checksums in `SOURCE.json` |

If you share these files, keep the attribution. [Licensing](../LICENSING.md) explains how.

## What is included

- **Core chapters C1 to C12.** The requirements for applications that contain AI
  functionality.
- **Appendix C (`AC.*`).** Requirements for teams that use AI tools to write or review
  code. These have `kind` set to `appendix` so you can include or exclude them easily.

Glossary, references and the controls inventory (Appendices A and B) are not included.
Read them in the [official standard](https://github.com/OWASP/AISVS/tree/v1.01/1.01/en).

## How to use it

- [Getting started](../docs/getting-started.md) shows common tasks with examples.
- [Catalogue format](../docs/catalogue-format.md) describes every field.

## Accuracy

The JSON, YAML and CSV files are generated, not hand-written. Requirement wording and
levels are copied from the upstream release without changes. The only alterations are
structural: Markdown tables become data fields, and the bold markup around "Verify that"
is removed.

CI rebuilds the catalogue from the vendored sources on every change and fails if the
committed files differ. If you still find a difference from the official standard,
please [open an issue](https://github.com/Kaademos/aisvs-toolkit/issues/new/choose).
