# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Checks on repository integration: profile, ``aisvs validate``, issue drafts, starter kit."""

import datetime as dt
import json
import tomllib

import pytest
import yaml
from conftest import EXAMPLE, ROOT, minimal_assessment

from aisvs_toolkit import data
from aisvs_toolkit.assessment import load_assessment
from aisvs_toolkit.cli import main
from aisvs_toolkit.starter import validate
from aisvs_toolkit.starter.issues import draft_issues
from aisvs_toolkit.starter.profile import ProfileError, load_profile, parse_profile

KIT = ROOT / "starter-kit"
EXAMPLE_PROFILE = EXAMPLE.with_name("aisvs-profile.yml")
TODAY = dt.date(2026, 12, 24)

CAPABILITIES = {
    "llm": True,
    "rag": False,
    "agentic": False,
    "mcp": False,
    "model_training": False,
    "self_hosted_models": False,
    "sensitive_data": False,
    "production": False,
    "high_assurance": False,
    "ai_assisted_coding": False,
}


def profile_data(**overrides):
    base = {
        "schema_version": "1.0.0",
        "standard": {"id": "OWASP-AISVS", "version": "1.01"},
        "application": {"name": "demo", "owner": "demo-team"},
        "target_level": 1,
        "capabilities": dict(CAPABILITIES),
    }
    base.update(overrides)
    return base


@pytest.fixture
def repo(tmp_path):
    """Write a profile and an assessment into a pretend repository, then validate it."""

    def run(profile=None, assessment=None, today=TODAY):
        security = tmp_path / "security"
        security.mkdir(exist_ok=True)
        profile = profile_data() if profile is None else profile
        (security / "aisvs-profile.yml").write_text(yaml.safe_dump(profile), "utf-8")
        if assessment is not None:
            (security / "aisvs-assessment.yml").write_text(yaml.safe_dump(assessment), "utf-8")
        return validate(tmp_path, security / "aisvs-profile.yml", today=today)

    run.path = tmp_path
    return run


def assessment_data(**overrides):
    return minimal_assessment(capabilities=dict(CAPABILITIES), **overrides)


def codes(report, level=None):
    return [f.code for f in report.findings if level is None or f.level == level]


# ------------------------------------------------------------------------- profile


def test_profile_schema_rejects_bad_files():
    for change, message in [
        (lambda d: d.pop("target_level"), "'target_level' is a required property"),
        (lambda d: d.update(target_level=4), "is not one of"),
        (lambda d: d["application"].pop("owner"), "'owner' is a required property"),
        (lambda d: d.update(surprise=1), "Additional properties"),
        (lambda d: d["capabilities"].update(llm="yes"), "is not of type 'boolean'"),
    ]:
        data_ = profile_data()
        change(data_)
        with pytest.raises(ProfileError, match=message):
            parse_profile(data_)


def test_example_profile_loads():
    profile = load_profile(EXAMPLE_PROFILE)
    assert profile.target_level == 2 and profile.architectures == ("rag",)
    assert profile.assessment == "aisvs-assessment.yml"


# ------------------------------------------------------------------------ validate


def test_profile_alone_passes_with_a_note_that_there_is_no_assessment(repo):
    report = repo()
    assert report.passed() and not report.passed(strict=True)
    assert codes(report) == ["assessment-missing"]


def test_clean_profile_and_assessment_pass(repo):
    report = repo(assessment=assessment_data())
    assert report.findings == []
    assert report.scorecard.overall.in_scope == 79


def test_missing_or_invalid_profile_is_an_error(tmp_path):
    report = validate(tmp_path, tmp_path / "security" / "aisvs-profile.yml")
    assert codes(report, "error") == ["profile-missing"]
    bad = tmp_path / "p.yml"
    bad.write_text("target_level: 9\n", "utf-8")
    assert codes(validate(tmp_path, bad), "error") == ["profile-invalid"]


@pytest.mark.parametrize(
    ("change", "code", "level"),
    [
        (lambda p: p["standard"].update(version="9.99"), "version-unsupported", "error"),
        (lambda p: p["capabilities"].update(quantum=True), "profile-capability", "error"),
        (lambda p: p.update(architectures=["blockchain"]), "profile-architecture", "error"),
        (lambda p: p["capabilities"].pop("mcp"), "profile-unanswered", "warning"),
        (lambda p: p["capabilities"].update(sensitive_data=True), "profile-level", "warning"),
        (
            lambda p: p.update(review={"next_review_date": "2026-01-01"}),
            "review-overdue",
            "warning",
        ),
        (lambda p: p.update(assessment="security/nowhere.yml"), "assessment-missing", "error"),
    ],
)
def test_profile_findings(repo, change, code, level):
    profile = profile_data()
    change(profile)
    report = repo(profile=profile)
    assert code in codes(report, level)


@pytest.mark.parametrize(
    "change",
    [
        lambda a: a.update(target_level=2),
        lambda a: a["application"].update(name="something-else"),
        lambda a: a["capabilities"].update(rag=True),
        lambda a: a["capabilities"].pop("llm"),
    ],
)
def test_assessment_must_agree_with_the_profile(repo, change):
    assessment = assessment_data()
    change(assessment)
    assert codes(repo(assessment=assessment), "error") == ["profile-mismatch"]


@pytest.mark.parametrize(
    ("extra", "code", "level"),
    [
        ({"results": {"C2.1.1": {"status": "verified"}}}, "verified-without-evidence", "error"),
        (
            {"results": {"C2.1.1": {"status": "not_applicable"}}},
            "not-applicable-without-reason",
            "error",
        ),
        ({"scope": {"C1": {"in_scope": False}}}, "scope-justification", "error"),
        ({"results": {"C99.1.1": {"status": "failed"}}}, "assessment-invalid", "error"),
        ({"results": {"C2.1.1": {"status": "failed"}}}, "gap-without-plan", "warning"),
        (
            {
                "results": {"C2.1.1": {"status": "failed"}},
                "remediation": [
                    {"requirement": "C2.1.1", "action": "Fix it", "due_date": "2026-11-01"}
                ],
            },
            "remediation-overdue",
            "warning",
        ),
        (
            {"application": {"name": "demo", "next_review_date": "2026-06-01"}},
            "review-overdue",
            "warning",
        ),
    ],
)
def test_assessment_findings(repo, extra, code, level):
    report = repo(assessment=assessment_data(**extra))
    assert codes(report, level) == [code]


def _with_exception(expires_on, status="failed"):
    return assessment_data(
        results={"C2.1.1": {"status": status, "evidence": "tests/test_x.py"}},
        exceptions=[
            {
                "id": "EX-1",
                "requirement": "C2.1.1",
                "risk": "Known gap",
                "approved_by": "Risk owner",
                "expires_on": expires_on,
            }
        ],
    )


def test_expired_exception_is_an_error_and_expiring_one_a_warning(repo):
    assert codes(repo(assessment=_with_exception("2026-12-23"))) == ["exception-expired"]
    assert codes(repo(assessment=_with_exception("2026-12-24"))) == ["exception-expiring"]
    assert codes(repo(assessment=_with_exception("2027-01-23"))) == ["exception-expiring"]
    assert codes(repo(assessment=_with_exception("2027-01-24"))) == []


def test_exception_on_a_verified_requirement_is_questioned(repo):
    report = repo(assessment=_with_exception("2027-06-01", status="verified"))
    assert codes(report, "warning") == ["exception-unneeded"]


def test_a_requirement_with_a_ticket_or_exception_counts_as_planned(repo):
    with_ticket = assessment_data(results={"C2.1.1": {"status": "partial", "ticket": "42"}})
    assert repo(assessment=with_ticket).findings == []
    # A gap above the target level is not in scope, so it needs no plan either.
    above = assessment_data(results={"C2.1.6": {"status": "failed"}})
    assert repo(assessment=above).findings == []


def test_worked_example_validates(capsys):
    args = ["validate", "--profile", str(EXAMPLE_PROFILE), "--repository", str(EXAMPLE.parent)]
    assert main([*args, "--today", "2026-12-24"]) == 0
    out = capsys.readouterr().out
    assert "Evidence-backed coverage: 48%" in out
    assert "Validation passed: 0 error(s), 1 warning(s)" in out
    # The same files fail once the accepted risk has expired, and in strict mode.
    assert main([*args, "--today", "2027-03-02"]) == 1
    assert "exception EX-001 for C12.1.2 expired on 2027-03-01" in capsys.readouterr().out
    assert main([*args, "--today", "2026-12-24", "--strict"]) == 1


def test_github_format_prints_annotations(repo, capsys):
    repo(assessment=assessment_data(results={"C2.1.1": {"status": "verified"}}))
    assert main(["validate", "--repository", str(repo.path), "--format", "github"]) == 1
    out = capsys.readouterr().out
    assert "::error file=" in out and "[verified-without-evidence]" in out


def test_unreadable_assessment_given_on_the_command_line_is_reported(repo, capsys):
    repo()
    missing = repo.path / "nope.yml"
    assert main(["validate", "--repository", str(repo.path), "--assessment", str(missing)]) == 1
    assert "[assessment-missing]" in capsys.readouterr().out


# -------------------------------------------------------------------------- issues


def test_issue_drafts_for_the_worked_example(catalog, guidance):
    assessment = load_assessment(EXAMPLE)
    drafts = draft_issues(catalog, assessment, guidance, include_ticketed=True)
    gaps = [r for r, result in assessment.results.items() if result.status in ("failed", "partial")]
    assert sorted(d.requirement for d in drafts) == sorted(gaps) and len(drafts) == 8

    draft = next(d for d in drafts if d.requirement == "C5.2.2")
    assert draft.title == (
        "[v1.01-C5.2.2] Apply the caller's document permissions as a filter on every vector query."
    )
    assert draft.labels == ("aisvs", "ai-security", "aisvs-l2")
    requirement = next(
        r
        for c in catalog["chapters"]
        for s in c["sections"]
        for r in s["requirements"]
        if r["id"] == "C5.2.2"
    )
    assert f"> {requirement['description']}\n" in draft.body  # official wording, unchanged
    assert "The AISVS Project" in draft.body and "CC BY-SA 4.0" in draft.body
    assert "| Current status | Failed |" in draft.body
    assert "| Due date | 2027-01-15 |" in draft.body
    assert guidance["C5.2.2"].build in draft.body
    assert "not part of the standard" in draft.body
    assert "guidance/v1.01/C5.md#c522" in draft.body

    excepted = next(d for d in drafts if d.requirement == "C12.1.2")
    assert "| Accepted risk | EX-001, expires 2027-03-01." in excepted.body

    without_tickets = draft_issues(catalog, assessment, guidance)
    assert len(without_tickets) == 5
    assert "C5.2.2" not in {d.requirement for d in without_tickets}


def test_issue_drafts_skip_out_of_scope_and_passing_requirements(catalog, guidance, repo):
    assessment = assessment_data(
        scope={"C7": {"in_scope": False, "justification": "No output."}},
        results={
            "C2.1.1": {"status": "failed"},
            "C2.1.2": {"status": "verified", "evidence": "x"},
            "C2.1.6": {"status": "failed"},  # level 2, above the target
            "C7.1.1": {"status": "failed"},  # chapter excluded
        },
    )
    repo(assessment=assessment)
    loaded = load_assessment(repo.path / "security" / "aisvs-assessment.yml")
    assert [d.requirement for d in draft_issues(catalog, loaded, guidance)] == ["C2.1.1"]


def test_issues_command_writes_drafts_and_an_index(repo, tmp_path, capsys):
    repo(assessment=assessment_data(results={"C2.1.1": {"status": "partial", "notes": "Half."}}))
    out = tmp_path / "out"
    assert main(["issues", "--repository", str(repo.path), "--output-dir", str(out)]) == 0
    index = json.loads((out / "issues.json").read_text("utf-8"))
    assert [i["requirement"] for i in index] == ["v1.01-C2.1.1"]
    body = (out / "v1.01-C2.1.1.md").read_text("utf-8")
    assert "| Gap | Half. |" in body and "- [ ] The requirement above is met." in body


# --------------------------------------------------------------------- starter kit


def test_starter_kit_validates_as_copied():
    report = validate(KIT, KIT / "security" / "aisvs-profile.yml", today=TODAY)
    assert report.findings == []
    assert report.assessment is not None


def test_starter_kit_profile_lists_every_capability(questionnaire):
    profile = load_profile(KIT / "security" / "aisvs-profile.yml")
    assert list(profile.capabilities) == [c.id for c in questionnaire.capabilities]


def test_starter_kit_ci_templates_run_the_validator():
    circleci = yaml.safe_load((KIT / ".circleci" / "config.yml").read_text("utf-8"))
    commands = [s["run"]["command"] for s in circleci["jobs"]["aisvs"]["steps"] if s != "checkout"]
    assert '"aisvs-toolkit==<< pipeline.parameters.aisvs-toolkit-version >>"' in commands[0]
    assert commands[1] == "aisvs validate"

    workflow = yaml.safe_load((KIT / ".github" / "workflows" / "aisvs.yml").read_text("utf-8"))
    assert workflow["permissions"] == {"contents": "read"}
    steps = workflow["jobs"]["validate"]["steps"]
    for step in steps:
        if "uses" in step:  # third-party actions are pinned to a full commit SHA
            assert len(step["uses"].split("@")[1]) == 40
    assert steps[0]["with"] == {"persist-credentials": False}
    assert 'pipx run --spec "aisvs-toolkit==${AISVS_TOOLKIT_VERSION}"' in steps[-1]["run"]
    assert "aisvs validate --format github" in steps[-1]["run"]


def test_starter_kit_issue_form_is_well_formed():
    form = yaml.safe_load((KIT / ".github/ISSUE_TEMPLATE/aisvs-requirement.yml").read_text("utf-8"))
    assert {"name", "description", "body"} <= set(form)
    ids = [item["id"] for item in form["body"] if "id" in item]
    assert len(ids) == len(set(ids)) and "requirement" in ids


# ----------------------------------------------------------------------- packaging


def test_data_is_found_and_packaged():
    assert data.supported_versions() == ["1.01"]
    assert data.architecture_ids() == ["agentic", "llm-application", "mcp", "rag"]
    assert len(data.guidance()) == 282
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))
    included = pyproject["tool"]["hatch"]["build"]["targets"]["wheel"]["force-include"]
    for source, target in included.items():
        assert (ROOT / source).is_dir()
        assert target == f"aisvs_toolkit/_data/{source}"
    assert data.data_root() == ROOT
