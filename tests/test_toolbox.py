# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Checks on the generated assessment workbook."""

import io
import warnings
import zipfile

import pytest
from conftest import EXAMPLE, ROOT, minimal_assessment
from openpyxl import load_workbook

from aisvs_toolkit.assessment import load_assessment, score
from aisvs_toolkit.assessment.model import parse_assessment
from aisvs_toolkit.toolbox.cli import main
from aisvs_toolkit.toolbox.workbook import build_workbook, workbook_bytes

SHEETS = [
    "Start Here",
    "Application Profile",
    "Applicability",
    "Self-Assessment",
    "Developer Guidance",
    "Scorecard",
    "Evidence Register",
    "Remediation Roadmap",
    "Risk Exceptions",
    "AISVS Requirements",
    "Change Log",
    "About & License",
]


def _reload(catalog, questionnaire, assessment=None, guidance=None):
    data = workbook_bytes(build_workbook(catalog, questionnaire, assessment, guidance=guidance))
    return load_workbook(io.BytesIO(data))


@pytest.fixture(scope="module")
def blank(catalog, questionnaire, guidance):
    return _reload(catalog, questionnaire, guidance=guidance)


def test_sheets(blank):
    assert blank.sheetnames == SHEETS


def test_guidance_sheet_is_optional(catalog, questionnaire):
    assert "Developer Guidance" not in _reload(catalog, questionnaire).sheetnames


def test_guidance_sheet_covers_every_active_requirement(blank, catalog, guidance):
    rows = list(blank["Developer Guidance"].iter_rows(min_row=3, values_only=True))
    assert [row[0] for row in rows] == list(guidance)
    assert len(rows) == catalog["summary"]["requirements"]["active"]
    first = rows[0]
    assert first[4] == guidance["C1.1.1"].build
    assert first[8].startswith("- ") and first[8].count("\n") == 2
    assert all(all(row[:9]) for row in rows)
    notes = {row[0]: row[9] for row in rows if row[9]}
    assert notes == {k: v.interpretation for k, v in guidance.items() if v.interpretation}
    assert "C10.4.6" in notes
    note = blank["Developer Guidance"]["A1"].value
    assert "not part of OWASP AISVS" in note


def test_self_assessment_lists_every_active_requirement(blank, catalog):
    ws = blank["Self-Assessment"]
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    assert len(rows) == catalog["summary"]["requirements"]["active"] == 282
    assert rows[0][0] == "v1.01-C1.1.1"
    assert {row[6] for row in rows} == {"Not assessed"}
    assert all(str(row[5]).startswith("=IF(AND(") for row in rows)
    assert "v1.01-C10.2.6" not in {row[0] for row in rows}  # removed upstream


def test_requirement_text_is_unchanged(blank, catalog):
    by_id = {
        row[0]: row[4] for row in blank["Self-Assessment"].iter_rows(min_row=2, values_only=True)
    }
    for chapter in catalog["chapters"]:
        for section in chapter["sections"]:
            for requirement in section["requirements"]:
                if requirement["status"] == "active":
                    assert by_id[requirement["versioned_id"]] == requirement["description"]


def test_reference_sheet_keeps_removed_identifiers(blank, catalog):
    rows = list(blank["AISVS Requirements"].iter_rows(min_row=2, values_only=True))
    assert len(rows) == catalog["summary"]["requirements"]["total"]
    assert ("v1.01-C10.2.6", "removed") in {(row[0], row[8]) for row in rows}


def test_status_dropdown_offers_the_five_statuses(blank):
    formulas = {v.formula1 for v in blank["Self-Assessment"].data_validations.dataValidation}
    assert '"Verified,Partial,Failed,Not assessed,Not applicable"' in formulas


def test_about_sheet_carries_licence_and_attribution(blank, catalog):
    about = dict(blank["About & License"].iter_rows(min_row=4, max_col=2, values_only=True))
    assert "CC BY-SA 4.0" in about["Content licence"]
    assert about["Upstream copyright"] == catalog["license"]["copyright"]
    assert catalog["source"]["commit"] in about["Upstream source"]
    assert "not an official" in about["Affiliation"]


def test_build_is_reproducible(catalog, questionnaire):
    first = workbook_bytes(build_workbook(catalog, questionnaire))
    second = workbook_bytes(build_workbook(catalog, questionnaire))
    assert first == second
    with zipfile.ZipFile(io.BytesIO(first)) as archive:
        core = archive.read("docProps/core.xml").decode()
    assert core.count("2026-01-01T00:00:00Z") == 2  # created and modified are pinned


def test_user_text_is_never_written_as_a_formula(catalog, questionnaire):
    assessment = parse_assessment(
        minimal_assessment(
            application={"name": '=HYPERLINK("http://evil.example","x")'},
            results={"C2.1.1": {"status": "failed", "notes": "=1+1", "owner": "+cmd"}},
        )
    )
    wb = _reload(catalog, questionnaire, assessment)
    name = wb["Application Profile"]["B5"]
    assert (name.data_type, name.value) == ("s", '=HYPERLINK("http://evil.example","x")')
    rows = {r[0].value: r for r in wb["Self-Assessment"].iter_rows(min_row=2)}
    notes = rows["v1.01-C2.1.1"][12]
    assert (notes.data_type, notes.value) == ("s", "=1+1")


def test_example_is_filled_in(catalog, questionnaire):
    wb = _reload(catalog, questionnaire, load_assessment(EXAMPLE))
    assert wb["Application Profile"]["B5"].value == "customer-support-assistant"
    assert wb["Application Profile"]["B11"].value == 2
    rows = {r[0]: r for r in wb["Self-Assessment"].iter_rows(min_row=2, values_only=True)}
    assert rows["v1.01-C5.2.2"][6] == "Failed"
    assert wb["Risk Exceptions"]["B5"].value == "v1.01-C12.1.2"
    assert wb["Remediation Roadmap"]["A5"].value == "v1.01-C5.2.2"


def test_committed_workbooks_are_current(capsys):
    assert main(["--root", str(ROOT), "check"]) == 0


def test_build_command_writes_a_custom_workbook(tmp_path):
    output = tmp_path / "mine.xlsx"
    code = main(
        ["--root", str(ROOT), "build", "--assessment", str(EXAMPLE), "--output", str(output)]
    )
    assert code == 0
    assert load_workbook(output).sheetnames == SHEETS


def test_build_command_reports_invalid_assessment(tmp_path, capsys):
    bad = tmp_path / "bad.yml"
    bad.write_text(
        EXAMPLE.read_text("utf-8").replace("target_level: 2", "target_level: 7"), "utf-8"
    )
    code = main(
        ["--root", str(ROOT), "build", "--assessment", str(bad), "--output", str(tmp_path / "x")]
    )
    assert code == 2
    assert "target_level" in capsys.readouterr().err


# ---------------------------------------------------------------- formulas vs Python

TRICKY = minimal_assessment(
    target_level=3,
    capabilities={"llm": True, "agentic": True, "sensitive_data": True, "high_assurance": True},
    scope={
        "C1": {"in_scope": False, "justification": "no training"},
        "C10": {"in_scope": False},  # no justification: must stay in scope
        "AC": {"in_scope": False, "justification": "no AI coding tools"},
    },
    results={
        "C2.1.1": {"status": "verified", "evidence": "tests/a.py"},
        "C2.1.2": {"status": "verified"},  # no evidence: not counted
        "C2.1.3": {"status": "not_applicable", "notes": "no such input"},
        "C2.1.4": {"status": "not_applicable"},  # no justification: not counted
        "C9.1.1": {"status": "partial"},
        "C9.1.2": {"status": "failed", "evidence": "tests/b.py"},
        "C1.1.1": {"status": "verified", "evidence": "ignored: chapter out of scope"},
        "C9.2.8": {"status": "verified", "evidence": "tests/c.py"},  # level 3
    },
)


def _evaluate(path):
    """Calculate every formula in the workbook with an independent spreadsheet engine."""
    formulas = pytest.importorskip("formulas")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        solution = formulas.ExcelModel().loads(str(path)).finish().calculate()

    def value(sheet, cell):
        suffix = f"]{sheet.upper()}'!{cell}"
        (key,) = [k for k in solution if k.upper().endswith(suffix)]
        return solution[key].value[0, 0]

    return value


@pytest.mark.parametrize("source", ["example", "tricky"])
def test_scorecard_formulas_match_python_scoring(source, catalog, questionnaire, tmp_path):
    assessment = load_assessment(EXAMPLE) if source == "example" else parse_assessment(TRICKY)
    path = tmp_path / "book.xlsx"
    path.write_bytes(workbook_bytes(build_workbook(catalog, questionnaire, assessment)))
    value = _evaluate(path)
    card = score(catalog, assessment)

    def row_matches(row, tally):
        expected = [
            tally.in_scope,
            tally.counts["not_applicable"],
            tally.applicable,
            tally.counts["verified"],
            tally.counts["partial"],
            tally.counts["failed"],
            tally.counts["not_assessed"],
        ]
        assert [value("Scorecard", f"{col}{row}") for col in "BCDEFGH"] == expected
        coverage = value("Scorecard", f"I{row}")
        if tally.coverage is None:
            assert coverage == "n/a"
        else:
            assert coverage == pytest.approx(tally.coverage)

    overall = card.overall
    summary = [value("Scorecard", f"B{row}") for row in range(9, 17)]
    assert summary == [
        overall.in_scope,
        overall.counts["not_applicable"],
        overall.applicable,
        overall.counts["verified"],
        overall.counts["partial"],
        overall.counts["failed"],
        overall.counts["not_assessed"],
        overall.gaps,
    ]
    assert value("Scorecard", "B17") == pytest.approx(overall.coverage)
    assert "not been demonstrated" in value("Scorecard", "B18")
    assert value("Scorecard", "B21") == card.verified_without_evidence
    assert value("Scorecard", "B22") == card.not_applicable_without_justification
    assert value("Scorecard", "B23") == card.chapters_excluded_without_justification

    for offset, chapter in enumerate(catalog["chapters"]):
        row_matches(28 + offset, card.by_chapter[chapter["id"]])
    for offset, level in enumerate((1, 2, 3)):
        row_matches(43 + offset, card.by_level[level])

    first = 9 + len(questionnaire.capabilities)  # questions start on row 5
    suggestions = [value("Applicability", f"C{first + i}") for i in range(len(catalog["chapters"]))]
    assert suggestions == [
        questionnaire.suggestion(c["id"], assessment.capabilities) for c in catalog["chapters"]
    ]
    assert value("Application Profile", "B12") == questionnaire.suggested_level(
        assessment.capabilities
    )
