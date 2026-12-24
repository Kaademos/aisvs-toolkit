<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Assessment file format

An assessment can be kept as a YAML file next to your code instead of, or as well as, a
spreadsheet. The file is easy to review in a pull request and can be turned into a
filled-in workbook.

> [!NOTE]
> In this release the file is used to generate workbooks. Commands that validate, score
> and report on the file directly are planned for v0.5.0. See the
> [roadmap](../ROADMAP.md).

A complete example is in
[`examples/customer-support-assistant/aisvs-assessment.yml`](../examples/customer-support-assistant/aisvs-assessment.yml).
The format is defined by a
[JSON Schema](../src/aisvs_toolkit/assessment/assessment.schema.json), which
`aisvs schema assessment` also prints.

`schema_version` is the version of this file format, currently `"1.0.0"`. Every 1.x
release of AISVS Toolkit reads it. See the
[compatibility policy](compatibility.md#file-formats).

## Minimal file

```yaml
schema_version: "1.0.0"
standard:
  id: OWASP-AISVS
  version: "1.01"

application:
  name: my-assistant

target_level: 2

capabilities:
  llm: true
  rag: false
```

Everything else is optional. Requirements you do not list are "not assessed".

## Fields

### `application`

| Field | Required | Description |
| --- | :---: | --- |
| `name` | Yes | Application name |
| `repository` | | Link to the source repository |
| `owner` | | Business or system owner |
| `team` | | Development team |
| `environment` | | `Development`, `Staging` or `Production` |
| `architecture` | | Short summary of the AI architecture |
| `assessment_lead`, `appsec_reviewer` | | People involved |
| `assessment_date`, `next_review_date` | | Dates as `"YYYY-MM-DD"` |

### `target_level`

`1`, `2` or `3`.

### `capabilities`

Answers to the applicability questionnaire, `true` or `false`. The questions are defined
in [`profiles/applicability.yaml`](../profiles/applicability.yaml).

| Key | Question |
| --- | --- |
| `llm` | Uses a large language model or any other AI or machine learning model |
| `rag` | Uses retrieval-augmented generation, embeddings or a vector database |
| `agentic` | The AI can take actions, call tools or run multi-step tasks |
| `mcp` | Uses the Model Context Protocol |
| `model_training` | You train or fine-tune models |
| `self_hosted_models` | You host and run model files yourself |
| `sensitive_data` | The AI handles personal, confidential or regulated data |
| `production` | It is used in production, by customers, or to make decisions that affect people |
| `high_assurance` | It makes life-safety decisions, runs critical infrastructure or handles highly sensitive personal data |
| `ai_assisted_coding` | Developers use AI tools to write or review code |

### `scope`

Chapters you exclude. A chapter stays in scope unless it is listed with
`in_scope: false` **and** a `justification`.

```yaml
scope:
  C10:
    in_scope: false
    justification: The application does not use the Model Context Protocol.
```

### `results`

One entry per requirement, keyed by the requirement ID without the version prefix.

```yaml
results:
  C2.1.1:
    status: verified
    method: Automated test
    evidence: tests/ai-security/test_prompt_injection.py
    review_date: "2026-12-01"
  C5.2.2:
    status: failed
    owner: platform-team
    ticket: CSA-412
    notes: Retrieval does not filter by the caller's permissions yet.
```

| Field | Description |
| --- | --- |
| `status` | `verified`, `partial`, `failed`, `not_assessed` or `not_applicable` |
| `method` | `Automated test`, `Manual review`, `Automated and manual` or `Vendor assurance` |
| `evidence` | Link or reference. **Needed for `verified` to count** |
| `notes` | Free text. **Needed as the justification for `not_applicable` to count** |
| `owner`, `ticket`, `review_date` | Tracking information |

### `remediation`

Work planned to close gaps. `requirement` and `action` are required; `gap`, `owner`,
`ticket`, `priority` (`High`, `Medium`, `Low`), `due_date` and `state` (`Open`,
`In progress`, `Done`) are optional.

### `exceptions`

Formally accepted risks. `id`, `requirement`, `risk`, `approved_by` and `expires_on` are
required. An exception never changes a result: a failed requirement stays failed.

## Keep it in your repository

Store the file as `security/aisvs-assessment.yml` next to a short application profile,
and let CI check both with `aisvs validate`. See
[repository integration](repository-integration.md).

## Turn a file into a workbook

You need [uv](https://docs.astral.sh/uv/) and a clone of this repository.

```bash
uv sync
uv run aisvs-toolbox build \
  --assessment path/to/aisvs-assessment.yml \
  --output my-assistant.local.xlsx
```

The command checks the file first. It stops with a clear message if a field is invalid
or if a requirement ID does not exist in the catalogue.

## Scoring rules

The workbook and the Python code apply the same rules, and tests check that they agree.

1. A requirement is **in scope** when its level is at or below the target level and its
   chapter has not been excluded with a justification.
2. `verified` counts only with evidence. Otherwise it counts as not assessed.
3. `not_applicable` counts only with a justification. Otherwise it counts as not
   assessed.
4. Justified `not_applicable` requirements are removed from the calculation.
5. **Coverage = verified ÷ applicable.**
6. Exceptions are reported but never change a status.
