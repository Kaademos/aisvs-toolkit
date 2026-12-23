# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Scoring rules for an assessment.

These are the same rules the workbook implements with spreadsheet formulas. Tests
compare the two, so a change here must be mirrored in ``toolbox/workbook.py``.

The score is **verification coverage**: verified requirements divided by applicable
requirements. It is not a maturity score.

Rules:

* A requirement is *in scope* when its level is at or below the target level and its
  chapter has not been excluded with a justification.
* ``verified`` counts only when evidence is recorded. Without evidence it counts as
  ``not_assessed``.
* ``not_applicable`` counts only when a justification is recorded in the notes.
  Without one it counts as ``not_assessed``.
* Justified ``not_applicable`` requirements are left out of the coverage calculation.
* Accepted risks (exceptions) never change a status.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from aisvs_toolkit.assessment.model import Assessment, Result

COUNTED = ("verified", "partial", "failed", "not_assessed", "not_applicable")


def effective_status(result: Result) -> str:
    if result.status == "verified" and not result.evidence.strip():
        return "not_assessed"
    if result.status == "not_applicable" and not result.notes.strip():
        return "not_assessed"
    return result.status


@dataclass
class Tally:
    counts: dict[str, int] = field(default_factory=lambda: dict.fromkeys(COUNTED, 0))

    @property
    def in_scope(self) -> int:
        return sum(self.counts.values())

    @property
    def applicable(self) -> int:
        return self.in_scope - self.counts["not_applicable"]

    @property
    def gaps(self) -> int:
        return self.applicable - self.counts["verified"]

    @property
    def coverage(self) -> float | None:
        """Verified ÷ applicable, or ``None`` when nothing is applicable."""
        return self.counts["verified"] / self.applicable if self.applicable else None


@dataclass
class Scorecard:
    overall: Tally = field(default_factory=Tally)
    by_chapter: dict[str, Tally] = field(default_factory=dict)
    by_level: dict[int, Tally] = field(default_factory=dict)
    verified_without_evidence: int = 0
    not_applicable_without_justification: int = 0
    chapters_excluded_without_justification: int = 0

    @property
    def target_demonstrated(self) -> bool:
        return self.overall.applicable > 0 and self.overall.gaps == 0


def score(catalog: dict[str, Any], assessment: Assessment) -> Scorecard:
    card = Scorecard(by_level={level: Tally() for level in (1, 2, 3)})
    for chapter in catalog["chapters"]:
        tally = card.by_chapter.setdefault(chapter["id"], Tally())
        decision = assessment.scope.get(chapter["id"], {})
        if not decision.get("in_scope", True) and not decision.get("justification", "").strip():
            card.chapters_excluded_without_justification += 1
        in_scope_chapter = assessment.chapter_in_scope(chapter["id"])
        for section in chapter["sections"]:
            for requirement in section["requirements"]:
                if requirement["status"] != "active":
                    continue
                if not in_scope_chapter or requirement["level"] > assessment.target_level:
                    continue
                result = assessment.result(requirement["id"])
                status = effective_status(result)
                if result.status == "verified" and status != "verified":
                    card.verified_without_evidence += 1
                if result.status == "not_applicable" and status != "not_applicable":
                    card.not_applicable_without_justification += 1
                for bucket in (card.overall, tally, card.by_level[requirement["level"]]):
                    bucket.counts[status] += 1
    return card
