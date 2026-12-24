<!--
SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors

SPDX-License-Identifier: CC-BY-SA-4.0
-->

# Architecture profiles

A profile describes a common way of building an AI application, where its trust
boundaries are, what usually goes wrong, and which AISVS sections to start with.

| Profile | For applications that... |
| --- | --- |
| [LLM application](llm-application.md) | send prompts to a model and use the answer |
| [RAG application](rag.md) | answer from your own documents through retrieval |
| [Agentic application](agentic.md) | let the model call tools and take actions |
| [MCP integration](mcp.md) | connect models to tools through the Model Context Protocol |

## How to use a profile

1. Pick every profile that matches your application. Many applications are a mix, for
   example an agent that also uses RAG.
2. Compare the diagram and trust boundaries with your own design. The differences are
   worth writing down.
3. Copy the **questionnaire answers** to the Applicability sheet of the
   [workbook](../../docs/assessment-toolbox.md).
4. Work through the **Level 1 checklist**. Each requirement links to its
   [developer guidance](../../docs/developer-guidance.md).
5. Continue with the rest of your scope on the Self-Assessment sheet.

> [!IMPORTANT]
> Profiles are AISVS Toolkit guidance, not part of the OWASP standard. A profile shows
> where to look first. It never takes a requirement out of scope: every requirement at
> your target level still applies unless you exclude it with a justification.

## Files

Each profile has a `.yaml` source file and a generated `.md` page. Edit the `.yaml`
file, then run `uv run aisvs-guidance build`. The format is defined by a
[JSON Schema](../../src/aisvs_toolkit/guidance/architecture-profile.schema.json).

Each `focus` entry must name a real AISVS section, and tests check that every focus
chapter is one the [applicability questionnaire](../README.md) also suggests for that
profile.
