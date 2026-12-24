<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Developer guidance

AISVS tells you *what* must be true. It does not tell you how to get there. The
developer guidance fills that gap: for each of the 282 active requirements in AISVS
v1.01 it answers five questions in plain English.

| Question | Field |
| --- | --- |
| What do I need to build? | What to build |
| Why does it matter? | Why it matters |
| Does it apply to my application? | When it applies |
| How do I check that it works? | How to test it |
| What shows that it works? | Evidence to keep |
| Is the wording open to more than one reading? | How we read the requirement (only where needed) |

> [!IMPORTANT]
> The guidance is written by the AISVS Toolkit project. It is **not** part of OWASP
> AISVS and has not been reviewed by the AISVS authors. It suggests one reasonable way
> to meet a requirement; other ways can be just as valid. When the guidance and the
> requirement text disagree, the requirement text wins. Please
> [tell us](https://github.com/Kaademos/aisvs-toolkit/issues/new/choose) about anything
> that is wrong or unclear.

## Where to read it

| I want to... | Go to |
| --- | --- |
| Browse by chapter | [Guidance pages](../guidance/v1.01/README.md) |
| See it next to my assessment | The **Developer Guidance** sheet of the [workbook](assessment-toolbox.md) |
| Look up one requirement in a terminal | `uv run aisvs-guidance show C9.2.1` |
| Use it in my own tooling | [`guidance/v1.01/guidance.json`](../guidance/v1.01/guidance.json) |
| Start from my kind of application | [Architecture profiles](../profiles/architectures/README.md) |
| See a requirement turned into a test | [Verification examples](../examples/verification/README.md) |

## An example

```bash
uv run aisvs-guidance show C9.2.1
```

```text
C9.2.1 (Level 1, OWASP AISVS 1.01)

Requirement (OWASP AISVS text)
  Verify that the agent runtime blocks execution of privileged or irreversible actions
  until explicit human approval is received and verified.

What to build (toolkit guidance)
  List the actions that are privileged or cannot be undone, such as deleting data,
  sending money or changing permissions. Make the runtime pause before each one, ask a
  person to approve it, and check that the approval is genuine and from someone allowed
  to give it. Run the action only after that check passes.
...
```

The command needs a clone of this repository and [uv](https://docs.astral.sh/uv/). See
[setup](../CONTRIBUTING.md#set-up-your-environment).

## How to use it in an assessment

1. Pick a requirement that is in scope on the **Self-Assessment** sheet.
2. Read **When it applies**. If the requirement cannot apply to your application, mark
   it Not applicable and write the reason.
3. Compare **What to build** with what you have. This tells you whether the status is
   Verified, Partial or Failed.
4. Run the check in **How to test it**, or point to an existing test that does the
   same job.
5. Link one or more items from **Evidence to keep** in the evidence column.

A good order to work in: choose your [architecture profile](../profiles/architectures/README.md),
do its Level 1 checklist, then continue through the rest of your scope.

## Architecture profiles

A profile describes a common way of building an AI application, the risks that come
with it, and the AISVS sections to start with.

| Profile | For applications that... |
| --- | --- |
| [LLM application](../profiles/architectures/llm-application.md) | send prompts to a model and use the answer |
| [RAG application](../profiles/architectures/rag.md) | answer from your own documents through retrieval |
| [Agentic application](../profiles/architectures/agentic.md) | let the model call tools and take actions |
| [MCP integration](../profiles/architectures/mcp.md) | connect models to tools through the Model Context Protocol |

Real applications often combine several. Use every profile that fits. A profile never
takes a requirement out of scope: scope is decided on the Applicability sheet.

## Verification examples

The [verification examples](../examples/verification/README.md) are six small automated
tests, each linked to one requirement. They show how to test a control with a fake model
that misbehaves on purpose, and how to turn the test result into evidence.

## Use the guidance as data

`guidance.json` holds the guidance keyed by requirement ID. It does not repeat the
requirement text. Join it with the [catalogue](getting-started.md) on the ID.

```bash
jq -r '.requirements["C2.1.4"].test' guidance/v1.01/guidance.json
```

```text
Send an input just under the limit and one just over it. The first should be processed. The second should be refused with an error, and nothing should reach the model.
```

| Field | Type | Meaning |
| --- | --- | --- |
| `build` | text | What to implement |
| `why` | text | What can go wrong without it |
| `applies_when` | text | When the requirement is relevant |
| `test` | text | A check someone can perform, with the expected result |
| `evidence` | list of text | Examples of evidence |

The same fields are used in the source files, one YAML file per chapter in
[`guidance/v1.01/`](../guidance/README.md). Their format is defined by a
[JSON Schema](../src/aisvs_toolkit/guidance/guidance.schema.json).

## Limits

- **It is guidance, not the standard.** Meeting the guidance is not the same as meeting
  the requirement. A reviewer decides that from your evidence.
- **It is general.** It cannot know your stack. Adapt the suggestions.
- **No chapter has a named reviewer yet.** Every chapter is marked **Draft**. See
  [how the guidance is written and reviewed](#how-the-guidance-is-written-and-reviewed).
- **Some requirements can be read in more than one way.** Where that is so, the entry
  says how we read it under "How we read the requirement". 49 entries have such a note.
- **The MCP chapter follows one protocol revision.** C10 was checked against MCP
  specification revision 2026-07-28, the one AISVS 1.01 refers to. A few requirements,
  such as signed tool responses (C10.4.6), have no matching feature in MCP. The entry
  says so.
- **Removed requirements have no guidance.** `C10.2.6` was retired upstream.

## How the guidance is written and reviewed

We want you to know how much to trust this text.

1. **First draft.** Every entry was written by the project from the requirement text
   and the AISVS chapter it belongs to.
2. **Entry-by-entry check.** All 282 entries were then checked one by one against the
   requirement text. The check looked for misread
   requirements, wrong technical statements, guidance that asks for more or less than
   the requirement, tests nobody could run, and wrong "when it applies" conditions. It
   led to corrections in 75 entries. The MCP chapter was also checked against the
   published MCP specification.
3. **Sign-off by a security practitioner.** This is in progress. A chapter stays
   **Draft** until a security practitioner has reviewed it and is named in the chapter
   file.

The status is shown at the top of every chapter page, in the
[chapter list](../guidance/v1.01/README.md) and in `guidance.json`. To review a chapter,
see the [contributing guide](../CONTRIBUTING.md#writing-guidance). A reviewed chapter
records who reviewed it and when:

```yaml
review:
  status: reviewed
  reviewed_by: [Your Name]
  reviewed_on: "2027-01-15"
```

## Improve the guidance

Corrections are very welcome. Edit the chapter file in `guidance/v1.01/`, run
`uv run aisvs-guidance build`, and open a pull request. The
[contributing guide](../CONTRIBUTING.md#writing-guidance) has the style rules.

The guidance is licensed under [CC BY-SA 4.0](../LICENSES/CC-BY-SA-4.0.txt).
