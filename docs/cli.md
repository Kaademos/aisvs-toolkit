<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# The `aisvs` command

`aisvs` lets a team run an AISVS assessment from the terminal and from CI, with the
results kept as files in the application's own repository.

| Command | What it does |
| --- | --- |
| [`aisvs init`](#aisvs-init) | Create the profile and assessment files |
| [`aisvs scope`](#aisvs-scope) | List the requirements to review, most relevant first |
| [`aisvs show`](#aisvs-show) | Explain one requirement in plain English |
| [`aisvs assess`](#aisvs-assess) | Record the result for one or more requirements |
| [`aisvs validate`](#aisvs-validate) | Check the files for integrity problems. For CI |
| [`aisvs report`](#aisvs-report) | Write a Markdown report |
| [`aisvs export`](#aisvs-export) | Export as CSV, JSON or an Excel workbook |
| [`aisvs issues`](#aisvs-issues) | Draft an issue for each failed or partial requirement |
| [`aisvs diff`](#aisvs-diff) | Compare two versions of AISVS |

## Install

Install from [PyPI](https://pypi.org/project/aisvs-toolkit/) with
[pipx](https://pipx.pypa.io/) or [uv](https://docs.astral.sh/uv/). Both keep the tool
apart from your project's own packages:

```bash
pipx install aisvs-toolkit
# or
uv tool install aisvs-toolkit
```

To upgrade later: `pipx upgrade aisvs-toolkit` or `uv tool upgrade aisvs-toolkit`. To
run it once without installing: `pipx run --spec aisvs-toolkit aisvs --version`.

You need Python 3.11 or newer. `aisvs --version` shows what is installed. The
[compatibility policy](compatibility.md) says what stays the same between releases.

Inside a clone of this repository, use `uv run aisvs ...` instead.

## A first assessment in five commands

```bash
aisvs init --name support-assistant --owner "Customer platform team" --architecture rag
aisvs scope --level 1
aisvs show C2.1.4
aisvs assess C2.1.4 --status verified --method "Automated test" \
  --evidence tests/ai-security/test_input_limits.py
aisvs validate
```

Every command reads `security/aisvs-profile.yml` and `security/aisvs-assessment.yml`
from the current folder. Use `--repository`, `--profile` or `--assessment` to point
somewhere else. `aisvs <command> --help` lists every option.

## aisvs init

Creates `security/aisvs-profile.yml` and `security/aisvs-assessment.yml`, and
optionally a CI check and GitHub templates.

```bash
aisvs init --name support-assistant --owner "Customer platform team" \
  --architecture rag --capability sensitive_data
```

| Option | Meaning |
| --- | --- |
| `--name`, `--owner` | Application name, and the person or team accountable for it |
| `--architecture` | Start from an [architecture profile](../profiles/architectures/README.md): `llm-application`, `rag`, `agentic` or `mcp`. May be repeated |
| `--capability` | Switch on one capability, for example `sensitive_data`. May be repeated |
| `--level` | Target level. Default: the level the questionnaire suggests |
| `--ci` | Also add a CI check that runs `aisvs validate`: `circleci`, `github` or `none` |
| `--github-templates` | Also add a pull request checklist and an issue form for GitHub |
| `--force` | Overwrite an existing profile and assessment |

Run it in a terminal without `--name` and `--owner` and it asks the questions instead,
including whether to add a CI check.

A CI file or template that already exists is never replaced, even with `--force`. The
command tells you which [starter kit](../starter-kit/README.md) file to merge in by
hand. The CI check installs the same version of AISVS Toolkit that created it.
The assessment file it writes lists the chapters that may not apply, for you to confirm.

## aisvs scope

Lists the requirements in scope, in the order worth reviewing them:

1. **Start here**: the sections your architecture profile puts first.
2. **Review**: chapters that apply to an application like yours.
3. **Confirm scope**: chapters that may not apply. They stay in scope until you exclude
   them in the assessment file with a justification.

Within each group, Level 1 comes first.

```bash
aisvs scope --level 1 --status not_assessed
```

```text
AISVS scope: demo-agent (OWASP AISVS 1.01, target level 2)

79 requirement(s). Status is taken from the assessment.

Start here: sections your architecture profile says to do first (16)

  C2.1.1     L1  Not assessed    Verify that input normalization is applied before tokenization or embedding.
  C2.1.2     L1  Not assessed    Verify that encoding and representation smuggling in inputs is detected ...
  ...
```

| Option | Meaning |
| --- | --- |
| `--level N` | Only requirements up to this level |
| `--chapter ID` | Only this chapter, for example `C9`. May be repeated |
| `--status S` | Only this status, for example `not_assessed`. May be repeated |
| `--format` | `text` (default), `markdown`, `csv` or `json` |
| `--output FILE` | Write to a file |

The grouping is AISVS Toolkit guidance, not part of the standard.

## aisvs show

Prints one requirement with its [developer guidance](developer-guidance.md): what to
build, why it matters, when it applies, how to test it and what evidence to keep.

```bash
aisvs show C9.2.1
```

## aisvs assess

Records a result in the assessment file. Comments, ordering and everything else in the
file are left as they are.

```bash
aisvs assess C9.1.2 C9.2.1 --status verified --method "Automated test" \
  --evidence tests/ai-security/test_agent.py

aisvs assess C2.1.5 --status failed --notes "No character allow-list yet" --ticket 123
```

| Option | Meaning |
| --- | --- |
| `--status` | `verified`, `partial`, `failed`, `not_assessed` or `not_applicable` |
| `--method` | `Automated test`, `Manual review`, `Automated and manual` or `Vendor assurance` |
| `--evidence` | Link or reference |
| `--owner`, `--ticket`, `--review-date`, `--notes` | Optional details. The date is `YYYY-MM-DD` |

Only the fields you give are changed. Give an empty value, such as `--ticket ""`, to
remove a field.

The command refuses to record `verified` without evidence, or `not_applicable` without
a reason in `--notes`. Editing the file by hand works just as well; see the
[assessment file format](assessment-file.md).

## aisvs validate

Checks the profile and assessment for integrity problems and is meant for CI. It is
described in full, with every finding it can report, in
[repository integration](repository-integration.md#3-check-it-in-ci).

```bash
aisvs validate --evidence aisvs-evidence.json
```

## Automated and reviewed evidence

AISVS Toolkit keeps two things apart:

| | What it is | Where it lives | Who sets it |
| --- | --- | --- | --- |
| **Recorded status** | The judgement that a requirement is met, partly met or not met | The assessment file | A person |
| **Automated test results** | What happened when tests linked to a requirement ran | The evidence file, written on each test run | Your test runner |

A passing test shows that one behaviour worked on one run. It does not show that the
whole requirement is met: C9.2.1, for example, also needs every privileged action to be
on the approval list. So the toolkit follows three rules:

1. **A passing test never changes a status.** The report shows "Tests pass. Not verified
   until a person reviews it".
2. **A failing test contradicts "verified".** `aisvs validate --evidence` fails with
   `automated-test-failing`.
3. **A claim of automation is checked.** If a requirement is recorded as verified by
   `Automated test` but no linked test ran, you get an `automated-evidence-missing`
   warning.

The report also counts how each verified requirement was checked: automated test, manual
review, both, or vendor assurance.

### Link tests to requirements

Installing AISVS Toolkit in your test environment adds a pytest marker. No
configuration is needed.

```python
import pytest


@pytest.mark.aisvs("C9.1.2")
def test_agent_is_stopped_when_it_reaches_its_step_budget(): ...
```

```bash
pytest --aisvs-evidence aisvs-evidence.json
```

- A marker takes one or more requirement IDs.
- pytest stops with an error if an ID is not an active requirement of the AISVS version
  in use, so a typo or a retired requirement cannot go unnoticed.
- The evidence file is rewritten on every run. Do not commit it; keep it as a CI
  artefact.

The [verification examples](../examples/verification/README.md) show six tests written
this way.

### The evidence file

```json
{
  "schema_version": "1.0.0",
  "standard": { "id": "OWASP-AISVS", "version": "1.01" },
  "tool": "pytest",
  "note": "Automated test results. A passing test is evidence for the behaviour it checks, not proof that the whole requirement is met.",
  "requirements": {
    "C9.1.2": [
      { "test": "tests/test_agent.py::test_agent_is_stopped_when_it_reaches_its_step_budget", "outcome": "passed" }
    ]
  }
}
```

`outcome` is `passed`, `failed`, `skipped` or `not run`. Skipped tests do not count as
passing. Any test runner or security tool can write this format; it is defined by a
[JSON Schema](../src/aisvs_toolkit/evidence.schema.json). Decide for each tool whether
its result really is evidence for the requirement you link it to.

## aisvs report

Writes a Markdown report: summary, coverage by chapter and level, how verified
requirements were checked, automated test results, gaps, accepted risks and the
findings of `aisvs validate`.

```bash
aisvs report --evidence aisvs-evidence.json --output aisvs-report.md
```

```text
## Automated test results

| Requirement | Level | Tests | Recorded status | Note |
| --- | :---: | --- | --- | --- |
| `v1.01-C7.1.1` | 1 | 1 passed | Not assessed | Tests pass. Not verified until a person reviews it |
| `v1.01-C9.1.2` | 1 | 1 passed | Verified | Tests pass and a person has recorded it as verified |
| `v1.01-C9.2.1` | 1 | 1 failed | Verified | A test is failing. This contradicts 'verified' |
```

Coverage in the report is evidence-backed verification coverage. It is not a maturity
score.

## aisvs export

```bash
aisvs export --format csv --output aisvs.csv
aisvs export --format json --output aisvs.json
aisvs export --format xlsx --output aisvs-assessment.local.xlsx
```

| Format | Contents |
| --- | --- |
| `csv` | One row per requirement in scope: ID, level, text, status, how it is counted, method, evidence, owner, ticket, notes, and automated test results with `--evidence` |
| `json` | The same rows, plus a summary |
| `xlsx` | The full [assessment workbook](assessment-toolbox.md), filled in |

Exports contain AISVS requirement text, which is licensed under CC BY-SA 4.0. See
[licensing](../LICENSING.md).

## aisvs portal

Writes the [portal](portal.md) as one HTML file. Open it in a browser to assess
applications without the command line. It works offline and sends nothing.

```bash
aisvs portal --output aisvs-portal.html
```

## aisvs issues

Drafts one issue per failed or partial requirement. See
[repository integration](repository-integration.md#4-turn-gaps-into-issues).

## aisvs diff

Shows what changed between two versions of AISVS: requirements added, removed, reworded
or moved to another level. With `--assessment` it marks the ones you have already
assessed, so you know what to review again.

```bash
aisvs diff 1.01 path/to/aisvs-v1.02.json --assessment security/aisvs-assessment.yml
```

Each argument is a version the toolkit includes, or the path of a catalogue JSON file.
The toolkit includes only AISVS 1.01 today, so a comparison needs a catalogue file for
the other version. When a new AISVS release is added to the toolkit, `aisvs diff 1.01
1.02` will work directly.

Requirements are matched by ID. AISVS does not reuse identifiers, so a requirement that
moved appears as one removed and one added.

## aisvs schema

Lists the file formats and their versions, or prints the JSON Schema of one. Use a
schema to check files in your editor or in your own tooling.

```bash
aisvs schema                                   # list formats and versions
aisvs schema assessment --output assessment.schema.json
```

The formats are `assessment`, `profile`, `evidence`, `catalog`, `guidance` and
`architecture-profile`. See the [compatibility policy](compatibility.md#file-formats).

## Exit codes

The exit codes are part of the stable interface.

| Code | Meaning |
| :---: | --- |
| 0 | Success. For `validate`: no errors |
| 1 | `validate` found errors, or warnings with `--strict` |
| 2 | The command could not run: a file is missing or invalid, or an option is wrong |
