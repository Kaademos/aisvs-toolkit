<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Examples

Worked examples: a finished assessment, and automated tests for individual
requirements.

> [!NOTE]
> The applications, people, evidence and results in this folder are invented. They do
> not describe real systems.

| Example | Architecture | Target level | Files |
| --- | --- | :---: | --- |
| Customer support assistant | Hosted LLM with retrieval (RAG). No agents, no MCP, no fine-tuning | 2 | [Profile](customer-support-assistant/aisvs-profile.yml), [assessment file](customer-support-assistant/aisvs-assessment.yml), [workbook](customer-support-assistant/customer-support-assistant-assessment.xlsx) |

| Example | What it is |
| --- | --- |
| [Verification examples](verification/README.md) | Six runnable tests, each linked to an AISVS requirement, that show how to check a control and keep the result as evidence |

## What the customer support example shows

- Two chapters excluded with a justification: training data (C1) and MCP (C10).
- The agents chapter (C9) kept in scope although the assistant has no tools. Four of its
  requirements still apply, such as a manual stop control (C9.6.1). The other 24 are
  marked not applicable, each with a reason.
- 172 requirements in scope at Level 2, of which 27 are justified as not applicable.
- 70 of 145 applicable requirements verified with evidence: **48% coverage**.
- 5 partial and 3 failed requirements, with a remediation plan for the failed ones.
- One accepted risk with an expiry date. The related requirement still counts as failed.

Open the workbook and look at the **Scorecard** sheet first.

## Check the example the way CI would

```bash
cd examples/customer-support-assistant
uv run aisvs validate --profile aisvs-profile.yml
```

It passes with one warning: five gaps have no ticket yet. See
[repository integration](../docs/repository-integration.md).

## Rebuild the example workbook

The workbook is generated from the assessment file:

```bash
uv run aisvs-toolbox build
```

See the [assessment file format](../docs/assessment-file.md) to write your own.
