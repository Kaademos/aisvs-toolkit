<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Verification examples

Small automated tests that show how to check an AISVS requirement and turn the result
into evidence. They run against a toy application with a fake model, so they need no
API key and give the same result every time.

Use them as patterns. Copy the idea, point it at your own code, and keep the test.

## The examples

| Requirement | What the test shows | File |
| --- | --- | --- |
| [C2.1.4](../../guidance/v1.01/C2.md#c214) | Input over the token limit is rejected, not cut short | [`test_verify_input_and_output.py`](test_verify_input_and_output.py) |
| [C7.1.1](../../guidance/v1.01/C7.md#c711) | Model output that does not match the schema is rejected | [`test_verify_input_and_output.py`](test_verify_input_and_output.py) |
| [C7.4.2](../../guidance/v1.01/C7.md#c742) | Citations come from retrieval, even when the model invents one | [`test_verify_rag.py`](test_verify_rag.py) |
| [C8.1.1](../../guidance/v1.01/C8.md#c811) | Two tenants can use the same document ID without seeing each other's content | [`test_verify_rag.py`](test_verify_rag.py) |
| [C9.1.2](../../guidance/v1.01/C9.md#c912) | An agent stuck in a loop is stopped at its step budget | [`test_verify_agent.py`](test_verify_agent.py) |
| [C9.2.1](../../guidance/v1.01/C9.md#c921) | An irreversible action does not run without human approval | [`test_verify_agent.py`](test_verify_agent.py) |

Each requirement ID links to the developer guidance for that requirement.

## Run them

From this folder:

```bash
uv run pytest
```

To also write a summary of results per requirement:

```bash
uv run pytest --aisvs-evidence aisvs-evidence.json
```

```json
{
  "schema_version": "1.0.0",
  "standard": { "id": "OWASP-AISVS", "version": "1.01" },
  "tool": "pytest",
  "note": "Automated test results. A passing test is evidence for the behaviour it checks, not proof that the whole requirement is met.",
  "requirements": {
    "C9.2.1": [
      {
        "test": "test_verify_agent.py::test_irreversible_action_is_blocked_without_human_approval",
        "outcome": "passed"
      }
    ]
  }
}
```

## How the examples work

1. **A fake model plays the attacker.** [`toy_assistant.py`](toy_assistant.py) has a
   `FakeModel` that returns whatever the test tells it to. One test makes it loop for
   ever, another makes it invent a citation, another makes it ask to delete an account.
   The test then checks that the code *around* the model copes. This is the key idea:
   the control must hold even when the model misbehaves, so do not rely on a real model
   behaving well during the test.
2. **A marker links the test to the requirement.** `@pytest.mark.aisvs("C9.2.1")` says
   which requirement the test helps to verify. The marker comes with AISVS Toolkit and
   refuses anything that is not an active requirement.
3. **The result becomes evidence.** `aisvs validate --evidence` and `aisvs report
   --evidence` read the file and compare it with your assessment. See
   [automated and reviewed evidence](../../docs/cli.md#automated-and-reviewed-evidence).

## Use the pattern in your project

1. Install AISVS Toolkit in your test environment. The marker and the
   `--aisvs-evidence` option are then available; see [install](../../docs/cli.md#install).
2. Find the place in your code where the control sits: the input check, the output
   parser, the retriever, the agent loop.
3. Replace your model client with a fake that returns the bad case you want to test.
4. Assert what must *not* happen (nothing sent, nothing deleted, no extra source) as
   well as the error that is raised.
5. Add the marker, run the test in CI, and record it in your assessment:

```yaml
results:
  C9.2.1:
    status: verified
    method: Automated test
    evidence: https://ci.example.com/acme/agent/builds/1042
    notes: tests/test_agent_approval.py, runs on every pull request
```

See the [assessment file format](../../docs/assessment-file.md) for every field.

## What a passing test does and does not show

- It shows the behaviour the test checks, in the code the test runs.
- It does not show that the whole requirement is met. C9.2.1 also needs every
  privileged action to be on the approval list, and the approval to be verified as
  genuine. A reviewer still decides whether the evidence is enough.
- The toy application is teaching code. Its token counter, vector store and agent loop
  are stand-ins and not suitable for production.

These examples are AISVS Toolkit guidance, not part of OWASP AISVS. Code in this folder
is licensed under [Apache-2.0](../../LICENSES/Apache-2.0.txt) and this page under
[CC BY-SA 4.0](../../LICENSES/CC-BY-SA-4.0.txt).
