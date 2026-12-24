# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""One row per in-scope requirement: the shared input of ``scope``, ``report`` and ``export``."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from aisvs_toolkit.assessment.model import Assessment, Questionnaire
from aisvs_toolkit.assessment.scoring import effective_status
from aisvs_toolkit.evidence import Evidence
from aisvs_toolkit.guidance.profiles import ArchitectureProfile

#: Why a requirement appears where it does in ``aisvs scope``.
START_HERE, REVIEW, CONFIRM = "Start here", "Review", "Confirm scope"
PRIORITIES = (START_HERE, REVIEW, CONFIRM)


@dataclass(frozen=True)
class Row:
    id: str
    versioned_id: str
    chapter: str
    chapter_title: str
    section: str
    section_title: str
    level: int
    description: str
    priority: str
    status: str
    counted_as: str
    method: str
    evidence: str
    owner: str
    ticket: str
    review_date: str
    notes: str
    automated_tests: str
    automated_state: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


COLUMNS = tuple(Row.__dataclass_fields__)


def build_rows(
    catalog: dict[str, Any],
    *,
    target_level: int,
    capabilities: dict[str, bool],
    questionnaire: Questionnaire,
    assessment: Assessment | None = None,
    architectures: tuple[ArchitectureProfile, ...] = (),
    evidence: Evidence | None = None,
) -> list[Row]:
    """Rows for every active requirement in scope, in catalogue order."""
    version = catalog["standard"]["version"]
    focus = {section for profile in architectures for section, _reason in profile.focus}
    rows = []
    for chapter in catalog["chapters"]:
        if assessment and not assessment.chapter_in_scope(chapter["id"]):
            continue
        suggestion = questionnaire.suggestion(chapter["id"], capabilities)
        for section in chapter["sections"]:
            for requirement in section["requirements"]:
                if requirement["status"] != "active" or requirement["level"] > target_level:
                    continue
                rid = requirement["id"]
                result = assessment.result(rid) if assessment else None
                rows.append(
                    Row(
                        id=rid,
                        versioned_id=f"v{version}-{rid}",
                        chapter=chapter["id"],
                        chapter_title=chapter["title"],
                        section=section["id"],
                        section_title=section["title"],
                        level=requirement["level"],
                        description=requirement["description"],
                        priority=START_HERE if section["id"] in focus else suggestion,
                        status=result.status if result else "not_assessed",
                        counted_as=effective_status(result) if result else "not_assessed",
                        method=result.method if result else "",
                        evidence=result.evidence if result else "",
                        owner=result.owner if result else "",
                        ticket=result.ticket if result else "",
                        review_date=result.review_date if result else "",
                        notes=result.notes if result else "",
                        automated_tests=evidence.summary(rid) if evidence else "",
                        automated_state=evidence.state(rid) if evidence else "",
                    )
                )
    return rows


def by_priority(rows: list[Row]) -> list[Row]:
    """Most relevant first: architecture focus, then 'Review', then 'Confirm scope'.

    Within a group, Level 1 comes first. The sort is stable, so catalogue order is kept.
    """
    return sorted(rows, key=lambda row: (PRIORITIES.index(row.priority), row.level))
