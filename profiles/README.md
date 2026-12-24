<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Profiles

Data that helps a team decide which parts of AISVS apply to its application.

| File | Contents |
| --- | --- |
| [`applicability.yaml`](applicability.yaml) | The applicability questionnaire: eight questions about the application and, for each chapter, the answers that make it relevant |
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
| C9 Agents | lets the AI take actions or call tools |
| C10 MCP | uses the Model Context Protocol |
| Appendix C | is built with AI coding tools |

Handling sensitive data does not change the chapters. It raises the suggested target
level from 1 to 2.

> [!IMPORTANT]
> This mapping is AISVS Toolkit guidance. It is not part of the OWASP standard and it
> is deliberately simple. It suggests where to look first and never excludes a
> requirement by itself. Teams confirm and justify every exclusion.

The questionnaire is used by the [assessment toolbox](../docs/assessment-toolbox.md).
The [architecture profiles](architectures/README.md) give the questionnaire answers for
four common designs.

Content in this folder is licensed under
[CC BY-SA 4.0](../LICENSES/CC-BY-SA-4.0.txt).
