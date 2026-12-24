## What changed and why

<!-- A short description. Link the issue if there is one. -->

## AI security (OWASP AISVS)

Does this change touch an AI feature: prompts, models, retrieval, memory, tools, agents
or MCP?

- [ ] No. Skip the rest of this section.
- [ ] Yes. I have checked the following:
  - [ ] `security/aisvs-profile.yml` still describes the application. New capabilities
        (for example tool calling or RAG) are switched on there
  - [ ] I listed the AISVS requirements this change affects below
  - [ ] Tests for the affected controls are added or updated
  - [ ] `security/aisvs-assessment.yml` is updated: status and evidence for each
        affected requirement
  - [ ] Any requirement left failed or partial has an issue, and any accepted risk has
        an approver and an expiry date

Affected requirements:

<!-- For example: v1.01-C9.1.2, v1.01-C9.2.1 -->
