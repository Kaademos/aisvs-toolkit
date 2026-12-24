# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Load and validate assessments and the applicability questionnaire."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import Any

import jsonschema
import yaml

from aisvs_toolkit.formats import version_problem

#: Assessment statuses, as stored in YAML and as shown in the workbook.
STATUS_LABELS = {
    "verified": "Verified",
    "partial": "Partial",
    "failed": "Failed",
    "not_assessed": "Not assessed",
    "not_applicable": "Not applicable",
}
METHODS = ("Automated test", "Manual review", "Automated and manual", "Vendor assurance")
ENVIRONMENTS = ("Development", "Staging", "Production")


class AssessmentError(ValueError):
    """Raised when an assessment or questionnaire file is not valid."""


class _StringDateLoader(yaml.SafeLoader):
    """SafeLoader that keeps ISO dates as strings, so files validate the same as JSON."""


_StringDateLoader.yaml_implicit_resolvers = {
    key: [(tag, regexp) for tag, regexp in resolvers if tag != "tag:yaml.org,2002:timestamp"]
    for key, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def _load_yaml(path: Path) -> Any:
    return yaml.load(path.read_text(encoding="utf-8"), Loader=_StringDateLoader)  # noqa: S506


def assessment_schema() -> dict[str, Any]:
    text = resources.files("aisvs_toolkit.assessment").joinpath("assessment.schema.json")
    return json.loads(text.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class Capability:
    id: str
    question: str
    help: str


@dataclass(frozen=True)
class ChapterRule:
    review_if: tuple[str, ...]
    reason: str
    #: Requirements that apply even when the chapter as a whole may not.
    check_anyway: tuple[str, ...] = ()


@dataclass(frozen=True)
class Questionnaire:
    capabilities: tuple[Capability, ...]
    chapters: dict[str, ChapterRule]
    level_default: int
    #: (level, capabilities that suggest it), lowest level first.
    level_rules: tuple[tuple[int, tuple[str, ...]], ...]
    level_note: str

    def suggestion(self, chapter_id: str, answers: dict[str, bool]) -> str:
        """'Review' when a relevant capability is present, otherwise 'Confirm scope'."""
        rule = self.chapters[chapter_id]
        return "Review" if any(answers.get(c, False) for c in rule.review_if) else "Confirm scope"

    def suggested_level(self, answers: dict[str, bool]) -> int:
        levels = [
            level for level, when in self.level_rules if any(answers.get(c, False) for c in when)
        ]
        return max([self.level_default, *levels])


def _chapter_rule(rule: dict[str, Any]) -> ChapterRule:
    check_anyway = tuple(rule.get("check_anyway", ()))
    reason = rule["reason"].strip()
    if check_anyway:
        ids = ", ".join(check_anyway[:-1]) + f" and {check_anyway[-1]}" * (len(check_anyway) > 1)
        reason += f" Still check {ids or check_anyway[0]}: they apply to every AI application."
    return ChapterRule(tuple(rule["review_if"]), reason, check_anyway)


def load_questionnaire(path: Path) -> Questionnaire:
    data = _load_yaml(path)
    try:
        capabilities = tuple(
            Capability(c["id"], c["question"], c.get("help", "")) for c in data["capabilities"]
        )
        known = {c.id for c in capabilities}
        chapters = {cid: _chapter_rule(rule) for cid, rule in data["chapters"].items()}
        hint = data["level_hint"]
        questionnaire = Questionnaire(
            capabilities=capabilities,
            chapters=chapters,
            level_default=int(hint["default"]),
            level_rules=tuple(
                sorted((int(rule["level"]), tuple(rule["when"])) for rule in hint["rules"])
            ),
            level_note=hint["note"].strip(),
        )
    except (KeyError, TypeError) as exc:
        raise AssessmentError(f"{path}: malformed questionnaire ({exc})") from exc
    used = {c for rule in chapters.values() for c in rule.review_if}
    used |= {c for _level, when in questionnaire.level_rules for c in when}
    if unknown := used - known:
        raise AssessmentError(f"{path}: unknown capabilities referenced: {sorted(unknown)}")
    return questionnaire


@dataclass(frozen=True)
class Result:
    status: str = "not_assessed"
    method: str = ""
    evidence: str = ""
    owner: str = ""
    ticket: str = ""
    review_date: str = ""
    notes: str = ""


@dataclass(frozen=True)
class Assessment:
    version: str
    application: dict[str, str]
    target_level: int
    capabilities: dict[str, bool]
    scope: dict[str, dict[str, Any]] = field(default_factory=dict)
    results: dict[str, Result] = field(default_factory=dict)
    remediation: tuple[dict[str, str], ...] = ()
    exceptions: tuple[dict[str, str], ...] = ()

    def chapter_in_scope(self, chapter_id: str) -> bool:
        """A chapter is excluded only when marked out of scope *with* a justification."""
        decision = self.scope.get(chapter_id)
        if decision is None or decision.get("in_scope", True):
            return True
        return not decision.get("justification", "").strip()

    def result(self, requirement_id: str) -> Result:
        return self.results.get(requirement_id, Result())


def parse_assessment(data: Any, source: str = "assessment") -> Assessment:
    if problem := version_problem("assessment", data):
        raise AssessmentError(f"{source}: {problem}")
    errors = sorted(
        jsonschema.Draft202012Validator(assessment_schema()).iter_errors(data),
        key=lambda e: list(e.absolute_path),
    )
    if errors:
        first = errors[0]
        location = "/".join(str(p) for p in first.absolute_path) or "(top level)"
        raise AssessmentError(f"{source}: {location}: {first.message}")
    return Assessment(
        version=data["standard"]["version"],
        application=dict(data["application"]),
        target_level=data["target_level"],
        capabilities=dict(data["capabilities"]),
        scope=dict(data.get("scope", {})),
        results={rid: Result(**fields) for rid, fields in data.get("results", {}).items()},
        remediation=tuple(data.get("remediation", ())),
        exceptions=tuple(data.get("exceptions", ())),
    )


def load_assessment(path: Path) -> Assessment:
    return parse_assessment(_load_yaml(path), str(path))


def check_against_catalog(
    assessment: Assessment, catalog: dict[str, Any], questionnaire: Questionnaire
) -> None:
    """Reject references to requirements, chapters or capabilities that do not exist."""
    if assessment.version != catalog["standard"]["version"]:
        raise AssessmentError(
            f"assessment is for AISVS {assessment.version} but the catalogue is "
            f"{catalog['standard']['version']}"
        )
    chapters = {c["id"] for c in catalog["chapters"]}
    active = {
        r["id"]
        for c in catalog["chapters"]
        for s in c["sections"]
        for r in s["requirements"]
        if r["status"] == "active"
    }
    referenced = (
        set(assessment.results)
        | {item["requirement"] for item in assessment.remediation}
        | {item["requirement"] for item in assessment.exceptions}
    )
    if unknown := sorted(referenced - active):
        raise AssessmentError(f"unknown or removed requirement IDs: {', '.join(unknown)}")
    if unknown := sorted(set(assessment.scope) - chapters):
        raise AssessmentError(f"unknown chapters in scope: {', '.join(unknown)}")
    known_capabilities = {c.id for c in questionnaire.capabilities}
    if unknown := sorted(set(assessment.capabilities) - known_capabilities):
        raise AssessmentError(f"unknown capabilities: {', '.join(unknown)}")
