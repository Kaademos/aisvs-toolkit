# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Check an application's profile and assessment for integrity problems.

This does not decide whether the application is secure, and it does not set a pass mark
for coverage. It checks that what the files claim is consistent and backed up: every
"verified" has evidence, every exclusion has a reason, no accepted risk has expired.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from aisvs_toolkit import data
from aisvs_toolkit.assessment.model import (
    Assessment,
    AssessmentError,
    Questionnaire,
    check_against_catalog,
    load_assessment,
)
from aisvs_toolkit.assessment.scoring import Scorecard, score
from aisvs_toolkit.evidence import AUTOMATED_METHODS, Evidence, EvidenceError, load_evidence
from aisvs_toolkit.starter.profile import DEFAULT_ASSESSMENT, Profile, ProfileError, load_profile

ERROR, WARNING = "error", "warning"
EXPIRY_NOTICE_DAYS = 30


@dataclass(frozen=True)
class Finding:
    level: str
    code: str
    message: str
    file: str = ""


@dataclass
class Report:
    findings: list[Finding] = field(default_factory=list)
    profile: Profile | None = None
    assessment: Assessment | None = None
    scorecard: Scorecard | None = None
    evidence: Evidence | None = None

    def add(self, level: str, code: str, message: str, file: Path | str = "") -> None:
        self.findings.append(Finding(level, code, message, str(file)))

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.level == ERROR]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.level == WARNING]

    def passed(self, strict: bool = False) -> bool:
        return not self.errors and not (strict and self.warnings)


def _ids(items: list[str], limit: int = 8) -> str:
    shown = ", ".join(items[:limit])
    return shown if len(items) <= limit else f"{shown} and {len(items) - limit} more"


def _date(text: str | None) -> dt.date | None:
    try:
        return dt.date.fromisoformat(text) if text else None
    except ValueError:
        return None


def _check_profile(
    report: Report, profile: Profile, questionnaire: Questionnaire, path: Path, today: dt.date
) -> None:
    known = [c.id for c in questionnaire.capabilities]
    if unknown := sorted(set(profile.capabilities) - set(known)):
        report.add(ERROR, "profile-capability", f"unknown capabilities: {_ids(unknown)}", path)
    if missing := [c for c in known if c not in profile.capabilities]:
        report.add(
            WARNING,
            "profile-unanswered",
            f"capabilities not answered (treated as 'no'): {_ids(missing)}",
            path,
        )
    if unknown := sorted(set(profile.architectures) - set(data.architecture_ids())):
        report.add(
            ERROR,
            "profile-architecture",
            f"unknown architecture profiles: {_ids(unknown)}. "
            f"Known: {', '.join(data.architecture_ids())}",
            path,
        )
    suggested = questionnaire.suggested_level(profile.capabilities)
    if profile.target_level < suggested:
        report.add(
            WARNING,
            "profile-level",
            f"target level is {profile.target_level}; the questionnaire suggests at least "
            f"{suggested} for these capabilities",
            path,
        )
    review = _date((profile.review or {}).get("next_review_date"))
    if review and review < today:
        report.add(WARNING, "review-overdue", f"next review date {review} has passed", path)


def _check_consistency(
    report: Report, profile: Profile, assessment: Assessment, path: Path
) -> None:
    """The profile is the source of truth. The assessment must agree with it."""
    pairs = [
        ("AISVS version", profile.version, assessment.version),
        ("target level", profile.target_level, assessment.target_level),
        ("application name", profile.application["name"], assessment.application["name"]),
    ]
    for label, expected, actual in pairs:
        if expected != actual:
            report.add(
                ERROR,
                "profile-mismatch",
                f"{label} is {actual!r} in the assessment but {expected!r} in the profile",
                path,
            )
    different = sorted(
        capability
        for capability in set(profile.capabilities) | set(assessment.capabilities)
        if profile.capabilities.get(capability, False)
        != assessment.capabilities.get(capability, False)
    )
    if different:
        report.add(
            ERROR,
            "profile-mismatch",
            f"capabilities differ between the profile and the assessment: {_ids(different)}",
            path,
        )


def _check_assessment(
    report: Report, assessment: Assessment, catalog: dict[str, Any], path: Path, today: dt.date
) -> None:
    card = score(catalog, assessment)
    report.scorecard = card
    in_scope = {
        r["id"]
        for c in catalog["chapters"]
        if assessment.chapter_in_scope(c["id"])
        for s in c["sections"]
        for r in s["requirements"]
        if r["status"] == "active" and r["level"] <= assessment.target_level
    }

    unjustified = sorted(
        chapter
        for chapter, decision in assessment.scope.items()
        if not decision.get("in_scope", True) and not decision.get("justification", "").strip()
    )
    if unjustified:
        report.add(
            ERROR,
            "scope-justification",
            f"chapters excluded without a justification: {_ids(unjustified)}",
            path,
        )
    no_evidence = [
        rid
        for rid, result in assessment.results.items()
        if result.status == "verified" and not result.evidence.strip()
    ]
    if no_evidence:
        report.add(
            ERROR,
            "verified-without-evidence",
            f"marked verified but no evidence is recorded: {_ids(no_evidence)}",
            path,
        )
    no_reason = [
        rid
        for rid, result in assessment.results.items()
        if result.status == "not_applicable" and not result.notes.strip()
    ]
    if no_reason:
        report.add(
            ERROR,
            "not-applicable-without-reason",
            f"marked not applicable but no justification is in the notes: {_ids(no_reason)}",
            path,
        )

    for item in assessment.exceptions:
        expires = _date(item["expires_on"])
        label = f"exception {item['id']} for {item['requirement']}"
        if expires and expires < today:
            report.add(ERROR, "exception-expired", f"{label} expired on {expires}", path)
        elif expires and (expires - today).days <= EXPIRY_NOTICE_DAYS:
            report.add(WARNING, "exception-expiring", f"{label} expires on {expires}", path)
        status = assessment.result(item["requirement"]).status
        if status not in ("failed", "partial"):
            report.add(
                WARNING,
                "exception-unneeded",
                f"{label}: the requirement is '{status}', so an accepted risk is not expected",
                path,
            )

    planned = {item["requirement"] for item in assessment.remediation}
    excepted = {item["requirement"] for item in assessment.exceptions}
    unplanned = [
        rid
        for rid, result in assessment.results.items()
        if result.status in ("failed", "partial")
        and rid in in_scope
        and rid not in planned | excepted
        and not result.ticket.strip()
    ]
    if unplanned:
        report.add(
            WARNING,
            "gap-without-plan",
            f"failed or partial with no ticket, remediation item or exception: {_ids(unplanned)}",
            path,
        )
    for item in assessment.remediation:
        due = _date(item.get("due_date"))
        if due and due < today and item.get("state", "Open") != "Done":
            report.add(
                WARNING,
                "remediation-overdue",
                f"remediation for {item['requirement']} was due on {due}",
                path,
            )
    review = _date(assessment.application.get("next_review_date"))
    if review and review < today:
        report.add(WARNING, "review-overdue", f"next review date {review} has passed", path)


def _check_evidence(
    report: Report,
    assessment: Assessment,
    evidence: Evidence,
    catalog: dict[str, Any],
    path: Path,
    evidence_path: Path,
) -> None:
    """Compare what the assessment claims with what the automated tests showed.

    A passing test never changes a status. A failing test contradicts "verified".
    """
    if evidence.version != assessment.version:
        report.add(
            ERROR,
            "evidence-version",
            f"evidence is for AISVS {evidence.version} but the assessment is for "
            f"{assessment.version}",
            evidence_path,
        )
        return
    active = {
        r["id"]
        for c in catalog["chapters"]
        for s in c["sections"]
        for r in s["requirements"]
        if r["status"] == "active"
    }
    if unknown := sorted(set(evidence.requirements) - active):
        report.add(
            WARNING,
            "evidence-unknown",
            f"tests are linked to IDs that are not active requirements: {_ids(unknown)}",
            evidence_path,
        )
    verified = {
        rid: result for rid, result in assessment.results.items() if result.status == "verified"
    }
    failing = [rid for rid in verified if evidence.state(rid) == "failing"]
    if failing:
        report.add(
            ERROR,
            "automated-test-failing",
            f"marked verified but an automated test for it is failing: {_ids(failing)}",
            path,
        )
    missing = [
        rid
        for rid, result in verified.items()
        if result.method in AUTOMATED_METHODS and evidence.state(rid) in ("none", "not run")
    ]
    if missing:
        report.add(
            WARNING,
            "automated-evidence-missing",
            "verified by automated test, but no linked test ran in the evidence file: "
            f"{_ids(missing)}",
            path,
        )


def validate(
    repository: Path,
    profile_path: Path,
    assessment_path: Path | None = None,
    today: dt.date | None = None,
    evidence_path: Path | None = None,
) -> Report:
    """Check the profile and, when there is one, the assessment.

    ``assessment_path`` overrides the path named in the profile. Paths in the profile
    are relative to ``repository``. With ``evidence_path``, automated test results are
    compared with the assessment.
    """
    today = today or dt.date.today()
    report = Report()
    questionnaire = data.questionnaire()
    try:
        profile = report.profile = load_profile(profile_path)
    except FileNotFoundError:
        report.add(ERROR, "profile-missing", "profile file not found", profile_path)
        return report
    except ProfileError as exc:
        report.add(ERROR, "profile-invalid", str(exc), profile_path)
        return report
    if profile.version not in data.supported_versions():
        report.add(
            ERROR,
            "version-unsupported",
            f"AISVS {profile.version} is not supported. "
            f"Supported: {', '.join(data.supported_versions())}",
            profile_path,
        )
        return report
    catalog = data.load_catalog(profile.version)
    _check_profile(report, profile, questionnaire, profile_path, today)

    explicit = assessment_path is not None or profile.assessment is not None
    path = assessment_path or repository / (profile.assessment or DEFAULT_ASSESSMENT)
    if not path.is_file():
        level, hint = (ERROR, "") if explicit else (WARNING, " yet")
        report.add(level, "assessment-missing", f"no assessment file{hint}", path)
        return report
    try:
        assessment = report.assessment = load_assessment(path)
        check_against_catalog(assessment, catalog, questionnaire)
    except (AssessmentError, yaml.YAMLError) as exc:
        report.assessment = None
        report.add(ERROR, "assessment-invalid", str(exc), path)
        return report
    _check_consistency(report, profile, assessment, path)
    _check_assessment(report, assessment, catalog, path, today)
    if evidence_path is not None:
        try:
            report.evidence = load_evidence(evidence_path)
        except (EvidenceError, OSError) as exc:
            report.add(ERROR, "evidence-invalid", str(exc), evidence_path)
        else:
            _check_evidence(report, assessment, report.evidence, catalog, path, evidence_path)
    return report
