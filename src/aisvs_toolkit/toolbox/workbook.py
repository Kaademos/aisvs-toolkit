# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Build the assessment workbook from the catalogue and the applicability questionnaire.

Only functions that behave the same in Excel, Google Sheets and LibreOffice are used
(IF, AND, OR, COUNTIF, COUNTIFS, INDEX, MATCH, IFERROR, TODAY). The scoring formulas
mirror ``aisvs_toolkit.assessment.scoring``; keep the two in step.
"""

from __future__ import annotations

import datetime as dt
import io
import re
import zipfile
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.worksheet import Worksheet

from aisvs_toolkit import __version__
from aisvs_toolkit.assessment.model import (
    ENVIRONMENTS,
    METHODS,
    STATUS_LABELS,
    Assessment,
    Questionnaire,
)
from aisvs_toolkit.guidance.model import LABELS, Guidance

REPOSITORY_URL = "https://github.com/Kaademos/aisvs-toolkit"
#: Fixed timestamp so that rebuilding the workbook does not change the file.
BUILD_TIMESTAMP = dt.datetime(2026, 1, 1, 0, 0, 0)

S_START = "Start Here"
S_PROFILE = "Application Profile"
S_APPLICABILITY = "Applicability"
S_ASSESS = "Self-Assessment"
S_GUIDANCE = "Developer Guidance"
S_SCORE = "Scorecard"
S_EVIDENCE = "Evidence Register"
S_ROADMAP = "Remediation Roadmap"
S_EXCEPTIONS = "Risk Exceptions"
S_REQUIREMENTS = "AISVS Requirements"
S_CHANGELOG = "Change Log"
S_ABOUT = "About & License"

STATUSES = tuple(STATUS_LABELS.values())
TABLE_ROWS = 200  # empty rows prepared in the register, roadmap and exception sheets

NAVY = "1F3864"
FILL_TITLE = PatternFill("solid", fgColor=NAVY)
FILL_HEADER = PatternFill("solid", fgColor="D9E1F2")
FILL_INPUT = PatternFill("solid", fgColor="FFF9E5")
FILL_FORMULA = PatternFill("solid", fgColor="F2F2F2")
FILL_NOTE = PatternFill("solid", fgColor="EAF3FB")
STATUS_FILLS = {
    "Verified": "C6EFCE",
    "Partial": "FFEB9C",
    "Failed": "FFC7CE",
    "Not assessed": "E7E6E6",
    "Not applicable": "DDEBF7",
}
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="top")


def _ref(sheet: str, cell_range: str) -> str:
    return f"'{sheet}'!{cell_range}"


def _text(cell, value: Any) -> None:
    """Write user-supplied text so that it can never be interpreted as a formula."""
    cell.value = value
    if isinstance(value, str):
        cell.data_type = "s"


def _date(value: str) -> dt.date | str:
    try:
        return dt.date.fromisoformat(value)
    except (TypeError, ValueError):
        return value or ""


def _title(ws: Worksheet, title: str, subtitle: str, width: int) -> None:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=width)
    ws["A1"] = title
    ws["A1"].font = Font(bold=True, size=16, color="FFFFFF")
    ws["A1"].fill = FILL_TITLE
    ws["A1"].alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 30
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=width)
    ws["A2"] = subtitle
    ws["A2"].alignment = WRAP
    ws["A2"].font = Font(italic=True, color="404040")
    ws.row_dimensions[2].height = 34


def _header(ws: Worksheet, row: int, labels: list[str], start_col: int = 1) -> None:
    for offset, label in enumerate(labels):
        cell = ws.cell(row=row, column=start_col + offset, value=label)
        cell.font = Font(bold=True, color=NAVY)
        cell.fill = FILL_HEADER
        cell.border = BORDER
        cell.alignment = Alignment(wrap_text=True, vertical="center")


def _widths(ws: Worksheet, widths: list[float]) -> None:
    for index, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(index)].width = width


def _list_validation(ws: Worksheet, options: tuple[str, ...] | list[str], cells: str) -> None:
    validation = DataValidation(
        type="list", formula1='"' + ",".join(options) + '"', allow_blank=True
    )
    validation.error = "Choose a value from the list."
    validation.errorTitle = "Invalid value"
    ws.add_data_validation(validation)
    validation.add(cells)


def _status_colours(ws: Worksheet, cells: str) -> None:
    for status, colour in STATUS_FILLS.items():
        ws.conditional_formatting.add(
            cells,
            CellIsRule(
                operator="equal", formula=[f'"{status}"'], fill=PatternFill("solid", bgColor=colour)
            ),
        )


class _Layout:
    """Cell positions that formulas on other sheets need to refer to."""

    profile_target = "$B$11"
    cap_first_row = 5
    hint_row: int
    chapter_first_row: int
    chapter_last_row: int
    assess_first_row = 2
    assess_last_row: int


def _active_requirements(catalog: dict[str, Any]) -> list[tuple[dict, dict, dict]]:
    return [
        (chapter, section, requirement)
        for chapter in catalog["chapters"]
        for section in chapter["sections"]
        for requirement in section["requirements"]
        if requirement["status"] == "active"
    ]


# --------------------------------------------------------------------------- sheets


def _start_here(ws: Worksheet, catalog: dict[str, Any], with_guidance: bool) -> None:
    version = catalog["standard"]["version"]
    _title(
        ws,
        "AISVS Assessment Toolbox",
        f"Self-assessment workbook for OWASP AISVS {version}. An independent community "
        "tool: not an official OWASP product.",
        2,
    )
    _widths(ws, [26, 110])
    rows: list[tuple[str, str]] = [
        ("What this is", ""),
        (
            "",
            "A workbook your team fills in to check an AI application against the OWASP AI "
            "Security Verification Standard (AISVS), record evidence, and track what is "
            "left to do.",
        ),
        ("How to use it", ""),
        ("Step 1", f"'{S_PROFILE}': describe the application and choose a target level."),
        (
            "Step 2",
            f"'{S_APPLICABILITY}': answer eight yes/no questions. The sheet suggests which "
            "chapters to review. Exclude a chapter only with a written justification.",
        ),
        (
            "Step 3",
            f"'{S_ASSESS}': filter 'In scope' to Yes. For each requirement choose a status "
            "and link the evidence."
            + (
                f" '{S_GUIDANCE}' explains each requirement in plain English: what to "
                "build, how to test it and what evidence to keep."
                if with_guidance
                else ""
            ),
        ),
        (
            "Step 4",
            f"'{S_ROADMAP}': list the work needed for every Partial or Failed requirement.",
        ),
        (
            "Step 5",
            f"'{S_EXCEPTIONS}': record risks that have been formally accepted, with an "
            "expiry date.",
        ),
        ("Step 6", f"'{S_SCORE}': review coverage and share it with your AppSec team."),
        ("Statuses", ""),
        ("Verified", "The requirement is met and reviewed evidence is linked."),
        ("Partial", "Something is implemented but the requirement is not fully met."),
        ("Failed", "The requirement is not met."),
        ("Not assessed", "Nobody has checked yet. This is the starting value."),
        ("Not applicable", "The requirement cannot apply. A justification is required."),
        ("Rules the scorecard follows", ""),
        ("Coverage", "Verified requirements divided by applicable requirements."),
        (
            "Evidence",
            "'Verified' without evidence is counted as 'Not assessed'. 'Not applicable' "
            "without a justification is counted as 'Not assessed'.",
        ),
        (
            "Accepted risk",
            "An accepted risk never turns a Failed or Partial requirement into a pass.",
        ),
        (
            "Not a maturity score",
            "A high percentage does not mean the target level is achieved. Every applicable "
            "requirement must be verified, or the gap reported openly.",
        ),
        ("Colours", ""),
        ("Yellow cells", "For you to fill in."),
        ("Grey cells", "Calculated. Please do not overwrite them."),
        ("Good to know", ""),
        (
            "ASVS",
            "AISVS covers the AI-specific parts of an application. Assess the rest against "
            "OWASP ASVS at the same level.",
        ),
        (
            "Guidance",
            "The applicability suggestions, the developer guidance and this workbook's "
            "layout are AISVS Toolkit guidance. Only the requirement text comes from "
            "OWASP AISVS.",
        ),
        ("Help", f"{REPOSITORY_URL}/blob/main/docs/assessment-toolbox.md"),
    ]
    for row, (label, text) in enumerate(rows, start=4):
        a, b = ws.cell(row=row, column=1, value=label), ws.cell(row=row, column=2, value=text)
        b.alignment = WRAP
        a.alignment = WRAP
        if not text:
            a.font = Font(bold=True, size=12, color=NAVY)
        else:
            a.font = Font(bold=True)
        if label == "Yellow cells":
            a.fill = FILL_INPUT
        elif label == "Grey cells":
            a.fill = FILL_FORMULA


PROFILE_FIELDS = (
    ("name", "Application name", "The name your team uses."),
    ("repository", "Repository", "Link to the source repository."),
    ("owner", "Business or system owner", "Who is accountable for the application."),
    ("team", "Development team", ""),
    ("environment", "Environment", "Development, Staging or Production."),
    ("architecture", "AI architecture summary", "Models, data sources, tools and integrations."),
)
PROFILE_PEOPLE = (
    ("assessment_lead", "Assessment lead", "Who coordinates this assessment."),
    ("assessment_date", "Assessment date", "YYYY-MM-DD"),
    ("appsec_reviewer", "AppSec reviewer", "Who reviews evidence and exceptions."),
    ("next_review_date", "Next review date", "Reassess after significant changes."),
)


def _profile(
    ws: Worksheet, catalog: dict[str, Any], assessment: Assessment | None, layout: _Layout
) -> None:
    _title(ws, S_PROFILE, "Describe the application being assessed.", 3)
    _widths(ws, [30, 60, 60])
    _header(ws, 4, ["Field", "Value", "Help"])
    app = assessment.application if assessment else {}

    row = 5
    for key, label, help_text in PROFILE_FIELDS:
        ws.cell(row=row, column=1, value=label).font = Font(bold=True)
        value = ws.cell(row=row, column=2)
        _text(value, app.get(key, ""))
        value.fill, value.alignment, value.border = FILL_INPUT, WRAP, BORDER
        ws.cell(row=row, column=3, value=help_text).alignment = WRAP
        if key == "environment":
            _list_validation(ws, ENVIRONMENTS, f"B{row}")
        row += 1

    # Row 11: target level. Other sheets refer to this cell.
    assert f"$B${row}" == layout.profile_target  # noqa: S101
    ws.cell(row=row, column=1, value="Target AISVS level").font = Font(bold=True)
    target = ws.cell(row=row, column=2, value=assessment.target_level if assessment else 2)
    target.fill, target.border, target.alignment = FILL_INPUT, BORDER, Alignment(horizontal="left")
    _list_validation(ws, ("1", "2", "3"), f"B{row}")
    ws.cell(
        row=row,
        column=3,
        value="1 = baseline, 2 = standard (suggested for most production systems), "
        "3 = advanced. Each level includes the levels below it.",
    ).alignment = WRAP
    row += 1

    ws.cell(row=row, column=1, value="Suggested minimum level").font = Font(bold=True)
    hint = ws.cell(row=row, column=2, value=f"={_ref(S_APPLICABILITY, f'$C${layout.hint_row}')}")
    hint.fill, hint.border, hint.alignment = FILL_FORMULA, BORDER, Alignment(horizontal="left")
    ws.cell(
        row=row, column=3, value=f"From the '{S_APPLICABILITY}' sheet. A hint, not a decision."
    ).alignment = WRAP
    row += 1

    for key, label, help_text in PROFILE_PEOPLE:
        ws.cell(row=row, column=1, value=label).font = Font(bold=True)
        value = ws.cell(row=row, column=2)
        raw = app.get(key, "")
        if key.endswith("_date"):
            value.value = _date(raw)
            value.number_format = "yyyy-mm-dd"
        else:
            _text(value, raw)
        value.fill, value.border, value.alignment = FILL_INPUT, BORDER, Alignment(horizontal="left")
        ws.cell(row=row, column=3, value=help_text).alignment = WRAP
        row += 1

    row += 1
    for label, text in (
        ("Standard", f"OWASP AISVS {catalog['standard']['version']}"),
        ("Toolbox version", __version__),
    ):
        ws.cell(row=row, column=1, value=label).font = Font(bold=True)
        ws.cell(row=row, column=2, value=text).fill = FILL_FORMULA
        row += 1


def _applicability(
    ws: Worksheet,
    catalog: dict[str, Any],
    questionnaire: Questionnaire,
    assessment: Assessment | None,
    layout: _Layout,
) -> None:
    _title(
        ws,
        S_APPLICABILITY,
        "Answer the questions, then confirm which chapters are in scope. Suggestions are "
        "AISVS Toolkit guidance, not an official OWASP rule. Review requirements before "
        "you exclude a chapter.",
        8,
    )
    _widths(ws, [22, 62, 16, 58, 14, 50, 16, 26])
    answers = assessment.capabilities if assessment else {}

    _header(ws, 4, ["Capability", "Question", "Answer", "Help"])
    cap_rows: dict[str, int] = {}
    for offset, capability in enumerate(questionnaire.capabilities):
        row = layout.cap_first_row + offset
        cap_rows[capability.id] = row
        ws.cell(row=row, column=1, value=capability.id)
        ws.cell(row=row, column=2, value=capability.question).alignment = WRAP
        answer = ws.cell(row=row, column=3, value="Yes" if answers.get(capability.id) else "No")
        answer.fill, answer.border, answer.alignment = FILL_INPUT, BORDER, CENTER
        ws.cell(row=row, column=4, value=capability.help).alignment = WRAP
    last_cap = layout.cap_first_row + len(questionnaire.capabilities) - 1
    _list_validation(ws, ("Yes", "No"), f"C{layout.cap_first_row}:C{last_cap}")

    # Suggested minimum level (referenced from the profile sheet).
    hint_row = layout.hint_row
    ws.cell(row=hint_row, column=2, value="Suggested minimum target level").font = Font(bold=True)
    formula = str(questionnaire.level_default)
    for level, when in questionnaire.level_rules:
        raised = ",".join(f'$C${cap_rows[c]}="Yes"' for c in when)
        formula = f"IF(OR({raised}),{level},{formula})"
    hint = ws.cell(
        row=hint_row,
        column=3,
        value=f"={formula}",
    )
    hint.fill, hint.border, hint.alignment = FILL_FORMULA, BORDER, CENTER
    ws.cell(row=hint_row, column=4, value=questionnaire.level_note).alignment = WRAP

    header_row = hint_row + 2
    _header(
        ws,
        header_row,
        [
            "Chapter",
            "Title",
            "Suggestion",
            "Why",
            "In scope?",
            "Justification (required to exclude)",
            "Counted in scope",
            "Check",
        ],
    )
    layout.chapter_first_row = header_row + 1
    for offset, chapter in enumerate(catalog["chapters"]):
        row = layout.chapter_first_row + offset
        rule = questionnaire.chapters[chapter["id"]]
        decision = (assessment.scope if assessment else {}).get(chapter["id"], {})
        ws.cell(row=row, column=1, value=chapter["id"]).font = Font(bold=True)
        ws.cell(row=row, column=2, value=chapter["title"]).alignment = WRAP
        conditions = ",".join(f'$C${cap_rows[c]}="Yes"' for c in rule.review_if)
        suggestion = ws.cell(
            row=row, column=3, value=f'=IF(OR({conditions}),"Review","Confirm scope")'
        )
        suggestion.fill, suggestion.border = FILL_FORMULA, BORDER
        ws.cell(row=row, column=4, value=rule.reason).alignment = WRAP
        in_scope = ws.cell(
            row=row, column=5, value="Yes" if decision.get("in_scope", True) else "No"
        )
        in_scope.fill, in_scope.border, in_scope.alignment = FILL_INPUT, BORDER, CENTER
        justification = ws.cell(row=row, column=6)
        _text(justification, decision.get("justification", ""))
        justification.fill, justification.border, justification.alignment = FILL_INPUT, BORDER, WRAP
        counted = ws.cell(row=row, column=7, value=f'=IF(AND(E{row}="No",F{row}<>""),"No","Yes")')
        counted.fill, counted.border, counted.alignment = FILL_FORMULA, BORDER, CENTER
        check = ws.cell(
            row=row,
            column=8,
            value=f'=IF(AND(E{row}="No",F{row}=""),"Add a justification","")',
        )
        check.font = Font(bold=True, color="C00000")
    layout.chapter_last_row = layout.chapter_first_row + len(catalog["chapters"]) - 1
    _list_validation(ws, ("Yes", "No"), f"E{layout.chapter_first_row}:E{layout.chapter_last_row}")
    ws.conditional_formatting.add(
        f"C{layout.chapter_first_row}:C{layout.chapter_last_row}",
        CellIsRule(
            operator="equal", formula=['"Review"'], fill=PatternFill("solid", bgColor="C6EFCE")
        ),
    )
    ws.freeze_panes = "C5"


ASSESS_COLUMNS = [
    ("Requirement ID", 16),
    ("Chapter", 9),
    ("Section", 30),
    ("Level", 7),
    ("Requirement (OWASP AISVS text)", 70),
    ("In scope", 9),
    ("Status", 15),
    ("Verification method", 20),
    ("Evidence (link or register ID)", 34),
    ("Owner", 18),
    ("Remediation ticket", 18),
    ("Review date", 13),
    ("Notes / justification", 40),
    ("Counted as", 15),
]


def _self_assessment(
    ws: Worksheet, catalog: dict[str, Any], assessment: Assessment | None, layout: _Layout
) -> None:
    _header(ws, 1, [label for label, _ in ASSESS_COLUMNS])
    _widths(ws, [width for _, width in ASSESS_COLUMNS])
    ws.row_dimensions[1].height = 32
    requirements = _active_requirements(catalog)
    layout.assess_last_row = layout.assess_first_row + len(requirements) - 1
    target = _ref(S_PROFILE, layout.profile_target)
    scope_ids = _ref(S_APPLICABILITY, f"$A${layout.chapter_first_row}:$A${layout.chapter_last_row}")
    scope_flags = _ref(
        S_APPLICABILITY, f"$G${layout.chapter_first_row}:$G${layout.chapter_last_row}"
    )
    version = catalog["standard"]["version"]

    for offset, (chapter, section, requirement) in enumerate(requirements):
        row = layout.assess_first_row + offset
        result = assessment.result(requirement["id"]) if assessment else None
        ws.cell(row=row, column=1, value=f"v{version}-{requirement['id']}").font = Font(bold=True)
        ws.cell(row=row, column=2, value=chapter["id"]).alignment = CENTER
        ws.cell(row=row, column=3, value=f"{section['id']} {section['title']}").alignment = WRAP
        ws.cell(row=row, column=4, value=requirement["level"]).alignment = CENTER
        _text(ws.cell(row=row, column=5), requirement["description"])
        ws.cell(row=row, column=5).alignment = WRAP
        in_scope = ws.cell(
            row=row,
            column=6,
            value=(
                f"=IF(AND(D{row}<={target},"
                f'INDEX({scope_flags},MATCH(B{row},{scope_ids},0))="Yes"),"Yes","No")'
            ),
        )
        in_scope.fill, in_scope.alignment = FILL_FORMULA, CENTER
        ws.cell(row=row, column=7, value=STATUS_LABELS[result.status] if result else "Not assessed")
        ws.cell(row=row, column=8, value=(result.method if result else "") or None)
        for column, value in (
            (9, result.evidence if result else ""),
            (10, result.owner if result else ""),
            (11, result.ticket if result else ""),
            (13, result.notes if result else ""),
        ):
            _text(ws.cell(row=row, column=column), value or None)
        review = ws.cell(row=row, column=12, value=_date(result.review_date) if result else None)
        review.value = review.value or None
        review.number_format = "yyyy-mm-dd"
        for column in range(7, 14):
            cell = ws.cell(row=row, column=column)
            cell.fill, cell.alignment = FILL_INPUT, WRAP
        counted = ws.cell(
            row=row,
            column=14,
            value=(
                f'=IF(F{row}="No","Out of scope",'
                f'IF(AND(G{row}="Verified",I{row}<>""),"Verified",'
                f'IF(AND(G{row}="Not applicable",M{row}<>""),"Not applicable",'
                f'IF(OR(G{row}="Partial",G{row}="Failed"),G{row},"Not assessed"))))'
            ),
        )
        counted.fill = FILL_FORMULA
        for column in range(1, 15):
            ws.cell(row=row, column=column).border = BORDER

    first, last = layout.assess_first_row, layout.assess_last_row
    _list_validation(ws, STATUSES, f"G{first}:G{last}")
    _list_validation(ws, METHODS, f"H{first}:H{last}")
    _status_colours(ws, f"G{first}:G{last}")
    _status_colours(ws, f"N{first}:N{last}")
    grey = PatternFill("solid", bgColor="F2F2F2")
    ws.conditional_formatting.add(
        f"A{first}:E{last}", FormulaRule(formula=[f'$F{first}="No"'], font=Font(color="A6A6A6"))
    )
    ws.conditional_formatting.add(
        f"I{first}:I{last}",
        FormulaRule(
            formula=[f'AND($G{first}="Verified",$I{first}="")'],
            fill=PatternFill("solid", bgColor="FFC7CE"),
        ),
    )
    ws.conditional_formatting.add(
        f"M{first}:M{last}",
        FormulaRule(
            formula=[f'AND($G{first}="Not applicable",$M{first}="")'],
            fill=PatternFill("solid", bgColor="FFC7CE"),
        ),
    )
    ws.conditional_formatting.add(
        f"F{first}:F{last}", CellIsRule(operator="equal", formula=['"No"'], fill=grey)
    )
    ws.auto_filter.ref = f"A1:N{last}"
    ws.freeze_panes = "B2"


def _scorecard(ws: Worksheet, catalog: dict[str, Any], layout: _Layout) -> None:
    _title(
        ws,
        "Verification scorecard",
        "Evidence-backed verification coverage. This is not a maturity score.",
        9,
    )
    _widths(ws, [36, 16, 14, 12, 12, 12, 14, 14, 12])
    first, last = layout.assess_first_row, layout.assess_last_row
    counted = _ref(S_ASSESS, f"$N${first}:$N${last}")
    in_scope = _ref(S_ASSESS, f"$F${first}:$F${last}")
    chapters = _ref(S_ASSESS, f"$B${first}:$B${last}")
    levels = _ref(S_ASSESS, f"$D${first}:$D${last}")
    status = _ref(S_ASSESS, f"$G${first}:$G${last}")
    evidence = _ref(S_ASSESS, f"$I${first}:$I${last}")
    notes = _ref(S_ASSESS, f"$M${first}:$M${last}")

    def line(row: int, label: str, formula: str, number_format: str | None = None) -> None:
        ws.cell(row=row, column=1, value=label).font = Font(bold=True)
        cell = ws.cell(row=row, column=2, value=formula)
        cell.fill, cell.border = FILL_FORMULA, BORDER
        cell.alignment = Alignment(horizontal="left", wrap_text=True, vertical="top")
        if number_format:
            cell.number_format = number_format

    line(4, "Application", f'=IF({_ref(S_PROFILE, "$B$5")}="","",{_ref(S_PROFILE, "$B$5")})')
    line(5, "Standard", f"OWASP AISVS {catalog['standard']['version']}")
    line(6, "Target level", f"={_ref(S_PROFILE, layout.profile_target)}")

    _header(ws, 8, ["Summary", "Requirements"])
    line(9, "In scope at target level", f'=COUNTIF({in_scope},"Yes")')
    line(10, "Not applicable (justified, excluded)", f'=COUNTIF({counted},"Not applicable")')
    line(11, "Applicable", "=B9-B10")
    line(12, "Verified", f'=COUNTIF({counted},"Verified")')
    line(13, "Partial", f'=COUNTIF({counted},"Partial")')
    line(14, "Failed", f'=COUNTIF({counted},"Failed")')
    line(15, "Not assessed", f'=COUNTIF({counted},"Not assessed")')
    line(16, "Outstanding verification gaps", "=B11-B12")
    line(17, "Verification coverage", '=IF(B11=0,"n/a",B12/B11)', "0%")
    ws["B17"].font = Font(bold=True, size=14, color=NAVY)
    ws.cell(row=18, column=1, value="Result").font = Font(bold=True)
    ws.merge_cells("B18:I18")
    result = ws["B18"]
    result.value = (
        '=IF(B11=0,"No applicable requirements yet.",'
        'IF(B16=0,"Every applicable requirement at the target level is verified with evidence.",'
        '"Full target-level verification has not been demonstrated."))'
    )
    result.font, result.fill, result.alignment = Font(bold=True), FILL_NOTE, WRAP

    _header(ws, 20, ["Things to fix in the assessment", "Count"])
    line(
        21,
        "Verified without evidence",
        f'=COUNTIFS({in_scope},"Yes",{status},"Verified",{evidence},"")',
    )
    line(
        22,
        "Not applicable without justification",
        f'=COUNTIFS({in_scope},"Yes",{status},"Not applicable",{notes},"")',
    )
    check = _ref(S_APPLICABILITY, f"$H${layout.chapter_first_row}:$H${layout.chapter_last_row}")
    line(23, "Chapters excluded without justification", f'=COUNTIF({check},"Add a justification")')
    exception_state = _ref(S_EXCEPTIONS, f"$I$5:$I${4 + TABLE_ROWS}")
    line(24, "Accepted risks: active", f'=COUNTIF({exception_state},"Active")')
    line(25, "Accepted risks: expired", f'=COUNTIF({exception_state},"Expired")')
    ws.merge_cells("C21:I22")
    ws["C21"] = "These items are counted as 'Not assessed' until they are completed."
    ws["C21"].alignment = WRAP
    ws.merge_cells("C24:I25")
    ws["C24"] = "Accepted risks are shown for information. They never count as verified."
    ws["C24"].alignment = WRAP

    def table(start_row: int, label: str, keys: list[Any], key_range: str) -> int:
        _header(
            ws,
            start_row,
            [
                label,
                "In scope",
                "Not applicable",
                "Applicable",
                "Verified",
                "Partial",
                "Failed",
                "Not assessed",
                "Coverage",
            ],
        )
        for offset, (key, caption) in enumerate(keys, start=1):
            row = start_row + offset
            criterion = f'"{key}"' if isinstance(key, str) else str(key)
            ws.cell(row=row, column=1, value=caption).alignment = WRAP
            ws.cell(row=row, column=2, value=f'=COUNTIFS({key_range},{criterion},{in_scope},"Yes")')
            ws.cell(
                row=row,
                column=3,
                value=f'=COUNTIFS({key_range},{criterion},{counted},"Not applicable")',
            )
            ws.cell(row=row, column=4, value=f"=B{row}-C{row}")
            for column, name in (
                (5, "Verified"),
                (6, "Partial"),
                (7, "Failed"),
                (8, "Not assessed"),
            ):
                ws.cell(
                    row=row,
                    column=column,
                    value=f'=COUNTIFS({key_range},{criterion},{counted},"{name}")',
                )
            coverage = ws.cell(row=row, column=9, value=f'=IF(D{row}=0,"n/a",E{row}/D{row})')
            coverage.number_format = "0%"
            for column in range(1, 10):
                cell = ws.cell(row=row, column=column)
                cell.border = BORDER
                if column > 1:
                    cell.fill, cell.alignment = FILL_FORMULA, CENTER
        return start_row + len(keys)

    chapter_keys = [(c["id"], f"{c['id']} {c['title']}") for c in catalog["chapters"]]
    chapter_header = 27
    chapter_end = table(chapter_header, "By chapter", chapter_keys, chapters)
    level_header = chapter_end + 2
    table(level_header, "By level", [(n, f"Level {n}") for n in (1, 2, 3)], levels)

    chart = BarChart()
    chart.type, chart.grouping, chart.overlap = "bar", "stacked", 100
    chart.title = "Requirements by chapter"
    chart.height, chart.width = 11, 22
    chart.add_data(
        Reference(ws, min_col=5, max_col=8, min_row=chapter_header, max_row=chapter_end),
        titles_from_data=True,
    )
    chart.set_categories(Reference(ws, min_col=1, min_row=chapter_header + 1, max_row=chapter_end))
    for series, colour in zip(chart.series, ("70AD47", "FFC000", "E0504D", "A6A6A6"), strict=True):
        series.graphicalProperties.solidFill = colour
        series.graphicalProperties.line.solidFill = colour
    ws.add_chart(chart, f"A{level_header + 6}")


def _input_table(ws: Worksheet, header_row: int, columns: list[tuple[str, float]]) -> None:
    _header(ws, header_row, [label for label, _ in columns])
    _widths(ws, [width for _, width in columns])
    for row in range(header_row + 1, header_row + 1 + TABLE_ROWS):
        for column in range(1, len(columns) + 1):
            cell = ws.cell(row=row, column=column)
            cell.fill, cell.border, cell.alignment = FILL_INPUT, BORDER, WRAP
    ws.freeze_panes = ws.cell(row=header_row + 1, column=2)


def _lookup(layout: _Layout, key_cell: str, column: str) -> str:
    ids = _ref(S_ASSESS, f"$A${layout.assess_first_row}:$A${layout.assess_last_row}")
    values = _ref(
        S_ASSESS, f"${column}${layout.assess_first_row}:${column}${layout.assess_last_row}"
    )
    return f'=IF({key_cell}="","",IFERROR(INDEX({values},MATCH({key_cell},{ids},0)),"Unknown ID"))'


def _id_validation(ws: Worksheet, layout: _Layout, cells: str) -> None:
    ids = _ref(S_ASSESS, f"$A${layout.assess_first_row}:$A${layout.assess_last_row}")
    validation = DataValidation(type="list", formula1=f"={ids}", allow_blank=True)
    validation.showErrorMessage = False  # allow typing; the lookup flags unknown IDs
    ws.add_data_validation(validation)
    validation.add(cells)


def _evidence(ws: Worksheet, assessment: Assessment | None, layout: _Layout, version: str) -> None:
    _title(
        ws,
        S_EVIDENCE,
        "Optional. List evidence once here, then refer to its ID in the Self-Assessment "
        "sheet. Useful when one test or document supports several requirements.",
        7,
    )
    columns = [
        ("Evidence ID", 14),
        ("Requirement ID(s)", 26),
        ("Type", 22),
        ("Description", 46),
        ("Link or location", 46),
        ("Date", 13),
        ("Reviewed by", 20),
    ]
    _input_table(ws, 4, columns)
    last = 4 + TABLE_ROWS
    _list_validation(ws, METHODS, f"C5:C{last}")
    for row in range(5, last + 1):
        ws.cell(row=row, column=6).number_format = "yyyy-mm-dd"
    if assessment:
        row = 5
        for requirement_id, result in assessment.results.items():
            if not result.evidence:
                continue
            ws.cell(row=row, column=1, value=f"EV-{row - 4:03d}")
            ws.cell(row=row, column=2, value=f"v{version}-{requirement_id}")
            ws.cell(row=row, column=3, value=result.method or None)
            _text(ws.cell(row=row, column=5), result.evidence)
            ws.cell(row=row, column=6, value=_date(result.review_date) or None)
            row += 1


def _roadmap(ws: Worksheet, assessment: Assessment | None, layout: _Layout, version: str) -> None:
    _title(
        ws,
        S_ROADMAP,
        "One row for each piece of work needed to close a Partial or Failed requirement. "
        "Grey columns fill in automatically from the requirement ID.",
        11,
    )
    columns = [
        ("Requirement ID", 16),
        ("Level", 7),
        ("Current status", 15),
        ("Requirement", 50),
        ("Gap", 36),
        ("Action", 40),
        ("Owner", 18),
        ("Ticket", 18),
        ("Priority", 11),
        ("Due date", 13),
        ("State", 13),
    ]
    _input_table(ws, 4, columns)
    last = 4 + TABLE_ROWS
    for row in range(5, last + 1):
        for column, source in ((2, "D"), (3, "N"), (4, "E")):
            cell = ws.cell(row=row, column=column, value=_lookup(layout, f"$A{row}", source))
            cell.fill = FILL_FORMULA
        ws.cell(row=row, column=10).number_format = "yyyy-mm-dd"
    _id_validation(ws, layout, f"A5:A{last}")
    _list_validation(ws, ("High", "Medium", "Low"), f"I5:I{last}")
    _list_validation(ws, ("Open", "In progress", "Done"), f"K5:K{last}")
    _status_colours(ws, f"C5:C{last}")
    for row, item in enumerate(assessment.remediation if assessment else (), start=5):
        ws.cell(row=row, column=1, value=f"v{version}-{item['requirement']}")
        for column, key in ((5, "gap"), (6, "action"), (7, "owner"), (8, "ticket")):
            _text(ws.cell(row=row, column=column), item.get(key) or None)
        ws.cell(row=row, column=9, value=item.get("priority"))
        ws.cell(row=row, column=10, value=_date(item.get("due_date", "")) or None)
        ws.cell(row=row, column=11, value=item.get("state", "Open"))


def _exceptions(
    ws: Worksheet, assessment: Assessment | None, layout: _Layout, version: str
) -> None:
    _title(
        ws,
        S_EXCEPTIONS,
        "Risks that have been formally accepted. An exception does not change the status "
        "of a requirement: a Failed requirement stays Failed. Every exception needs an "
        "expiry date.",
        9,
    )
    columns = [
        ("Exception ID", 14),
        ("Requirement ID", 16),
        ("Current status", 15),
        ("Risk being accepted", 46),
        ("Compensating controls", 40),
        ("Approved by", 20),
        ("Approval date", 13),
        ("Expiry date", 13),
        ("State", 16),
    ]
    _input_table(ws, 4, columns)
    last = 4 + TABLE_ROWS
    for row in range(5, last + 1):
        current = ws.cell(row=row, column=3, value=_lookup(layout, f"$B{row}", "N"))
        current.fill = FILL_FORMULA
        state = ws.cell(
            row=row,
            column=9,
            value=(
                f'=IF(A{row}="","",IF(H{row}="","No expiry date",'
                f'IF(H{row}<TODAY(),"Expired","Active")))'
            ),
        )
        state.fill = FILL_FORMULA
        for column in (7, 8):
            ws.cell(row=row, column=column).number_format = "yyyy-mm-dd"
    _id_validation(ws, layout, f"B5:B{last}")
    _status_colours(ws, f"C5:C{last}")
    red = PatternFill("solid", bgColor="FFC7CE")
    for value in ("Expired", "No expiry date"):
        ws.conditional_formatting.add(
            f"I5:I{last}", CellIsRule(operator="equal", formula=[f'"{value}"'], fill=red)
        )
    for row, item in enumerate(assessment.exceptions if assessment else (), start=5):
        _text(ws.cell(row=row, column=1), item["id"])
        ws.cell(row=row, column=2, value=f"v{version}-{item['requirement']}")
        for column, key in ((4, "risk"), (5, "compensating_controls"), (6, "approved_by")):
            _text(ws.cell(row=row, column=column), item.get(key) or None)
        ws.cell(row=row, column=7, value=_date(item.get("approved_on", "")) or None)
        ws.cell(row=row, column=8, value=_date(item["expires_on"]))


def _guidance(ws: Worksheet, catalog: dict[str, Any], guidance: dict[str, Guidance]) -> None:
    columns = [
        ("ID", 11),
        ("Chapter", 9),
        ("Level", 7),
        ("Requirement (OWASP AISVS text)", 50),
        (LABELS["build"], 55),
        (LABELS["why"], 45),
        (LABELS["applies_when"], 40),
        (LABELS["test"], 55),
        (LABELS["evidence"], 45),
        (LABELS["interpretation"], 45),
    ]
    note = ws.cell(
        row=1,
        column=1,
        value="Columns E to J are AISVS Toolkit guidance: suggestions to help you meet each "
        "requirement. They are not part of OWASP AISVS and do not replace the requirement "
        "text in column D.",
    )
    note.alignment = WRAP
    note.fill = FILL_NOTE
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(columns))
    ws.row_dimensions[1].height = 32
    _header(ws, 2, [label for label, _ in columns])
    _widths(ws, [width for _, width in columns])
    row = 3
    for chapter, _section, requirement in _active_requirements(catalog):
        entry = guidance[requirement["id"]]
        ws.cell(row=row, column=1, value=requirement["id"]).alignment = WRAP
        ws.cell(row=row, column=2, value=chapter["id"]).alignment = WRAP
        ws.cell(row=row, column=3, value=requirement["level"]).alignment = CENTER
        texts = [
            requirement["description"],
            entry.build,
            entry.why,
            entry.applies_when,
            entry.test,
            "\n".join(f"- {item}" for item in entry.evidence),
            entry.interpretation or None,
        ]
        for column, text in enumerate(texts, start=4):
            cell = ws.cell(row=row, column=column)
            _text(cell, text)
            cell.alignment = WRAP
        row += 1
    ws.auto_filter.ref = f"A2:J{row - 1}"
    ws.freeze_panes = "B3"


def _requirements(ws: Worksheet, catalog: dict[str, Any]) -> None:
    columns = [
        ("Requirement ID", 16),
        ("ID", 11),
        ("Kind", 10),
        ("Chapter", 9),
        ("Chapter title", 34),
        ("Section", 9),
        ("Section title", 34),
        ("Level", 7),
        ("Status in AISVS", 14),
        ("Requirement (OWASP AISVS text)", 90),
    ]
    _header(ws, 1, [label for label, _ in columns])
    _widths(ws, [width for _, width in columns])
    version = catalog["standard"]["version"]
    row = 2
    for chapter in catalog["chapters"]:
        for section in chapter["sections"]:
            for requirement in section["requirements"]:
                values = [
                    f"v{version}-{requirement['id']}",
                    requirement["id"],
                    chapter["kind"],
                    chapter["id"],
                    chapter["title"],
                    section["id"],
                    section["title"],
                    requirement["level"],
                    requirement["status"],
                ]
                for column, value in enumerate(values, start=1):
                    ws.cell(row=row, column=column, value=value).alignment = WRAP
                text = ws.cell(row=row, column=10)
                _text(text, requirement["description"])
                text.alignment = WRAP
                row += 1
    ws.auto_filter.ref = f"A1:J{row - 1}"
    ws.freeze_panes = "B2"


def _change_log(ws: Worksheet, catalog: dict[str, Any]) -> None:
    _title(ws, S_CHANGE_LOG_TITLE, "Versions of the toolbox and of the standard it contains.", 4)
    _widths(ws, [18, 16, 46, 70])
    _header(ws, 4, ["Toolbox version", "AISVS version", "AISVS source", "Changes"])
    source = catalog["source"]
    ws.append(
        [
            __version__,
            catalog["standard"]["version"],
            f"{source['repository']} tag {source['tag']} commit {source['commit'][:12]}",
            "First release of the assessment workbook.",
        ]
    )
    for cell in ws[5]:
        cell.alignment = WRAP
    ws["A7"] = "Your own changes"
    ws["A7"].font = Font(bold=True, color=NAVY)
    _header(ws, 8, ["Date", "Who", "What changed", "Why"])
    for row in range(9, 29):
        for column in range(1, 5):
            cell = ws.cell(row=row, column=column)
            cell.fill, cell.border, cell.alignment = FILL_INPUT, BORDER, WRAP


S_CHANGE_LOG_TITLE = "Change log"


def _about(ws: Worksheet, catalog: dict[str, Any]) -> None:
    _title(ws, S_ABOUT, "Keep this sheet with the workbook when you copy or share it.", 2)
    _widths(ws, [30, 110])
    source, licence = catalog["source"], catalog["license"]
    rows = [
        ("Project", "AISVS Toolkit"),
        ("Project home", REPOSITORY_URL),
        ("Toolbox version", __version__),
        ("AISVS version", f"v{catalog['standard']['version']}"),
        (
            "Upstream project",
            "OWASP Artificial Intelligence Security Verification Standard (AISVS)",
        ),
        (
            "Upstream source",
            f"{source['repository']} (tag {source['tag']}, commit {source['commit']})",
        ),
        ("Upstream copyright", licence["copyright"]),
        (
            "Content licence",
            "Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)",
        ),
        ("Licence text", licence["url"]),
        ("Attribution", licence["attribution"]),
        (
            "Modifications",
            "Requirement text and levels are unchanged. AISVS Toolkit added: the assessment "
            "fields, the applicability questionnaire and its suggestions, the scorecard, the "
            "evidence register, the remediation roadmap and the risk exception register.",
        ),
        (
            "Generator code",
            f"The software that builds this workbook is under Apache-2.0: {REPOSITORY_URL}",
        ),
        (
            "Sharing",
            "If you share this workbook or an adaptation of it outside your organisation, "
            "keep this attribution, say what you changed, and share it under CC BY-SA 4.0.",
        ),
        (
            "Your data",
            "Using the workbook inside your organisation does not require you to publish "
            "your assessment results or evidence.",
        ),
        (
            "Affiliation",
            "AISVS Toolkit is an independent community initiative. It is not an official "
            "OWASP project and is not endorsed by OWASP.",
        ),
        ("No warranty", "Provided as is, without warranty. This workbook is not legal advice."),
    ]
    for row, (label, text) in enumerate(rows, start=4):
        ws.cell(row=row, column=1, value=label).font = Font(bold=True)
        ws.cell(row=row, column=1).alignment = WRAP
        ws.cell(row=row, column=2, value=text).alignment = WRAP


# --------------------------------------------------------------------------- public API


def build_workbook(
    catalog: dict[str, Any],
    questionnaire: Questionnaire,
    assessment: Assessment | None = None,
    *,
    guidance: dict[str, Guidance] | None = None,
) -> Workbook:
    """Create the workbook. With ``assessment``, the sheets are filled in from it.

    With ``guidance`` (for every active requirement), a Developer Guidance sheet is added.
    """
    missing = {c["id"] for c in catalog["chapters"]} - set(questionnaire.chapters)
    if missing:
        raise ValueError(f"questionnaire has no rule for chapters: {sorted(missing)}")

    version = catalog["standard"]["version"]
    layout = _Layout()
    layout.hint_row = layout.cap_first_row + len(questionnaire.capabilities) + 1
    wb = Workbook()
    start = wb.active
    start.title = S_START
    names = [
        S_PROFILE, S_APPLICABILITY, S_ASSESS, S_GUIDANCE, S_SCORE, S_EVIDENCE, S_ROADMAP,
        S_EXCEPTIONS, S_REQUIREMENTS, S_CHANGELOG, S_ABOUT,
    ]  # fmt: skip
    if guidance is None:
        names.remove(S_GUIDANCE)
    sheets = {name: wb.create_sheet(name) for name in names}

    _start_here(start, catalog, guidance is not None)
    _profile(sheets[S_PROFILE], catalog, assessment, layout)
    _applicability(sheets[S_APPLICABILITY], catalog, questionnaire, assessment, layout)
    _self_assessment(sheets[S_ASSESS], catalog, assessment, layout)
    if guidance is not None:
        _guidance(sheets[S_GUIDANCE], catalog, guidance)
    _scorecard(sheets[S_SCORE], catalog, layout)
    _evidence(sheets[S_EVIDENCE], assessment, layout, version)
    _roadmap(sheets[S_ROADMAP], assessment, layout, version)
    _exceptions(sheets[S_EXCEPTIONS], assessment, layout, version)
    _requirements(sheets[S_REQUIREMENTS], catalog)
    _change_log(sheets[S_CHANGELOG], catalog)
    _about(sheets[S_ABOUT], catalog)

    tab_colours = {S_START: NAVY, S_SCORE: "70AD47", S_ABOUT: "7F7F7F"}
    for ws in wb.worksheets:
        ws.sheet_view.showGridLines = False
        if ws.title in tab_colours:
            ws.sheet_properties.tabColor = tab_colours[ws.title]

    wb.properties.title = f"AISVS Assessment Toolbox (OWASP AISVS {version})"
    wb.properties.creator = "AISVS Toolkit"
    wb.properties.lastModifiedBy = "AISVS Toolkit"
    wb.properties.description = (
        f"Content licensed under CC BY-SA 4.0. {catalog['license']['attribution']}"
    )
    wb.properties.created = BUILD_TIMESTAMP
    wb.properties.modified = BUILD_TIMESTAMP
    return wb


_MODIFIED_RE = re.compile(rb"(<dcterms:modified[^>]*>)[^<]*(</dcterms:modified>)")


def workbook_bytes(wb: Workbook) -> bytes:
    """Serialise with fixed archive timestamps so identical input gives identical bytes."""
    raw = io.BytesIO()
    wb.save(raw)
    stamp = BUILD_TIMESTAMP.strftime("%Y-%m-%dT%H:%M:%SZ").encode()
    out = io.BytesIO()
    with zipfile.ZipFile(raw) as source, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as target:
        for name in sorted(source.namelist()):
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            content = source.read(name)
            if name == "docProps/core.xml":
                # openpyxl stamps the current time on every save; pin it instead.
                content = _MODIFIED_RE.sub(rb"\g<1>" + stamp + rb"\g<2>", content)
            target.writestr(info, content)
    return out.getvalue()


def save_workbook(wb: Workbook, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(workbook_bytes(wb))
