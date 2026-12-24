<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Profiles

Data that helps a team decide which parts of AISVS apply to its application.

| File | Contents |
| --- | --- |
| [`applicability.yaml`](applicability.yaml) | The applicability questionnaire: ten questions about the application and, for each chapter, the answers that make it relevant |
| [`architectures/`](architectures/README.md) | Architecture profiles: LLM application, RAG, agentic and MCP. Each shows a typical design, its main risks and the AISVS sections to start with |

## How the questionnaire works

Each chapter lists the capabilities that make it relevant. If the application has at
least one of them, the chapter is suggested for **Review**. Otherwise the suggestion is
**Confirm scope**.

| Chapter | Suggested for review when the application... |
| --- | --- |
| C1 Training data | trains or fine-tunes models |
| C2 to C7, C11, C12 | has any AI feature |
| C8 Memory and vector databases | uses RAG, embeddings or agent memory |
| C9 Agents | lets the AI take actions or call tools, or uses MCP |
| C10 MCP | uses the Model Context Protocol |
| Appendix C | is built with AI coding tools |

Three C9 requirements apply to every AI application, even one without tools: access
decisions made outside the model (C9.5.3), secrets kept out of the model's context
(C9.5.4) and a manual stop control (C9.6.1). The questionnaire names them next to C9.
The [worked example](../examples/README.md) shows how to handle this: keep the chapter
in scope and mark the requirements that do not apply, each with a reason.

Three questions do not change the chapters. They set the suggested target level:

| Suggested level | When the application... |
| --- | --- |
| 1 | is none of the below |
| 2 | handles personal, confidential or regulated data, or is used in production, by customers, or to make decisions that affect people |
| 3 | makes life-safety decisions, runs critical infrastructure or handles highly sensitive personal data |

This follows the "typical use" AISVS gives for each level. AISVS also says that most
production systems should aim for at least Level 2, and that AISVS Level N assumes
OWASP ASVS Level N for the rest of the application.

### What AISVS itself says about scope

AISVS 1.01 has no table of which chapters apply to which kind of system. It asks
readers to "treat the standard as a whole". The only exclusion it describes is to
"mark requirements outside the organization's control as out of scope", for example
controls that only your model provider can implement. For those it also suggests using
vendor documentation such as model cards as evidence. AISVS defines no score, pass mark
or way to claim conformance. The chapter mapping, the coverage score and the
justification rules in this toolkit are ours.

> [!IMPORTANT]
> This mapping is AISVS Toolkit guidance. It is not part of the OWASP standard and it
> is deliberately simple. It suggests where to look first and never excludes a
> requirement by itself. Teams confirm and justify every exclusion.

The questionnaire is used by the [assessment toolbox](../docs/assessment-toolbox.md).
The [architecture profiles](architectures/README.md) give the questionnaire answers for
four common designs.

Content in this folder is licensed under
[CC BY-SA 4.0](../LICENSES/CC-BY-SA-4.0.txt).
