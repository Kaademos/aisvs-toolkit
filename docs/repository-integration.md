<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Repository integration

Keep an application's AISVS status in its own repository, next to the code, and check it
in CI. A spreadsheet is a good way to start; files in the repository are easier to keep
up to date, review and automate.

This guide is for a team that owns an AI application. You need Python 3.11 or newer.

## The short version

```bash
pipx install aisvs-toolkit
cd your-application
aisvs init --ci circleci --github-templates
```

`aisvs init` asks for the application's name and owner and ten yes/no questions, then
creates the files shown below. Use `--ci github` for GitHub Actions, or leave `--ci`
out if you do not want a CI check yet. Commit the files and open a pull request: the
check should pass with nothing assessed yet.

A CI file you already have is never replaced. `aisvs init` tells you which
[starter kit](../starter-kit/README.md) file to merge in by hand.

The rest of this guide explains each file.

## What you add to your repository

```text
your-application/
├── security/
│   ├── aisvs-profile.yml        what the application is and which level it targets
│   └── aisvs-assessment.yml     result and evidence for each requirement
├── .circleci/config.yml         or .github/workflows/aisvs.yml: runs `aisvs validate`
└── .github/
    ├── ISSUE_TEMPLATE/aisvs-requirement.yml
    └── pull_request_template.md
```

`aisvs init` creates them. They are also in the
[starter kit](../starter-kit/README.md), if you prefer to copy them by hand.

## 1. Describe the application

`security/aisvs-profile.yml` is short and changes rarely:

```yaml
schema_version: "1.0.0"
standard:
  id: OWASP-AISVS
  version: "1.01"

application:
  name: customer-support-assistant
  owner: Head of Customer Platform
  environment: Production

target_level: 2

capabilities:
  llm: true
  rag: true
  agentic: false
  mcp: false
  model_training: false
  self_hosted_models: false
  sensitive_data: true
  ai_assisted_coding: true

architectures: [rag]
```

| Field | Required | Meaning |
| --- | :---: | --- |
| `schema_version` | Yes | Version of the file format, currently `"1.0.0"`. See the [compatibility policy](compatibility.md#file-formats) |
| `standard.id`, `standard.version` | Yes | `OWASP-AISVS` and the AISVS version, in quotes: `"1.01"` |
| `application.name`, `application.owner` | Yes | Name of the application and who is accountable for it |
| `application.team`, `repository`, `environment`, `description` | No | `environment` is `Development`, `Staging` or `Production` |
| `target_level` | Yes | `1`, `2` or `3` |
| `capabilities` | Yes | `true` or `false` for each of the ten [questionnaire](../profiles/README.md) questions |
| `architectures` | No | Matching [architecture profiles](../profiles/architectures/README.md): `llm-application`, `rag`, `agentic`, `mcp` |
| `assessment` | No | Path of the assessment file. Default: `security/aisvs-assessment.yml` |
| `review.appsec_reviewer`, `review.next_review_date` | No | Who reviews it, and when it is next due (`"YYYY-MM-DD"`) |

The format is defined by a
[JSON Schema](../src/aisvs_toolkit/starter/profile.schema.json).

## 2. Record the assessment

`security/aisvs-assessment.yml` holds the result for each requirement. It uses the
[assessment file format](assessment-file.md), the same one the workbook is built from.

The profile is the source of truth. The assessment must repeat the same AISVS version,
target level, capabilities and application name, and the check fails if they differ.
That way a capability cannot be switched on in one file and forgotten in the other.

## 3. Check it in CI

`aisvs init --ci circleci` or `--ci github` adds the CI file. To add it by hand, copy
one from the starter kit:

| CI system | File |
| --- | --- |
| CircleCI | [`.circleci/config.yml`](../starter-kit/.circleci/config.yml) |
| GitHub Actions | [`.github/workflows/aisvs.yml`](../starter-kit/.github/workflows/aisvs.yml) |

Both install AISVS Toolkit from PyPI and run one command:

```bash
aisvs validate
```

```text
WARNING security/aisvs-assessment.yml: failed or partial with no ticket, remediation item or exception: C2.1.5, C7.2.1, C8.2.2, C12.2.2, AC.3.1 [gap-without-plan]

Application: customer-support-assistant | OWASP AISVS 1.01 | target level 2
In scope: 172 | verified: 70 | partial: 5 | failed: 3 | not assessed: 67 | not applicable: 27
Evidence-backed coverage: 48% (verified / applicable)
Validation passed: 0 error(s), 1 warning(s)
```

> [!IMPORTANT]
> **The toolkit version is pinned.** The CI file installs one exact version, so the
> check does not change until you change that value. PyPI never lets a published
> version be replaced. The [compatibility policy](compatibility.md) says what an
> upgrade may change.

To run the same check on your own machine, with [pipx](https://pipx.pypa.io/):

```bash
pipx run --spec aisvs-toolkit aisvs validate
```

### What the check looks for

Errors fail the check. Warnings are printed and do not fail it, unless you add
`--strict`.

| Code | Level | Meaning |
| --- | --- | --- |
| `profile-missing`, `profile-invalid` | Error | The profile is absent or does not match the schema |
| `version-unsupported` | Error | The toolkit has no catalogue for that AISVS version |
| `profile-capability`, `profile-architecture` | Error | An unknown capability or architecture profile is named |
| `assessment-missing` | Error or warning | No assessment file. A warning while the profile does not name one |
| `assessment-invalid` | Error | The assessment does not match the schema, or names a requirement that does not exist |
| `profile-mismatch` | Error | Version, target level, capabilities or name differ between the two files |
| `verified-without-evidence` | Error | A requirement is marked verified with no evidence |
| `not-applicable-without-reason` | Error | A requirement is marked not applicable with no justification |
| `scope-justification` | Error | A chapter is excluded with no justification |
| `exception-expired` | Error | An accepted risk is past its expiry date |
| `exception-expiring` | Warning | An accepted risk expires within 30 days |
| `exception-unneeded` | Warning | An accepted risk exists for a requirement that is not failed or partial |
| `gap-without-plan` | Warning | A failed or partial requirement has no ticket, remediation item or accepted risk |
| `remediation-overdue` | Warning | A remediation item is past its due date and not done |
| `review-overdue` | Warning | The next review date has passed |
| `automated-test-failing` | Error | With `--evidence`: a requirement is marked verified but a linked test is failing |
| `automated-evidence-missing` | Warning | With `--evidence`: verified by automated test, but no linked test ran |
| `evidence-invalid`, `evidence-version` | Error | With `--evidence`: the evidence file is unreadable or for another AISVS version |
| `evidence-unknown` | Warning | With `--evidence`: a test is linked to an ID that is not an active requirement |
| `profile-unanswered` | Warning | A capability question has no answer in the profile |
| `profile-level` | Warning | The target level is lower than the questionnaire suggests |

Some checks depend on the date, so a build can start failing without a code change, for
example when an accepted risk expires. That is intended. The GitHub Actions template
runs weekly for this reason; on CircleCI, add a
[scheduled pipeline](https://circleci.com/docs/scheduled-pipelines/).

### What the check does not do

- It does not require a minimum coverage. A new assessment with nothing verified
  passes. The aim is honest records, and a pass mark would reward ticking boxes.
- It does not test your application. Run your own tests, link them to requirements and
  pass the results with `--evidence`; see
  [automated and reviewed evidence](cli.md#automated-and-reviewed-evidence).
- It does not replace review. A person still decides whether the evidence is enough.

### Options

| Option | Meaning |
| --- | --- |
| `--repository DIR` | Root of the application repository. Default: current folder |
| `--profile FILE` | Default: `security/aisvs-profile.yml` |
| `--assessment FILE` | Default: the path in the profile, or `security/aisvs-assessment.yml` |
| `--evidence FILE` | Compare the assessment with automated test results. See [automated and reviewed evidence](cli.md#automated-and-reviewed-evidence) |
| `--strict` | Treat warnings as errors |
| `--format github` | Also print annotations for GitHub Actions |
| `--today YYYY-MM-DD` | Date used for expiry checks. Default: today |

Exit code `0` means passed, `1` means findings failed the check, `2` means the command
could not run.

## 4. Turn gaps into issues

`aisvs issues` drafts one issue for each requirement that is failed or partial:

```bash
aisvs issues --output-dir aisvs-issues
```

```text
Wrote 5 issue draft(s) and aisvs-issues/issues.json
Requirements that already have a ticket were skipped.
```

Each draft is a Markdown file with:

- the versioned requirement ID and the official AISVS text
- the current status, gap, owner, priority and due date from your assessment
- a suggested implementation and acceptance criteria from the
  [developer guidance](developer-guidance.md), labelled as toolkit guidance
- the evidence needed to close the issue

`issues.json` lists the title, labels and body file of every draft. Nothing is sent
anywhere: you decide what to create. With the [GitHub CLI](https://cli.github.com/) and
[`jq`](https://jqlang.org/):

```bash
# Once per repository: create the labels the drafts use.
for label in aisvs ai-security aisvs-l1 aisvs-l2 aisvs-l3; do
  gh label create "$label" --force
done

# Create one issue per draft.
jq -c '.[]' aisvs-issues/issues.json | while read -r issue; do
  gh issue create \
    --title "$(jq -r '.title' <<<"$issue")" \
    --body-file "$(jq -r '.body_file' <<<"$issue")" \
    --label "$(jq -r '.labels | join(",")' <<<"$issue")"
done
```

Then put each issue number in the `ticket` field of the assessment. Requirements with a
ticket are skipped the next time, so the command does not create duplicates. Use
`--include-ticketed` to draft them anyway.

The issue drafts quote AISVS requirement text, which is licensed under CC BY-SA 4.0.
Each draft carries the attribution line. See [licensing](../LICENSING.md).

To write an issue by hand, use the
[issue form](../starter-kit/.github/ISSUE_TEMPLATE/aisvs-requirement.yml) from the
starter kit.

## 5. Keep it current in pull requests

The [pull request template](../starter-kit/.github/pull_request_template.md) asks the
author of any change to an AI feature to:

- update the profile when a capability is added, such as tool calling or RAG
- list the affected requirements
- add or update tests for the affected controls
- update the status and evidence in the assessment

## Share the result as a workbook

Reviewers who prefer a spreadsheet can get one from the same file. This needs a clone
of AISVS Toolkit:

```bash
uv run aisvs-toolbox build \
  --assessment path/to/security/aisvs-assessment.yml \
  --output my-application-assessment.local.xlsx
```

## Limits

- There is no CircleCI orb or reusable GitHub workflow yet. The CI files are templates
  to copy.
- The CircleCI template's steps were run in the container image it uses. The GitHub
  Actions template passes `actionlint` but has not been run on GitHub by this project.
- `aisvs init` never changes a CI file that already exists. Merge the job in by hand.
