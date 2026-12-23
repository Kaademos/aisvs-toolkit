<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Getting started

This guide shows how a team can start using the AISVS requirements catalogue. It takes
about ten minutes and needs no installation.

> [!TIP]
> Want to assess an application rather than work with data? Use the
> [assessment toolbox](assessment-toolbox.md) instead. It is a ready-made workbook built
> from this catalogue.

## Before you start: three things to know

1. **Levels.** Every requirement has a level: 1 (baseline), 2 (standard) or 3 (advanced).
   Aiming for Level 2 means meeting every Level 1 **and** Level 2 requirement. AISVS
   suggests that most production systems aim for at least Level 2.
2. **Identifiers.** A requirement ID looks like `C9.1.1`: chapter 9, section 1,
   requirement 1. Because IDs can change between versions of the standard, always write
   the version too: `v1.01-C9.1.1`. The catalogue gives you both forms.
3. **Scope.** The core chapters (`C1` to `C12`) are for applications that contain AI
   features. Appendix C (`AC.*`) is for teams that use AI tools to write code. If your
   product has no AI features, only Appendix C is likely to matter to you.

## Step 1: Get the catalogue

Download one of these files, or clone the repository.

| Format | File |
| --- | --- |
| CSV | [`catalog/csv/aisvs-v1.01.csv`](../catalog/csv/aisvs-v1.01.csv) |
| JSON | [`catalog/json/aisvs-v1.01.json`](../catalog/json/aisvs-v1.01.json) |
| YAML | [`catalog/yaml/aisvs-v1.01.yaml`](../catalog/yaml/aisvs-v1.01.yaml) |

All three contain the same requirements.

## Step 2: Pick the way of working that suits you

### In a spreadsheet

1. Open `aisvs-v1.01.csv` in Excel, Google Sheets or LibreOffice. If asked, choose
   UTF-8 encoding and comma as the separator.
2. Turn on filters for the header row.
3. Filter `kind` to `chapter` for an AI application, or to `appendix` for AI-assisted
   coding.
4. Filter `level` to your target level and below. For Level 2, tick 1 and 2.
5. Filter `status` to `active`.

You now have your team's list of requirements to review.

### On the command line

These examples use [`jq`](https://jqlang.org/). Run them from the repository root.

Count the requirements in each chapter:

```bash
jq -r '.chapters[] | "\(.id)\t\([.sections[].requirements[] | select(.status == "active")] | length)\t\(.title)"' \
  catalog/json/aisvs-v1.01.json
```

List everything needed for Level 2 in the MCP chapter (`C10`):

```bash
jq -r '.chapters[] | select(.id == "C10") | .sections[].requirements[]
       | select(.status == "active" and .level <= 2)
       | "\(.versioned_id)\tL\(.level)\t\(.description)"' \
  catalog/json/aisvs-v1.01.json
```

Look up one requirement:

```bash
jq '.chapters[].sections[].requirements[] | select(.id == "C9.2.1")' \
  catalog/json/aisvs-v1.01.json
```

### In Python

```python
import json
from pathlib import Path

catalog = json.loads(Path("catalog/json/aisvs-v1.01.json").read_text(encoding="utf-8"))

target_level = 2
in_scope = [
    requirement
    for chapter in catalog["chapters"]
    if chapter["kind"] == "chapter"
    for section in chapter["sections"]
    for requirement in section["requirements"]
    if requirement["status"] == "active" and requirement["level"] <= target_level
]
print(f"{len(in_scope)} requirements to review for Level {target_level}")
```

This prints `167 requirements to review for Level 2`.

### In JavaScript or TypeScript

```js
import { readFile } from "node:fs/promises";

const catalog = JSON.parse(await readFile("catalog/json/aisvs-v1.01.json", "utf8"));
const levelOne = catalog.chapters
  .flatMap((chapter) => chapter.sections)
  .flatMap((section) => section.requirements)
  .filter((requirement) => requirement.status === "active" && requirement.level === 1);
console.log(levelOne.length);
```

## Step 3: Pin the version in your own tooling

If you copy the catalogue into another system, record where it came from. The JSON and
YAML files carry this for you in the `standard`, `source` and `license` fields. Keep
those fields, and keep the [attribution](../LICENSING.md) when you share the data.

To validate a copy, use the [JSON Schema](../catalog/schema/catalog.schema.json).

## Good practice when assessing

- Mark a requirement as met only when you can point to evidence, such as a test, a
  configuration file or a review record.
- "Not applicable" needs a written reason. Do not use it to skip hard requirements.
- An accepted risk is not a pass. Record it separately.
- Assess the non-AI parts of the application against
  [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/)
  at the same level.

## Next steps

- [Catalogue format](catalogue-format.md): every field explained.
- [Assessment toolbox](assessment-toolbox.md): a ready-made workbook for assessments.
- [Roadmap](../ROADMAP.md): what is coming next.
- [Official AISVS v1.01](https://github.com/OWASP/AISVS/tree/v1.01/1.01/en): the full
  standard, including the glossary and references.
