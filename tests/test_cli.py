# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Checks on the ``aisvs`` commands added for security as code."""

import copy
import csv
import io
import json

import pytest
import yaml
from conftest import EXAMPLE, ROOT
from openpyxl import load_workbook

from aisvs_toolkit import __version__
from aisvs_toolkit.assessment import load_assessment, score
from aisvs_toolkit.cli import main
from aisvs_toolkit.diff import diff_catalogs
from aisvs_toolkit.edit import round_trip
from aisvs_toolkit.evidence import EvidenceError, parse_evidence
from aisvs_toolkit.starter import validate
from aisvs_toolkit.starter.profile import load_profile

EXAMPLE_ARGS = [
    "--repository",
    str(EXAMPLE.parent),
    "--profile",
    str(EXAMPLE.with_name("aisvs-profile.yml")),
]
TODAY = ["--today", "2026-12-24"]


def run(capsys, *args):
    code = main([str(a) for a in args])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


@pytest.fixture
def app(tmp_path, capsys):
    """A repository created by ``aisvs init`` for an agentic application."""
    code, _out, err = run(
        capsys, "init", "--repository", tmp_path, "--name", "demo", "--owner", "Team A",
        "--architecture", "agentic",
    )  # fmt: skip
    assert code == 0, err
    return tmp_path


def evidence_file(path, **outcomes):
    document = {
        "schema_version": "1.0.0",
        "standard": {"id": "OWASP-AISVS", "version": "1.01"},
        "tool": "pytest",
        "requirements": {
            rid: [{"test": f"tests/test_x.py::{rid}", "outcome": outcome}]
            for rid, outcome in outcomes.items()
        },
    }
    path.write_text(json.dumps(document), "utf-8")
    return path


# ----------------------------------------------------------------------------- init


def test_init_writes_files_that_validate(app, questionnaire):
    profile = load_profile(app / "security" / "aisvs-profile.yml")
    assert profile.application == {"name": "demo", "owner": "Team A"}
    assert profile.architectures == ("agentic",)
    assert [k for k, v in profile.capabilities.items() if v] == ["llm", "agentic"]
    assert list(profile.capabilities) == [c.id for c in questionnaire.capabilities]
    assert profile.target_level == 1
    report = validate(app, app / "security" / "aisvs-profile.yml")
    assert report.findings == [] and report.assessment is not None
    text = (app / "security" / "aisvs-assessment.yml").read_text("utf-8")
    assert "#   C1, C10, AC\n" in text  # chapters the questionnaire says to confirm


def test_init_suggests_level_two_for_sensitive_data(tmp_path, capsys):
    code, _out, _err = run(
        capsys, "init", "--repository", tmp_path, "--name", "It's \"quoted\": yes",
        "--owner", "o", "--capability", "sensitive_data", "--capability", "llm",
    )  # fmt: skip
    assert code == 0
    profile = load_profile(tmp_path / "security" / "aisvs-profile.yml")
    assert profile.target_level == 2
    assert profile.application["name"] == 'It\'s "quoted": yes'
    assert validate(tmp_path, tmp_path / "security" / "aisvs-profile.yml").findings == []


def test_init_refuses_to_overwrite_and_rejects_unknown_values(app, tmp_path, capsys):
    args = ["init", "--repository", app, "--name", "x", "--owner", "y"]
    code, _out, err = run(capsys, *args)
    assert code == 2 and "already exists" in err
    assert run(capsys, *args, "--force", "--level", "3")[0] == 0
    assert load_profile(app / "security" / "aisvs-profile.yml").target_level == 3

    other = tmp_path / "other"
    assert "unknown architecture" in run(capsys, *args[:1], "--repository", other,
                                         "--name", "x", "--owner", "y",
                                         "--architecture", "nope")[2]  # fmt: skip
    assert "unknown capabilities" in run(capsys, "init", "--repository", other, "--name", "x",
                                         "--owner", "y", "--capability", "nope")[2]  # fmt: skip
    assert "--name and --owner are required" in run(capsys, "init", "--repository", other)[2]
    assert not other.exists()


def test_init_adds_a_ci_check_and_templates_without_overwriting(tmp_path, capsys):
    base = ["init", "--name", "demo", "--owner", "Team A"]
    code, out, _err = run(
        capsys, *base, "--repository", tmp_path / "a", "--ci", "circleci", "--github-templates"
    )
    assert code == 0
    for name in (
        ".circleci/config.yml",
        ".github/pull_request_template.md",
        ".github/ISSUE_TEMPLATE/aisvs-requirement.yml",
    ):
        written = tmp_path / "a" / name
        assert written.read_bytes() == (ROOT / "starter-kit" / name).read_bytes()
        assert f"Wrote {written}" in out
    assert not (tmp_path / "a" / ".github" / "workflows").exists()

    # The CI file installs the same version of the toolkit that wrote it.
    for kind, name in (
        ("circleci", ".circleci/config.yml"),
        ("github", ".github/workflows/aisvs.yml"),
    ):
        assert f'"{__version__}"' in (ROOT / "starter-kit" / name).read_text("utf-8"), kind

    # An existing CI file belongs to the team: it is never replaced, even with --force.
    existing = tmp_path / "b" / ".github" / "workflows" / "aisvs.yml"
    existing.parent.mkdir(parents=True)
    existing.write_text("mine\n", "utf-8")
    code, out, _err = run(
        capsys, *base, "--repository", tmp_path / "b", "--ci", "github", "--force"
    )
    assert code == 0 and existing.read_text("utf-8") == "mine\n"
    assert "Left" in out and "starter-kit/.github/workflows/aisvs.yml" in out

    # Without the options, only the two security files are written.
    run(capsys, *base, "--repository", tmp_path / "c")
    assert sorted(p.name for p in (tmp_path / "c").iterdir()) == ["security"]


def test_init_asks_questions_in_a_terminal(tmp_path, capsys, monkeypatch):
    answers = iter(["my-app", "Team B", "y", "y", "", "", "", "", "y", "", "", "n", "", "github"])
    monkeypatch.setattr("sys.stdin.isatty", lambda: True)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    assert run(capsys, "init", "--repository", tmp_path)[0] == 0
    profile = load_profile(tmp_path / "security" / "aisvs-profile.yml")
    assert profile.application == {"name": "my-app", "owner": "Team B"}
    assert [k for k, v in profile.capabilities.items() if v] == ["llm", "rag", "sensitive_data"]
    assert profile.target_level == 2  # accepted the suggested level
    assert (tmp_path / ".github" / "workflows" / "aisvs.yml").is_file()


# --------------------------------------------------------------------- scope / show


def test_scope_puts_the_architecture_focus_first(app, capsys):
    code, out, _err = run(capsys, "scope", "--repository", app, "--format", "json")
    rows = json.loads(out)
    assert code == 0 and len(rows) == 79 and {r["level"] for r in rows} == {1}
    priorities = [r["priority"] for r in rows]
    assert priorities == sorted(priorities, key=["Start here", "Review", "Confirm scope"].index)
    start = [r["id"] for r in rows if r["priority"] == "Start here"]
    assert start[:3] == ["C2.1.1", "C2.1.2", "C2.1.3"] and "C9.1.1" in start
    confirm = {r["chapter"] for r in rows if r["priority"] == "Confirm scope"}
    assert confirm == {"C1", "C10", "AC"}


def test_scope_filters_and_formats(capsys):
    code, out, _err = run(capsys, "scope", *EXAMPLE_ARGS, "--status", "failed")
    assert code == 0 and "3 requirement(s)" in out and "C5.2.2" in out
    assert "Start here: sections your architecture profile" in out
    assert "C10." not in out  # chapter excluded in the example

    _code, out, _err = run(capsys, "scope", *EXAMPLE_ARGS, "--chapter", "c8", "--level", "1",
                           "--format", "markdown")  # fmt: skip
    assert "| `v1.01-C8.1.1` | 1 | Verified |" in out and "C8.1.2" not in out

    _code, out, _err = run(capsys, "scope", *EXAMPLE_ARGS, "--format", "csv")
    rows = list(csv.DictReader(io.StringIO(out)))
    assert len(rows) == 172 and rows[0]["priority"] == "Start here"


def test_show_explains_a_requirement(capsys):
    code, out, _err = run(capsys, "show", "v1.01-C9.2.1")
    assert code == 0 and "What to build (toolkit guidance)" in out
    code, _out, err = run(capsys, "show", "C10.2.6")
    assert code == 2 and "removed from AISVS" in err


# --------------------------------------------------------------------------- assess


def test_assess_records_results_in_catalogue_order_and_keeps_comments(app, capsys):
    path = app / "security" / "aisvs-assessment.yml"
    before = path.read_text("utf-8")
    verified = ["--status", "verified", "--method", "Automated test", "--evidence", "tests/t.py"]
    assert run(capsys, "assess", "C9.1.2", "v1.01-C9.2.1", "--repository", app, *verified)[0] == 0
    failed = ["--status", "failed", "--ticket", "12", "--review-date", "2026-12-24"]
    assert (
        run(capsys, "assess", "C2.1.4", "--repository", app, *failed, "--notes", "No: limit")[0]
        == 0
    )
    after = path.read_text("utf-8")
    assert after.startswith(before.removesuffix("results: {}\n"))  # everything above is untouched
    assessment = load_assessment(path)
    assert list(assessment.results) == ["C2.1.4", "C9.1.2", "C9.2.1"]
    assert assessment.result("C2.1.4").ticket == "12"
    assert assessment.result("C2.1.4").review_date == "2026-12-24"
    assert assessment.result("C2.1.4").notes == "No: limit"

    # Updating one field keeps the others. An empty value removes a field.
    assert run(capsys, "assess", "C2.1.4", "--repository", app, "--status", "partial",
               "--ticket", "")[0] == 0  # fmt: skip
    result = load_assessment(path).result("C2.1.4")
    assert (result.status, result.ticket, result.notes) == ("partial", "", "No: limit")


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["C2.1.1", "--status", "verified"], "'verified' needs evidence"),
        (["C2.1.1", "--status", "not_applicable"], "'not_applicable' needs a reason"),
        (["C2.1.1", "--owner", "me"], "no status yet"),
        (["C99.9.9", "--status", "failed"], "not active requirements"),
        (["C10.2.6", "--status", "failed"], "not active requirements"),
        (["C2.1.1", "--review-date", "soon", "--status", "failed"], "does not match"),
        (["C2.1.1"], "nothing to record"),
    ],
)
def test_assess_refuses_changes_that_would_break_the_rules(app, capsys, args, message):
    path = app / "security" / "aisvs-assessment.yml"
    before = path.read_text("utf-8")
    code, _out, err = run(capsys, "assess", *args, "--repository", app)
    assert code == 2 and message in err
    assert path.read_text("utf-8") == before


def test_assess_warns_when_a_requirement_is_out_of_scope(app, capsys):
    code, out, _err = run(capsys, "assess", "C2.1.6", "--repository", app, "--status", "failed")
    assert code == 0 and "C2.1.6: Failed (not in scope at the target level)" in out


def test_editing_keeps_a_hand_written_file_intact():
    for path in (EXAMPLE, ROOT / "starter-kit" / "security" / "aisvs-assessment.yml"):
        text = path.read_text("utf-8")
        assert round_trip(text) == text


# ------------------------------------------------------------------------- evidence


def test_evidence_file_must_match_the_schema():
    good = {
        "schema_version": "1.0.0",
        "standard": {"id": "OWASP-AISVS", "version": "1.01"},
        "requirements": {"C2.1.4": [{"test": "t", "outcome": "passed"}]},
    }
    assert parse_evidence(good).state("C2.1.4") == "passing"
    for change in (
        lambda d: d.pop("standard"),
        lambda d: d["requirements"].update({"not-an-id": d["requirements"]["C2.1.4"]}),
        lambda d: d["requirements"]["C2.1.4"][0].update(outcome="maybe"),
        lambda d: d["requirements"].update({"C2.1.4": []}),
    ):
        bad = copy.deepcopy(good)
        change(bad)
        with pytest.raises(EvidenceError):
            parse_evidence(bad)


def _assessed_app(app, capsys):
    run(capsys, "assess", "C9.1.2", "C9.2.1", "C9.1.1", "--repository", app, "--status",
        "verified", "--method", "Automated test", "--evidence", "tests/t.py")  # fmt: skip
    run(capsys, "assess", "C9.6.1", "--repository", app, "--status", "verified", "--method",
        "Manual review", "--evidence", "docs/runbook.md")  # fmt: skip
    return app


def test_validate_compares_the_assessment_with_test_results(app, capsys, tmp_path):
    _assessed_app(app, capsys)
    base = ["validate", "--repository", app, "--evidence"]

    results = {"C9.1.2": "passed", "C9.2.1": "passed", "C9.1.1": "passed", "C7.1.1": "passed"}
    passing = evidence_file(tmp_path / "ok.json", **results)
    code, out, _err = run(capsys, *base, passing)
    assert code == 0 and "0 error(s), 0 warning(s)" in out
    assert "Automated tests: 4 requirement(s) with linked tests | passing: 4 | failing: 0" in out
    # A passing test never turns a requirement into "verified".
    assert "verified: 4 |" in out

    results = {"C9.1.2": "passed", "C9.2.1": "failed", "C9.6.1": "skipped", "C99.1.1": "passed"}
    mixed = evidence_file(tmp_path / "mixed.json", **results)
    code, out, _err = run(capsys, *base, mixed)
    assert code == 1
    assert "an automated test for it is failing: C9.2.1 [automated-test-failing]" in out
    # C9.1.1 claims an automated test but none ran. C9.6.1 was verified by manual review.
    assert "no linked test ran in the evidence file: C9.1.1 [automated-evidence-missing]" in out
    assert "not active requirements: C99.1.1 [evidence-unknown]" in out

    wrong = tmp_path / "wrong.json"
    wrong.write_text(passing.read_text("utf-8").replace('"1.01"', '"1.02"'), "utf-8")
    assert "[evidence-version]" in run(capsys, *base, wrong)[1]
    broken = tmp_path / "broken.json"
    broken.write_text("{", "utf-8")
    assert "[evidence-invalid]" in run(capsys, *base, broken)[1]
    assert "[evidence-invalid]" in run(capsys, *base, tmp_path / "missing.json")[1]


# ------------------------------------------------------------------ report / export


def test_report_for_the_worked_example(capsys, catalog):
    code, out, _err = run(capsys, "report", *EXAMPLE_ARGS, *TODAY)
    assert code == 0
    assert out.startswith("# AISVS assessment report: customer-support-assistant\n")
    assert "| **Evidence-backed coverage** | **48%** |" in out
    assert "| Target level demonstrated | No (75 gaps) |" in out
    assert "Chapters with nothing in scope: C1, C10." in out
    assert "| Level 1 | " in out and "| Level 2 | " in out and "| Level 3 | " not in out
    assert "| `v1.01-C5.2.2` | 2 | Failed | Retrieval returns documents" in out
    assert "| EX-001 | `v1.01-C12.1.2` |" in out
    assert "(`gap-without-plan`)" in out
    assert "## Automated test results" not in out
    # The method table adds up to the verified total.
    card = score(catalog, load_assessment(EXAMPLE))
    methods = out.split("## How verified requirements were checked")[1].split("## Gaps")[0]
    cells = [line.split("|")[2].strip() for line in methods.splitlines() if "|" in line]
    counts = [int(cell) for cell in cells if cell.isdigit()]
    assert sum(counts) == card.overall.counts["verified"] == 70


def test_report_keeps_automated_results_apart_from_the_recorded_status(app, capsys, tmp_path):
    _assessed_app(app, capsys)
    evidence = evidence_file(tmp_path / "e.json", **{
        "C9.1.2": "passed", "C9.2.1": "failed", "C7.1.1": "passed"})  # fmt: skip
    output = tmp_path / "out" / "report.md"
    code, out, _err = run(capsys, "report", "--repository", app, "--evidence", evidence,
                          "--output", output, *TODAY)  # fmt: skip
    assert code == 0 and f"Wrote {output}" in out
    text = output.read_text("utf-8")
    assert "never change it" in text
    rows = {
        line.split("|")[1].strip(): [cell.strip() for cell in line.split("|")[3:6]]
        for line in text.split("## Automated test results")[1].split("## Gaps")[0].splitlines()
        if line.startswith("| `")
    }
    assert rows == {
        "`v1.01-C7.1.1`": ["1 passed", "Not assessed",
                           "Tests pass. Not verified until a person reviews it"],
        "`v1.01-C9.1.1`": ["none", "Verified",
                           "Recorded as verified by automated test, but no linked test was found"],
        "`v1.01-C9.1.2`": ["1 passed", "Verified",
                           "Tests pass and a person has recorded it as verified"],
        "`v1.01-C9.2.1`": ["1 failed", "Verified",
                           "A test is failing. This contradicts 'verified'"],
    }  # fmt: skip
    assert "| Automated test | 3 |" in text and "| Manual review | 1 |" in text
    assert "No requirement is recorded as failed or partial." in text


def test_export_csv_json_and_workbook(capsys, tmp_path, catalog):
    code, out, _err = run(capsys, "export", *EXAMPLE_ARGS)
    rows = list(csv.DictReader(io.StringIO(out)))
    assert code == 0 and len(rows) == 172
    row = next(r for r in rows if r["id"] == "C5.2.2")
    assert (row["status"], row["counted_as"], row["versioned_id"]) == (
        "failed", "failed", "v1.01-C5.2.2")  # fmt: skip
    assert row["evidence"] == "" and row["automated_state"] == ""

    _code, out, _err = run(capsys, "export", *EXAMPLE_ARGS, "--format", "json")
    document = json.loads(out)
    assert document["summary"]["verified"] == 70 and len(document["requirements"]) == 172
    assert round(document["summary"]["coverage"], 3) == 0.483

    assert run(capsys, "export", *EXAMPLE_ARGS, "--format", "xlsx")[0] == 2
    target = tmp_path / "a.xlsx"
    assert run(capsys, "export", *EXAMPLE_ARGS, "--format", "xlsx", "--output", target)[0] == 0
    workbook = load_workbook(target)
    assert "Developer Guidance" in workbook.sheetnames
    cells = [c.value for row in workbook["Application Profile"].iter_rows() for c in row]
    assert "customer-support-assistant" in cells


def test_csv_export_defuses_spreadsheet_formulas(app, capsys):
    run(capsys, "assess", "C2.1.4", "--repository", app, "--status", "failed",
        "--notes", "=HYPERLINK(\"http://evil\")")  # fmt: skip
    _code, out, _err = run(capsys, "export", "--repository", app)
    row = next(r for r in csv.DictReader(io.StringIO(out)) if r["id"] == "C2.1.4")
    assert row["notes"].startswith("'=HYPERLINK")


def test_commands_explain_missing_files(tmp_path, capsys):
    code, _out, err = run(capsys, "scope", "--repository", tmp_path)
    assert code == 2 and "Run 'aisvs init'" in err
    for command in ("report", "export", "issues"):
        run(capsys, "init", "--repository", tmp_path, "--name", "x", "--owner", "y", "--force")
        (tmp_path / "security" / "aisvs-assessment.yml").unlink()
        code, _out, err = run(capsys, command, "--repository", tmp_path)
        assert code == 2 and "assessment file not found" in err


# ----------------------------------------------------------------------------- diff


@pytest.fixture
def newer(catalog, tmp_path):
    """A made-up later version: one wording change, one level change, one removal, one addition."""
    new = copy.deepcopy(catalog)
    new["standard"]["version"] = "9.99"
    requirements = {
        r["id"]: r for c in new["chapters"] for s in c["sections"] for r in s["requirements"]
    }
    requirements["C2.1.1"]["description"] += " Always."
    requirements["C2.1.2"]["level"] = 2
    requirements["C2.1.3"]["status"] = "removed"
    new["chapters"][1]["sections"][0]["requirements"].append(
        {"id": "C2.1.99", "level": 1, "status": "active", "description": "Verify something new."}
    )
    path = tmp_path / "aisvs-v9.99.json"
    path.write_text(json.dumps(new), "utf-8")
    return path


def test_diff_finds_each_kind_of_change(catalog, newer):
    result = diff_catalogs(catalog, json.loads(newer.read_text("utf-8")))
    assert [(c.id, c.kind) for c in result.changes] == [
        ("C2.1.99", "added"),
        ("C2.1.1", "text"),
        ("C2.1.2", "level"),
        ("C2.1.3", "removed"),
    ]
    assert result.unchanged == 282 - 3
    same = diff_catalogs(catalog, catalog)
    assert same.changes == [] and same.unchanged == 282


def test_diff_command_marks_assessed_requirements(capsys, newer):
    code, out, _err = run(capsys, "diff", "1.01", newer, "--assessment", EXAMPLE)
    assert code == 0 and out.startswith("# OWASP AISVS 1.01 to 9.99\n")
    assert "| Wording changed | 1 |" in out and "| Unchanged | 279 |" in out
    assert "- `C2.1.1` (your status: Verified)\n  - Was: " in out
    assert "- `C2.1.2` (your status: Verified): Level 1 to Level 2" in out
    assert "3 requirement(s) you have assessed changed." in out

    _code, out, _err = run(capsys, "diff", "1.01", newer, "--format", "json")
    document = json.loads(out)
    assert document["to"] == "9.99" and len(document["changes"]) == 4
    assert document["assessed_and_changed"] == []

    code, _out, err = run(capsys, "diff", "1.01", "7.0")
    assert code == 2 and "not a supported AISVS version" in err


def test_every_command_has_help(capsys):
    for command in ("init", "scope", "show", "assess", "validate", "report", "export",
                    "issues", "diff"):  # fmt: skip
        with pytest.raises(SystemExit) as stop:
            main([command, "--help"])
        assert stop.value.code == 0
        assert "usage: aisvs" in capsys.readouterr().out


def test_yaml_written_by_init_is_plain_yaml(app):
    for name in ("aisvs-profile.yml", "aisvs-assessment.yml"):
        assert isinstance(yaml.safe_load((app / "security" / name).read_text("utf-8")), dict)
