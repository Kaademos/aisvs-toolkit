<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Licensing

AISVS Toolkit contains three kinds of material, and each kind has its own licence:

- **Software we wrote** is under the [Apache License 2.0](LICENSES/Apache-2.0.txt).
- **Starter kit templates**, the files you copy into your own repository, are dedicated
  to the public domain under [CC0 1.0](LICENSES/CC0-1.0.txt). You owe no attribution.
- **Content**, including everything that contains text from OWASP AISVS, is under
  [Creative Commons Attribution-ShareAlike 4.0 International](LICENSES/CC-BY-SA-4.0.txt)
  (CC BY-SA 4.0).

This is licensing **by component**. Each file has exactly one licence. It is not "dual
licensing" in the sense of choosing whichever licence you prefer.

This page is a plain-language summary and not legal advice. The licence texts in
[`LICENSES/`](LICENSES/) are authoritative.

## Why two licences?

OWASP AISVS is published under CC BY-SA 4.0. The "ShareAlike" condition means that
adaptations of the AISVS text, such as our requirements catalogue, must be shared under
the same licence. We therefore cannot offer that material under Apache 2.0.

For software, Apache 2.0 is the better fit: it is widely accepted by organisations and
includes an explicit patent grant from contributors. Creative Commons does not recommend
its licences for software.

## What is under which licence

### In the repository today

| Path | Contents | Licence |
| --- | --- | --- |
| `src/`, `tests/` | Python code and tests, including the workbook generator and the assessment JSON Schema | Apache-2.0 |
| `.circleci/`, `.github/` issue forms, configuration files, `pyproject.toml`, `uv.lock` | Automation and configuration | Apache-2.0 |
| `catalog/schema/` | JSON Schema for the catalogue | Apache-2.0 |
| `catalog/sources/` | Exact copies of AISVS v1.01 chapters | CC-BY-SA-4.0, © The AISVS Project |
| `catalog/json/`, `catalog/yaml/`, `catalog/csv/` | Catalogue generated from AISVS v1.01 | CC-BY-SA-4.0, © The AISVS Project and AISVS Toolkit contributors |
| `toolbox/excel/`, `examples/**/*.xlsx` | Assessment workbooks, which contain AISVS v1.01 text | CC-BY-SA-4.0, © The AISVS Project and AISVS Toolkit contributors |
| `profiles/*.yaml`, `profiles/architectures/*.yaml`, `examples/**/*.yml` | Applicability questionnaire, architecture profiles and example assessments | CC-BY-SA-4.0 |
| `guidance/**/*.yaml`, `guidance/**/guidance.json` | Developer guidance we wrote. Contains no AISVS text | CC-BY-SA-4.0 |
| `guidance/**/*.md`, `profiles/architectures/*.md` | Generated pages that quote AISVS v1.01 text next to our guidance | CC-BY-SA-4.0, © The AISVS Project and AISVS Toolkit contributors |
| `examples/verification/*.py` | Example test code | Apache-2.0 |
| `src/aisvs_toolkit/portal/assets/vendor/` | [js-yaml](https://github.com/nodeca/js-yaml) 4.3.3, unmodified, used by the portal to read YAML | [MIT](LICENSES/MIT.txt), © 2011-2015 Vitaly Puzrin |
| `portal/*.html` | The portal: one generated file holding portal code, js-yaml, AISVS v1.01 text and our guidance | Apache-2.0 (code), MIT (js-yaml), CC-BY-SA-4.0 (text), © The AISVS Project and AISVS Toolkit contributors |
| `starter-kit/` | Templates to copy into your own repository: profile, assessment file, CI configuration, issue form, pull request template | [CC0-1.0](LICENSES/CC0-1.0.txt): no conditions, no attribution (the starter kit README is CC-BY-SA-4.0) |
| `README.md`, `docs/`, other Markdown documentation | Documentation we wrote | CC-BY-SA-4.0 |
| `CODE_OF_CONDUCT.md` | [Contributor Covenant 2.1](https://www.contributor-covenant.org/) | [CC-BY-4.0](LICENSES/CC-BY-4.0.txt) |

### Planned modules

These follow the same rule as they are added. See the [roadmap](ROADMAP.md).

| Module | Licence |
| --- | --- |
| Further CLI commands | Apache-2.0 |
| Control mappings | CC-BY-SA-4.0 |

Every workbook includes an "About & License" sheet so that the licence and attribution
travel with the file when it leaves GitHub. Keep that sheet in any copy you share.

## Using the catalogue and other content (CC BY-SA 4.0)

You may copy, share and adapt this material, including commercially, if you:

1. **Give credit.** Keep an attribution such as:

   > Adapted from OWASP AISVS 1.01 (<https://github.com/OWASP/AISVS>),
   > © 2025-2026 The AISVS Project, licensed under CC BY-SA 4.0. Converted to structured
   > data by AISVS Toolkit (<https://github.com/Kaademos/aisvs-toolkit>).

2. **Say what you changed**, if you changed anything.
3. **Share adaptations under CC BY-SA 4.0** when you distribute them outside your
   organisation.

**Your assessments can stay private.** Using the catalogue or a workbook inside your
organisation does not require you to publish your assessment results, your evidence or
your application's source code. The ShareAlike condition applies only if you choose to
distribute an adaptation of the content to others.

## Using the starter kit templates (CC0 1.0)

The files under [`starter-kit/`](starter-kit/README.md), apart from its README, are
meant to be copied into your repository and changed. We have waived our rights in them
under CC0 1.0: copy, change and use them for any purpose, with no attribution, no
licence notice and no obligation to share your changes. The files carry no licence
header, so there is nothing to keep or remove.

The templates contain no AISVS text. Issue drafts written by `aisvs issues` do quote
AISVS requirement text; those follow the CC BY-SA 4.0 section above.

## Using the software (Apache 2.0)

You may use, change and distribute the code, including commercially. When you
redistribute it, keep the licence text and the [NOTICE](NOTICE) file.

## Upstream attribution

This project copies and adapts material from the OWASP Artificial Intelligence Security
Verification Standard (AISVS).

| | |
| --- | --- |
| Source | <https://github.com/OWASP/AISVS> |
| Version used | 1.01, tag `v1.01`, commit `3ae3af45c363467b8ad823ef79219236e67ca22f` |
| Copyright | © 2025-2026 The AISVS Project |
| Licence | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Our changes | Converted Markdown tables to JSON, YAML and CSV, and removed the bold markup around "Verify that". Requirement wording and levels are unchanged. |

The same information is stored inside the catalogue files (`source` and `license`
fields) and in [`catalog/sources/v1.01/SOURCE.json`](catalog/sources/v1.01/SOURCE.json).

## How licences are recorded

The repository follows the [REUSE specification](https://reuse.software/spec-3.3/), so
licensing can be read by people and by tools:

- Source and documentation files start with
  [SPDX](https://spdx.dev/learn/handling-license-info/) tags that name the copyright
  holder and the licence, such as `Apache-2.0` or `CC-BY-SA-4.0`.
- Files that cannot hold a comment, such as JSON and CSV data, and the starter kit
  templates, which are kept free of headers on purpose, are listed in
  [`REUSE.toml`](REUSE.toml).
- Full licence texts are in [`LICENSES/`](LICENSES/).
- CI ([CircleCI](.circleci/config.yml)) runs `reuse lint` on every change.

`reuse lint` checks that every file states a licence. It does not judge whether licences
are legally compatible with each other.

The root [`LICENSE`](LICENSE) file is the Apache 2.0 text. It is there so that GitHub and
package tools detect the software licence. It does not override the CC BY-SA 4.0 terms
that apply to content.

## Contributions

By contributing, you agree that your contribution is licensed under the licence that
applies to the files you change: Apache-2.0 for software, CC BY-SA 4.0 for content. See
the [contributing guide](CONTRIBUTING.md#licensing-of-contributions).

## Independence

AISVS Toolkit is an independent community project. It is not an official OWASP project.
References to OWASP and AISVS name the standard this toolkit supports and do not imply
endorsement or affiliation.
