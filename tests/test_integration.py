# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""One assessment taken through every module, which must all tell the same story.

The command line tool, the Markdown report, the JSON and CSV exports, the Excel
workbook (recalculated by an independent spreadsheet engine), the issue drafts and the
portal's JavaScript each compute or present the results. This test creates an
assessment from nothing and checks that they agree.
"""

import csv
import io
import json
import warnings

import pytest
from conftest import ROOT

from aisvs_toolkit.assessment import load_assessment, score
from aisvs_toolkit.cli import main
from aisvs_toolkit.portal import portal_data
from aisvs_toolkit.starter.profile import load_profile

TODAY = "2026-12-24"


def run(capsys, *args, expect=0):
    code = main([str(a) for a in args])
    captured = capsys.readouterr()
    assert code == expect, captured.err or captured.out
    return captured.out


@pytest.fixture(scope="module")
def journey(tmp_path_factory):
    """A repository built with the CLI only, the way an adopting team would."""
    repo = tmp_path_factory.mktemp("repo")
    steps = [
        ["init", "--name", "claims-agent", "--owner", "Claims team", "--architecture", "agentic",
         "--capability", "llm", "--capability", "agentic", "--capability", "sensitive_data",
         "--level", "2"],
        ["assess", "C2.1.1", "C2.1.2", "--status", "verified", "--method", "Automated test",
         "--evidence", "tests/ai-security/test_input.py"],
        ["assess", "C2.1.3", "--status", "verified"],  # refused: no evidence
        ["assess", "C2.1.4", "--status", "not_applicable", "--notes", "No file uploads."],
        ["assess", "C9.1.1", "--status", "failed", "--owner", "Claims team"],
        ["assess", "C9.1.2", "--status", "partial", "--ticket", "SEC-42"],
        ["assess", "C7.1.1", "--status", "failed"],
    ]  # fmt: skip
    return repo, steps


def test_one_assessment_through_every_module(journey, capsys, catalog, questionnaire, tmp_path):
    repo, steps = journey
    at = ["--repository", repo]
    for step in steps:
        refused = step[:3] == ["assess", "C2.1.3", "--status"]
        run(capsys, step[0], *at, *step[1:], expect=2 if refused else 0)

    # The files the CLI wrote are valid and the validator has no errors.
    profile = load_profile(repo / "security" / "aisvs-profile.yml")
    assessment = load_assessment(repo / "security" / "aisvs-assessment.yml")
    assert profile.target_level == assessment.target_level == 2
    run(capsys, "validate", *at, "--today", TODAY)

    # Reference numbers: the Python scoring.
    card = score(catalog, assessment)
    overall = card.overall
    assert (overall.counts["verified"], overall.counts["failed"], overall.counts["partial"]) == (
        2, 2, 1)  # fmt: skip
    assert overall.counts["not_applicable"] == 1
    expected = {
        "in_scope": overall.in_scope,
        "applicable": overall.applicable,
        "verified": 2,
        "partial": 1,
        "failed": 2,
        "not_assessed": overall.counts["not_assessed"],
        "coverage": overall.coverage,
    }

    # JSON export.
    exported = json.loads(run(capsys, "export", *at, "--format", "json"))
    assert {key: exported["summary"][key] for key in expected} == expected
    assert len(exported["requirements"]) == overall.in_scope

    # CSV export: one row per requirement in scope, same statuses.
    rows = list(csv.DictReader(io.StringIO(run(capsys, "export", *at))))
    assert len(rows) == overall.in_scope
    counted = [row["counted_as"] for row in rows]
    assert {s: counted.count(s) for s in ("verified", "partial", "failed")} == {
        "verified": 2, "partial": 1, "failed": 2}  # fmt: skip

    # Markdown report.
    report = run(capsys, "report", *at, "--today", TODAY)
    assert "claims-agent" in report
    assert f"{overall.coverage:.0%}" in report
    for requirement in ("C9.1.1", "C9.1.2", "C7.1.1"):
        assert requirement in report

    # Issue drafts: failed or partial, and not already ticketed.
    out_dir = tmp_path / "issues"
    run(capsys, "issues", *at, "--output-dir", out_dir)
    drafted = sorted(p.name for p in out_dir.glob("*.md"))
    assert len(drafted) == 2
    assert all(any(rid in name for rid in ("C9.1.1", "C7.1.1")) for name in drafted)

    # Excel workbook, with its formulas recalculated by an independent engine.
    formulas = pytest.importorskip("formulas")
    book = tmp_path / "claims.xlsx"
    run(capsys, "export", *at, "--format", "xlsx", "--output", book)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        solution = formulas.ExcelModel().loads(str(book)).finish().calculate()

    def cell(ref):
        (key,) = [k for k in solution if k.upper().endswith(f"]SCORECARD'!{ref}")]
        return solution[key].value[0, 0]

    assert [cell(f"B{row}") for row in range(9, 16)] == [
        overall.in_scope,
        overall.counts["not_applicable"],
        overall.applicable,
        overall.counts["verified"],
        overall.counts["partial"],
        overall.counts["failed"],
        overall.counts["not_assessed"],
    ]
    assert cell("B17") == pytest.approx(overall.coverage)

    # The portal file is written, and its JavaScript gives the same numbers.
    page = tmp_path / "portal.html"
    run(capsys, "portal", "--output", page)
    assert page.read_bytes() == (ROOT / "portal" / "aisvs-portal-v1.01.html").read_bytes()

    from test_portal import needs_node, run_core  # shares the Node.js runner

    if needs_node.args[0]:
        return
    text = (repo / "security" / "aisvs-assessment.yml").read_text("utf-8")
    result = run_core(portal_data("1.01", ROOT), text=text)
    assert result["problems"] == []
    assert {key: result["summary"][key] for key in expected} == expected
    assert result["summary"]["gaps"] == overall.gaps
