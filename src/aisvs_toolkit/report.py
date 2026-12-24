# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Markdown report of an assessment, and the CSV and JSON exports."""

from __future__ import annotations

import csv
import datetime as dt
import io
import json
from typing import Any

from aisvs_toolkit.assessment.model import METHODS, STATUS_LABELS, Assessment
from aisvs_toolkit.assessment.scoring import Scorecard, Tally
from aisvs_toolkit.evidence import AUTOMATED_METHODS, Evidence
from aisvs_toolkit.rows import COLUMNS, Row
from aisvs_toolkit.starter.validate import Finding


def _percent(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.0%}"


def _cell(text: Any) -> str:
    return " ".join(str(text or "").split()).replace("|", "\\|")


def _tally_row(label: str, tally: Tally) -> str:
    counts = tally.counts
    return (
        f"| {label} | {tally.in_scope} | {counts['verified']} | {counts['partial']} "
        f"| {counts['failed']} | {counts['not_assessed']} | {counts['not_applicable']} "
        f"| {_percent(tally.coverage)} |"
    )


TALLY_HEADER = [
    "In scope | Verified | Partial | Failed | Not assessed | Not applicable | Coverage |",
    "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
]


def automated_note(row: Row) -> str:
    """What the automated result means next to the recorded status."""
    verified = row.counted_as == "verified"
    if row.automated_state == "failing":
        return "A test is failing. This contradicts 'verified'" if verified else "A test is failing"
    if row.automated_state == "passing":
        if verified:
            return "Tests pass and a person has recorded it as verified"
        return "Tests pass. Not verified until a person reviews it"
    if row.automated_state == "not run":
        return "Linked tests did not run"
    if verified and row.method in AUTOMATED_METHODS:
        return "Recorded as verified by automated test, but no linked test was found"
    return ""


def markdown_report(
    *,
    name: str,
    version: str,
    target_level: int,
    rows: list[Row],
    card: Scorecard,
    catalog: dict[str, Any],
    assessment: Assessment | None,
    evidence: Evidence | None,
    findings: list[Finding],
    today: dt.date,
) -> str:
    overall = card.overall
    demonstrated = "Yes" if card.target_demonstrated else f"No ({overall.gaps} gaps)"
    lines = [
        f"# AISVS assessment report: {name}",
        "",
        f"OWASP AISVS {version}, target level {target_level}. Generated on {today}.",
        "",
        "## Summary",
        "",
        "| | |",
        "| --- | ---: |",
        f"| Requirements in scope | {overall.in_scope} |",
        f"| Applicable | {overall.applicable} |",
        f"| Verified with evidence | {overall.counts['verified']} |",
        f"| Partial | {overall.counts['partial']} |",
        f"| Failed | {overall.counts['failed']} |",
        f"| Not assessed | {overall.counts['not_assessed']} |",
        f"| **Evidence-backed coverage** | **{_percent(overall.coverage)}** |",
        f"| Target level demonstrated | {demonstrated} |",
        "",
        "Coverage is verified requirements divided by applicable requirements. It is not a "
        "maturity score. Accepted risks never count as verified.",
        "",
        "## Coverage by chapter",
        "",
        "| Chapter | " + TALLY_HEADER[0],
        TALLY_HEADER[1],
    ]
    titles = {c["id"]: c["title"] for c in catalog["chapters"]}
    for chapter_id, tally in card.by_chapter.items():
        if tally.in_scope:
            lines.append(_tally_row(f"{chapter_id} {_cell(titles[chapter_id])}", tally))
    excluded = [cid for cid, tally in card.by_chapter.items() if not tally.in_scope]
    if excluded:
        lines += ["", f"Chapters with nothing in scope: {', '.join(excluded)}."]
    lines += ["", "## Coverage by level", "", "| Level | " + TALLY_HEADER[0], TALLY_HEADER[1]]
    lines += [
        _tally_row(f"Level {level}", tally)
        for level, tally in card.by_level.items()
        if level <= target_level
    ]

    verified = [row for row in rows if row.counted_as == "verified"]
    lines += [
        "",
        "## How verified requirements were checked",
        "",
        "The method is what a person recorded in the assessment.",
        "",
        "| Method | Verified requirements |",
        "| --- | ---: |",
    ]
    for method in (*METHODS, ""):
        count = sum(1 for row in verified if row.method == method)
        if count or method:
            lines.append(f"| {method or 'Not stated'} | {count} |")

    if evidence is not None:
        tested = [row for row in rows if row.automated_state != "none"]
        claimed = [
            row
            for row in verified
            if row.method in AUTOMATED_METHODS and row.automated_state == "none"
        ]
        lines += [
            "",
            "## Automated test results",
            "",
            f"From the evidence file ({evidence.tool or 'unknown tool'}). These are results "
            "of test runs. They are shown next to the recorded status and never change it: "
            "a passing test is evidence for the behaviour it checks, not proof that the "
            "whole requirement is met.",
            "",
        ]
        if tested or claimed:
            lines += [
                "| Requirement | Level | Tests | Recorded status | Note |",
                "| --- | :---: | --- | --- | --- |",
            ]
            lines += [
                f"| `{row.versioned_id}` | {row.level} | {row.automated_tests or 'none'} "
                f"| {STATUS_LABELS[row.counted_as]} | {automated_note(row)} |"
                for row in rows
                if row in tested or row in claimed
            ]
        else:
            lines.append("No test in the evidence file is linked to a requirement in scope.")

    gaps = [row for row in rows if row.counted_as in ("failed", "partial")]
    lines += ["", "## Gaps", ""]
    if gaps:
        plans = {i["requirement"]: i for i in (assessment.remediation if assessment else ())}
        lines += [
            "| Requirement | Level | Status | Gap | Owner | Ticket | Due |",
            "| --- | :---: | --- | --- | --- | --- | --- |",
        ]
        for row in gaps:
            plan = plans.get(row.id, {})
            lines.append(
                f"| `{row.versioned_id}` | {row.level} | {STATUS_LABELS[row.counted_as]} "
                f"| {_cell(plan.get('gap') or row.notes)} "
                f"| {_cell(plan.get('owner') or row.owner)} "
                f"| {_cell(plan.get('ticket') or row.ticket)} | {_cell(plan.get('due_date'))} |"
            )
    else:
        lines.append("No requirement is recorded as failed or partial.")

    exceptions = assessment.exceptions if assessment else ()
    if exceptions:
        lines += [
            "",
            "## Accepted risks",
            "",
            "An accepted risk does not change the status of its requirement.",
            "",
            "| ID | Requirement | Risk | Approved by | Expires |",
            "| --- | --- | --- | --- | --- |",
        ]
        lines += [
            f"| {_cell(item['id'])} | `v{version}-{item['requirement']}` | {_cell(item['risk'])} "
            f"| {_cell(item['approved_by'])} | {item['expires_on']} |"
            for item in exceptions
        ]

    lines += ["", "## Checks", ""]
    if findings:
        lines += ["| Level | Finding |", "| --- | --- |"]
        lines += [
            f"| {finding.level.capitalize()} | {_cell(finding.message)} (`{finding.code}`) |"
            for finding in findings
        ]
    else:
        lines.append("`aisvs validate` found no problems.")
    lines += [
        "",
        "---",
        "",
        f"Requirement IDs refer to OWASP AISVS {version}, © The AISVS Project, CC BY-SA 4.0. "
        "Report generated by AISVS Toolkit, an independent project that is not affiliated "
        "with OWASP.",
    ]
    return "\n".join(lines) + "\n"


def rows_csv(rows: list[Row]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(COLUMNS)
    for row in rows:
        values = row.to_dict()
        # Cells that start with =, +, - or @ could run as formulas in a spreadsheet.
        writer.writerow(
            [
                f"'{value}"
                if isinstance(value, str) and value.startswith(("=", "+", "-", "@"))
                else value
                for value in (values[column] for column in COLUMNS)
            ]
        )
    return buffer.getvalue()


def rows_json(
    rows: list[Row], *, name: str, version: str, target_level: int, card: Scorecard
) -> str:
    overall = card.overall
    document = {
        "schema_version": "1.0.0",
        "standard": {"id": "OWASP-AISVS", "version": version},
        "application": name,
        "target_level": target_level,
        "summary": {
            "in_scope": overall.in_scope,
            "applicable": overall.applicable,
            **overall.counts,
            "coverage": overall.coverage,
            "target_demonstrated": card.target_demonstrated,
        },
        "requirements": [row.to_dict() for row in rows],
    }
    return json.dumps(document, indent=2, ensure_ascii=False) + "\n"
