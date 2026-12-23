# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

import pytest

from aisvs_toolkit.catalog import ParseError, parse_chapter

CHAPTER = """\
# C9 Orchestration & Agentic Security

## Control Objective

Agents act only within bounds.

---

## C9.1 Execution Budgets

Runtime expansion must be bounded.

| # | Description | Level |
| :--: | --- | :---: |
| **9.1.1** | **Verify that** quotas are enforced. | 1 |
| **9.1.2** | **Verify that**, when in doubt, the agent stops. | 3 |
| **9.1.3** | Requirement removed. | |

---

## References

* [Something](https://example.com)
"""

APPENDIX = """\
# Appendix C: AI-Assisted Secure Coding

<!-- cspell:words foo -->

## Objective

Use AI coding tools safely.

## AC.1 Workflow

Write the workflow down.

<!-- markdownlint-disable MD013 -->
| # | Description | Level |
| --- | --- | --- |
| **AC.1.1** | **Verify that** a workflow exists. | 1 |

**Mappings & References:**

* **AC.1.1:** NIST SSDF PO.1.
"""


def test_parses_chapter_structure():
    chapter = parse_chapter(CHAPTER, "c9.md")
    assert (chapter.id, chapter.kind) == ("C9", "chapter")
    assert chapter.title == "Orchestration & Agentic Security"
    assert chapter.objective == "Agents act only within bounds."
    (section,) = chapter.sections
    assert (section.id, section.title) == ("C9.1", "Execution Budgets")
    assert section.description == "Runtime expansion must be bounded."
    assert [r.id for r in section.requirements] == ["C9.1.1", "C9.1.2", "C9.1.3"]


def test_requirement_text_keeps_wording_and_drops_bold():
    first, second, _ = parse_chapter(CHAPTER, "c9.md").sections[0].requirements
    assert first.description == "Verify that quotas are enforced."
    assert first.level == 1
    assert second.description == "Verify that, when in doubt, the agent stops."


def test_removed_requirement_keeps_its_identifier():
    removed = parse_chapter(CHAPTER, "c9.md").sections[0].requirements[2]
    assert (removed.status, removed.level) == ("removed", None)


def test_parses_appendix_and_ignores_comments_and_mappings():
    appendix = parse_chapter(APPENDIX, "ac.md")
    assert (appendix.id, appendix.kind) == ("AC", "appendix")
    assert appendix.objective == "Use AI coding tools safely."
    assert appendix.sections[0].description == "Write the workflow down."
    assert appendix.sections[0].requirements[0].id == "AC.1.1"


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("| 1 |", "| 4 |", "unrecognised requirement row"),
        ("| 1 |", "| |", "has no level"),
        ("**9.1.1**", "**9.2.1**", "not inside section"),
        ("**Verify that** quotas", "Quotas", "does not start with"),
        ("removed. | |", "removed. | 2 |", "has a level"),
        ("## Control Objective", "## Something Else", "no objective"),
        ("# C9 Orchestration", "# Orchestration", "no chapter or appendix heading"),
        ("## C9.1 Execution Budgets", "## Execution Budgets", "unexpected heading"),
    ],
)
def test_unexpected_upstream_layout_fails_loudly(old, new, message):
    with pytest.raises(ParseError, match=message):
        parse_chapter(CHAPTER.replace(old, new, 1), "c9.md")
