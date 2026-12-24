# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Draft one issue for each failed or partial requirement in an assessment."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from aisvs_toolkit.assessment.model import STATUS_LABELS, Assessment
from aisvs_toolkit.guidance.model import Guidance

GAP_STATUSES = ("failed", "partial")
BASE_LABELS = ("aisvs", "ai-security")
GUIDANCE_URL = "https://github.com/Kaademos/aisvs-toolkit/blob/main/guidance"


@dataclass(frozen=True)
class IssueDraft:
    requirement: str
    versioned_id: str
    title: str
    labels: tuple[str, ...]
    body: str

    @property
    def filename(self) -> str:
        return f"{self.versioned_id}.md"


def _anchor(requirement_id: str) -> str:
    return requirement_id.lower().replace(".", "")


def _field(label: str, value: str | None) -> str:
    return f"| {label} | {(value or '').replace('|', '/') or 'Not set'} |"


def _draft(
    chapter: dict[str, Any],
    section: dict[str, Any],
    requirement: dict[str, Any],
    assessment: Assessment,
    guidance: Guidance | None,
    license_info: dict[str, Any],
) -> IssueDraft:
    rid = requirement["id"]
    version = assessment.version
    versioned = f"v{version}-{rid}"
    result = assessment.result(rid)
    plan = next((i for i in assessment.remediation if i["requirement"] == rid), {})
    exception = next((i for i in assessment.exceptions if i["requirement"] == rid), None)

    summary = plan.get("action") or f"Meet AISVS requirement {rid} ({section['title']})"
    lines = [
        f"**AISVS requirement:** `{versioned}` (Level {requirement['level']}, "
        f"{chapter['id']} {chapter['title']})",
        "",
        f"> {requirement['description']}",
        "",
        f"_Requirement text: {license_info['attribution']}_",
        "",
        "| | |",
        "| --- | --- |",
        _field("Current status", STATUS_LABELS[result.status]),
        _field("Gap", plan.get("gap") or result.notes),
        _field("Owner", plan.get("owner") or result.owner),
        _field("Priority", plan.get("priority")),
        _field("Due date", plan.get("due_date")),
    ]
    if exception:
        lines.append(
            _field(
                "Accepted risk",
                f"{exception['id']}, expires {exception['expires_on']}. "
                "The requirement still counts as not met.",
            )
        )
    if plan.get("action"):
        lines += ["", "## Planned work", "", plan["action"]]
    criteria = ["The requirement above is met."]
    if guidance:
        lines += [
            "",
            "## Suggested implementation",
            "",
            guidance.build,
            "",
            f"**Why it matters.** {guidance.why}",
            "",
            f"[Developer guidance for {rid}]"
            f"({GUIDANCE_URL}/v{version}/{chapter['id']}.md#{_anchor(rid)}). "
            "This is AISVS Toolkit guidance, not part of the standard.",
        ]
        criteria.append(f"This check passes: {guidance.test}")
        evidence = ["", "## Evidence to close this issue", "", "One or more of:", ""]
        evidence += [f"- {item}" for item in guidance.evidence]
    else:
        evidence = []
    criteria += [
        "An automated test or a recorded review demonstrates it.",
        f"The assessment shows `{rid}` as verified, with a link to the evidence.",
    ]
    lines += ["", "## Acceptance criteria", ""]
    lines += [f"- [ ] {item}" for item in criteria]
    lines += evidence
    return IssueDraft(
        requirement=rid,
        versioned_id=versioned,
        title=f"[{versioned}] {summary}",
        labels=(*BASE_LABELS, f"aisvs-l{requirement['level']}"),
        body="\n".join(lines) + "\n",
    )


def draft_issues(
    catalog: dict[str, Any],
    assessment: Assessment,
    guidance: dict[str, Guidance],
    *,
    include_ticketed: bool = False,
) -> list[IssueDraft]:
    """Issue drafts for in-scope failed and partial requirements, in catalogue order.

    Requirements that already have a ticket are skipped unless ``include_ticketed``.
    """
    ticketed = {i["requirement"] for i in assessment.remediation if i.get("ticket", "").strip()}
    drafts = []
    for chapter in catalog["chapters"]:
        if not assessment.chapter_in_scope(chapter["id"]):
            continue
        for section in chapter["sections"]:
            for requirement in section["requirements"]:
                rid = requirement["id"]
                result = assessment.result(rid)
                if (
                    requirement["status"] != "active"
                    or requirement["level"] > assessment.target_level
                    or result.status not in GAP_STATUSES
                ):
                    continue
                if not include_ticketed and (rid in ticketed or result.ticket.strip()):
                    continue
                drafts.append(
                    _draft(
                        chapter,
                        section,
                        requirement,
                        assessment,
                        guidance.get(rid),
                        catalog["license"],
                    )
                )
    return drafts
