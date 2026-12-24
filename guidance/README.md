<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Developer guidance

Plain-English help for each OWASP AISVS requirement: what to build, why it matters, when
it applies, how to test it and what evidence to keep.

**Start reading: [guidance for AISVS v1.01](v1.01/README.md).**
New here? See [how to use the guidance](../docs/developer-guidance.md).

> [!IMPORTANT]
> This is AISVS Toolkit guidance. It is not part of the OWASP standard and does not
> replace the requirement text.

## What is in this folder

| Path | Contents | Edit by hand? |
| --- | --- | --- |
| `v1.01/C1.yaml` ... `v1.01/AC.yaml` | The guidance itself, one file per chapter | Yes |
| `v1.01/C1.md` ... `v1.01/AC.md` | A page per chapter, with the requirement text next to the guidance | No, generated |
| `v1.01/README.md` | Index of the chapter pages | No, generated |
| `v1.01/guidance.json` | All guidance in one file, keyed by requirement ID | No, generated |

## Change the guidance

1. Edit the chapter's `.yaml` file. Follow the
   [style rules](../CONTRIBUTING.md#writing-guidance).
2. Rebuild the pages and the workbook:

   ```bash
   uv run aisvs-guidance build
   uv run aisvs-toolbox build
   ```

3. Check your work:

   ```bash
   uv run aisvs-guidance check
   uv run pytest
   ```

`aisvs-guidance check` fails when an active requirement has no guidance, when guidance
exists for a requirement that is not in the catalogue, or when a generated file is out
of date.

## Licence

The guidance is licensed under [CC BY-SA 4.0](../LICENSES/CC-BY-SA-4.0.txt). The
generated chapter pages also quote AISVS requirement text, © The AISVS Project. See
[licensing](../LICENSING.md).
