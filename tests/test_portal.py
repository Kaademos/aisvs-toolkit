# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""The portal file, and its JavaScript logic compared with the Python implementation."""

import base64
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
from dataclasses import asdict
from pathlib import Path

import pytest
import yaml
from conftest import EXAMPLE, ROOT, minimal_assessment

from aisvs_toolkit.assessment import load_assessment, score
from aisvs_toolkit.assessment.model import parse_assessment
from aisvs_toolkit.cli import main as aisvs
from aisvs_toolkit.portal import build_portal, portal_data
from aisvs_toolkit.portal.cli import main as portal_cli
from aisvs_toolkit.starter.validate import Report, _check_assessment

TODAY = dt.date(2026, 12, 24)
PORTAL = ROOT / "portal" / "aisvs-portal-v1.01.html"
RUNNER = ROOT / "tests" / "portal" / "core_runner.js"
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(
    NODE is None and not os.environ.get("AISVS_REQUIRE_NODE"),
    reason="Node.js is not installed",
)

TRICKY = minimal_assessment(
    application={"name": "tricky", "next_review_date": "2026-01-01"},
    target_level=2,
    capabilities={"llm": True, "sensitive_data": True, "high_assurance": True},
    scope={
        "C1": {"in_scope": False, "justification": "No training."},
        "C10": {"in_scope": False},
    },
    results={
        "C2.1.1": {"status": "verified"},
        "C2.1.2": {"status": "verified", "evidence": "tests/a.py", "method": "Automated test"},
        "C2.1.3": {"status": "not_applicable"},
        "C2.1.4": {"status": "not_applicable", "notes": "No such input."},
        "C2.1.5": {"status": "failed"},
        "C2.2.1": {"status": "partial", "ticket": "SEC-1"},
        "C7.1.1": {"status": "failed"},
        "C7.1.2": {"status": "failed"},
        "C3.1.1": {"status": "verified", "evidence": "x"},
        "C9.1.3": {"status": "failed", "notes": 'Text with "quotes", a # hash and: a colon'},
    },
    remediation=[
        {"requirement": "C7.1.1", "action": "Fix it", "due_date": "2026-06-01", "state": "Open"},
        {"requirement": "C7.1.2", "action": "Done", "due_date": "2026-06-01", "state": "Done"},
    ],
    exceptions=[
        {
            "id": "EX-1",
            "requirement": "C7.1.1",
            "risk": "Old",
            "approved_by": "CISO",
            "expires_on": "2026-12-01",
        },
        {
            "id": "EX-2",
            "requirement": "C7.1.2",
            "risk": "Soon",
            "approved_by": "CISO",
            "expires_on": "2027-01-10",
        },
        {
            "id": "EX-3",
            "requirement": "C3.1.1",
            "risk": "Unneeded",
            "approved_by": "CISO",
            "expires_on": "2028-01-01",
        },
    ],
)


@pytest.fixture(scope="module")
def html():
    return build_portal("1.01", ROOT)


@pytest.fixture(scope="module")
def data():
    return portal_data("1.01", ROOT)


def run_core(data, **request):
    if NODE is None:
        pytest.fail("Node.js is required (AISVS_REQUIRE_NODE is set) but was not found")
    payload = json.dumps({"data": data, "today": TODAY.isoformat(), **request})
    done = subprocess.run(  # noqa: S603
        [NODE, str(RUNNER)], input=payload, capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


# ------------------------------------------------------------------------ the file


def test_portal_file_is_up_to_date(html, capsys):
    assert PORTAL.read_text("utf-8") == html
    assert portal_cli(["--root", str(ROOT), "check"]) == 0
    assert "matches" in capsys.readouterr().out


def test_check_fails_for_a_stale_file(tmp_path, capsys):
    for folder in ("catalog", "profiles", "guidance"):
        (tmp_path / folder).symlink_to(ROOT / folder)
    assert portal_cli(["--root", str(tmp_path), "check"]) == 1
    assert "out of date" in capsys.readouterr().err
    assert portal_cli(["--root", str(tmp_path), "build"]) == 0
    assert portal_cli(["--root", str(tmp_path), "check"]) == 0


def test_build_is_deterministic(html):
    assert build_portal("1.01", ROOT) == html


def test_policy_allows_only_the_built_in_code(html):
    policy = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', html).group(1)
    rules = dict(rule.strip().split(" ", 1) for rule in policy.split(";"))
    assert rules["default-src"] == "'none'"
    assert rules["base-uri"] == "'none'" and rules["form-action"] == "'none'"
    assert "connect-src" not in rules  # falls back to default-src 'none'
    assert "unsafe" not in policy and "http" not in policy and "*" not in policy

    def hashes(blocks):
        return {
            "'sha256-" + base64.b64encode(hashlib.sha256(b.encode()).digest()).decode() + "'"
            for b in blocks
        }

    scripts = re.findall(r"<script>(.*?)</script>", html, flags=re.S)
    assert len(scripts) == 3
    assert set(rules["script-src"].split()) == hashes(scripts)
    styles = re.findall(r"<style>(.*?)</style>", html, flags=re.S)
    assert len(styles) == 1 and set(rules["style-src"].split()) == hashes(styles)


def test_page_loads_nothing_from_outside(html):
    markup = re.sub(r"<script.*?</script>|<style>.*?</style>", "", html, flags=re.S)
    assert not re.search(r"<(script|link|img|iframe|object|embed)\b[^>]*\b(src|href)=", markup)
    assert "http://" not in markup and "https://" not in markup
    for attribute in ("onclick=", "onerror=", "onload=", "style="):
        assert attribute not in markup


def test_embedded_data_matches_the_catalogue_and_guidance(html, catalog, guidance):
    block = re.search(
        r'<script type="application/json" id="aisvs-data">(.*?)</script>', html, flags=re.S
    ).group(1)
    assert "<" not in block  # nothing in the data can end the element or start a tag
    data = json.loads(block)
    embedded = {
        r["id"]: r["description"]
        for c in data["catalog"]["chapters"]
        for s in c["sections"]
        for r in s["requirements"]
    }
    original = {
        r["id"]: r["description"]
        for c in catalog["chapters"]
        for s in c["sections"]
        for r in s["requirements"]
    }
    assert embedded == original  # requirement wording is never changed
    assert set(data["guidance"]) == set(guidance)
    assert data["guidance"]["C10.4.6"]["interpretation"].startswith("MCP revision")
    assert len(data["questionnaire"]["capabilities"]) == 10


def test_portal_states_its_licences_and_that_guidance_is_not_the_standard(html):
    assert "Apache-2.0 AND CC-BY-SA-4.0 AND MIT" in html  # REUSE-IgnoreLine
    assert "2025-2026 The AISVS Project" in html
    assert "not part of the standard" in html
    assert "is not an OWASP project" in html


def test_aisvs_portal_command_writes_the_file(tmp_path, capsys, html):
    target = tmp_path / "p.html"
    assert aisvs(["portal", "--output", str(target)]) == 0
    assert target.read_text("utf-8") == html
    assert "sends nothing" in capsys.readouterr().out


# ----------------------------------------------------- logic: JavaScript vs Python


def python_card(catalog, assessment):
    card = score(catalog, assessment)

    def tally(t):
        return {
            "counts": t.counts,
            "in_scope": t.in_scope,
            "applicable": t.applicable,
            "gaps": t.gaps,
            "coverage": t.coverage,
        }

    return {
        "overall": tally(card.overall),
        "by_chapter": {k: tally(v) for k, v in card.by_chapter.items()},
        "by_level": {str(k): tally(v) for k, v in card.by_level.items()},
        "verified_without_evidence": card.verified_without_evidence,
        "not_applicable_without_justification": card.not_applicable_without_justification,
        "chapters_excluded_without_justification": card.chapters_excluded_without_justification,
        "target_demonstrated": card.target_demonstrated,
    }


def python_findings(catalog, assessment):
    report = Report()
    _check_assessment(report, assessment, catalog, Path("f"), TODAY)
    return [(f.level, f.code, f.message) for f in report.findings]


@needs_node
@pytest.mark.parametrize("source", ["example", "tricky"])
def test_score_and_findings_match_python(source, data, catalog, questionnaire):
    raw = yaml.safe_load(EXAMPLE.read_text("utf-8")) if source == "example" else TRICKY
    assessment = load_assessment(EXAMPLE) if source == "example" else parse_assessment(raw, "t")
    out = run_core(data, document=raw)
    assert out["problems"] == []
    assert out["score"] == python_card(catalog, assessment)

    expected = python_findings(catalog, assessment)
    got = [(f["severity"], f["code"], f["message"]) for f in out["findings"]]
    level = [f for f in got if f[1] == "profile-level"]
    assert [f for f in got if f[1] != "profile-level"] == expected
    suggested = questionnaire.suggested_level(assessment.capabilities)
    assert out["suggested_level"] == suggested
    assert bool(level) == (assessment.target_level < suggested)
    assert out["suggestions"] == [
        questionnaire.suggestion(c["id"], assessment.capabilities) for c in catalog["chapters"]
    ]
    if source == "tricky":
        codes = {f[1] for f in got}
        assert codes == {
            "profile-level", "scope-justification", "verified-without-evidence",
            "not-applicable-without-reason", "exception-expired", "exception-expiring",
            "exception-unneeded", "gap-without-plan", "remediation-overdue", "review-overdue",
        }  # fmt: skip


@needs_node
@pytest.mark.parametrize("source", ["example", "tricky"])
def test_exported_yaml_is_read_back_unchanged_by_python(source, data, catalog, tmp_path):
    raw = yaml.safe_load(EXAMPLE.read_text("utf-8")) if source == "example" else TRICKY
    out = run_core(data, document=raw)
    assert out["reparsed"] == out["doc"]  # the portal can import what it exports
    path = tmp_path / "aisvs-assessment.yml"
    path.write_text(out["yaml"], "utf-8")
    exported = load_assessment(path)  # passes the JSON Schema used by aisvs validate
    original = load_assessment(EXAMPLE) if source == "example" else parse_assessment(raw, "t")
    assert python_card(catalog, exported) == python_card(catalog, original)
    assert {k: asdict(v) for k, v in exported.results.items()} == {
        k: asdict(v) for k, v in original.results.items()
    }
    assert exported.exceptions == original.exceptions
    assert exported.remediation == original.remediation
    assert exported.application == original.application


@needs_node
def test_import_reads_the_yaml_file_as_written(data):
    out = run_core(data, text=EXAMPLE.read_text("utf-8"))
    assert out["problems"] == [] and out["summary"]["verified"] == 70
    assert out["doc"]["results"]["C2.1.1"]["review_date"] == "2026-12-01"  # stays text


@needs_node
def test_import_keeps_only_known_fields_and_survives_hostile_input(data):
    hostile = """
schema_version: "1.0.0"
standard: {id: OWASP-AISVS, version: "1.01"}
application:
  name: '<img src=x onerror=alert(1)>'
  owner: "=HYPERLINK(1)"
  surprise: {nested: true}
  __proto__: {polluted: true}
target_level: 9
capabilities: {llm: true, telepathy: true, __proto__: {polluted: true}}
scope: {C99: {in_scope: false}, C1: {in_scope: false, justification: 7}}
results:
  C99.1.1: {status: failed}
  C10.2.6: {status: failed}
  C2.1.1: {status: verified, evidence: "ok", method: "Guesswork", review_date: 2026-12-01, extra: 1}
  C2.1.2: {status: exploded}
  __proto__: {status: failed}
exceptions: [{id: EX-1, requirement: C2.1.1, expires_on: "not a date", evil: "x"}, 5]
"""
    out = run_core(data, text=hostile)
    doc = out["doc"]
    assert out["polluted"] is False
    assert doc["application"] == {"name": "<img src=x onerror=alert(1)>", "owner": "=HYPERLINK(1)"}
    assert doc["target_level"] == 1
    assert "telepathy" not in doc["capabilities"] and doc["capabilities"]["llm"] is True
    assert doc["scope"] == {"C1": {"in_scope": False}}
    assert doc["results"] == {
        "C2.1.1": {"status": "verified", "evidence": "ok", "review_date": "2026-12-01"}
    }
    assert doc["exceptions"] == [{"id": "EX-1", "requirement": "C2.1.1"}]  # bad date dropped
    problems = " ".join(out["problems"])
    assert "C99.1.1" in problems and "C10.2.6" in problems and "target level" in problems
    # A spreadsheet must not read exported text as a formula.
    assert "'=HYPERLINK(1)" not in out["csv"]  # owner is not a requirement column


@needs_node
@pytest.mark.parametrize(
    ("document", "message"),
    [
        ([1, 2], "not an AISVS assessment"),
        ({"standard": {"id": "ASVS", "version": "1.01"}}, "does not say it is for OWASP AISVS"),
        (minimal_assessment(standard={"id": "OWASP-AISVS", "version": "9.99"}), "AISVS 9.99"),
        (minimal_assessment(application={}), "no application name"),
        (minimal_assessment(schema_version="1.1.0"), "newer than this portal understands"),
        (minimal_assessment(schema_version="2.0.0"), "newer than this portal understands"),
        (minimal_assessment(schema_version="0.9.0"), "no longer reads"),
    ],
)
def test_unusable_files_are_refused_with_a_reason(data, document, message):
    out = run_core(data, document=document)
    assert out["doc"] is None and message in out["problems"][0]


@needs_node
def test_csv_cells_cannot_become_formulas(data):
    raw = minimal_assessment(
        results={"C2.1.1": {"status": "failed", "notes": "=1+1", "owner": '@x, "y"'}}
    )
    lines = run_core(data, document=raw)["csv"].split("\r\n")
    row = next(line for line in lines if line.startswith("v1.01-C2.1.1,"))
    assert ",'=1+1," in row and '"\'@x, ""y"""' in row
