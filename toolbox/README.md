<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Assessment toolbox

A self-assessment workbook for [OWASP AISVS](https://github.com/OWASP/AISVS) v1.01.

| I use... | Start here |
| --- | --- |
| Excel or LibreOffice | Download [`excel/AISVS-Assessment-Toolbox-v1.01.xlsx`](excel/AISVS-Assessment-Toolbox-v1.01.xlsx) |
| Google Sheets | Follow the [Google Sheets instructions](google-sheets/README.md) |

Then read the [user guide](../docs/assessment-toolbox.md). A filled-in example is in
[`examples/`](../examples/README.md).

## Good to know

- The workbook is **generated** from the requirements catalogue by
  `uv run aisvs-toolbox build`. Do not edit the file in this folder by hand; change the
  generator in `src/aisvs_toolkit/toolbox/` instead.
- The **Developer Guidance** sheet comes from [`guidance/`](../guidance/README.md).
  It is toolkit guidance, not part of OWASP AISVS.
- The scorecard reports evidence-backed verification coverage. It is not a maturity
  score.
- The workbook contains AISVS text and is licensed under
  [CC BY-SA 4.0](../LICENSES/CC-BY-SA-4.0.txt). The generator code is Apache-2.0. See
  [licensing](../LICENSING.md).
