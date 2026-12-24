# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Checks on the developer guidance, the architecture profiles and their pages."""

import json
import re
import shutil

import pytest
import yaml
from conftest import ROOT

from aisvs_toolkit.guidance import GuidanceError, Review, load_guidance, load_reviews
from aisvs_toolkit.guidance.cli import main
from aisvs_toolkit.guidance.profiles import load_profile, load_profiles
from aisvs_toolkit.guidance.render import anchor, chapter_page, profile_page

GUIDANCE_DIR = ROOT / "guidance" / "v1.01"
PROFILES_DIR = ROOT / "profiles" / "architectures"


@pytest.fixture
def workdir(tmp_path):
    """A copy of the guidance folder that a test may change."""
    target = tmp_path / "v1.01"
    target.mkdir()
    for path in GUIDANCE_DIR.glob("*.yaml"):
        shutil.copy(path, target)
    return target


def _edit(path, change):
    data = yaml.safe_load(path.read_text("utf-8"))
    change(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False), "utf-8")


def test_every_active_requirement_has_guidance(catalog, guidance):
    active = [
        r["id"]
        for c in catalog["chapters"]
        for s in c["sections"]
        for r in s["requirements"]
        if r["status"] == "active"
    ]
    assert list(guidance) == active
    assert len(guidance) == 282
    assert "C10.2.6" not in guidance  # removed upstream


def test_guidance_text_follows_the_style_rules(catalog, guidance):
    requirements = {
        r["id"]: r["description"]
        for c in catalog["chapters"]
        for s in c["sections"]
        for r in s["requirements"]
    }
    for requirement_id, entry in guidance.items():
        texts = [entry.build, entry.why, entry.applies_when, entry.test, *entry.evidence]
        for text in texts:
            assert "\n" not in text and "  " not in text, requirement_id
            assert "\u2014" not in text, f"{requirement_id}: em dash"
            assert not text.startswith("Verify that"), requirement_id
        for text in texts[:4]:
            assert text.endswith("."), f"{requirement_id}: {text[-30:]!r}"
        assert entry.build != requirements[requirement_id]
        assert len(entry.evidence) >= 2, requirement_id


def test_missing_guidance_is_reported(catalog, workdir):
    _edit(workdir / "C1.yaml", lambda data: data["requirements"].pop("C1.1.2"))
    with pytest.raises(GuidanceError, match=r"no guidance for: \['C1.1.2'\]"):
        load_guidance(workdir, catalog)
    assert "C1.1.2" not in load_guidance(workdir, catalog, complete=False)


def test_guidance_for_a_removed_requirement_is_rejected(catalog, workdir):
    def add_removed(data):
        data["requirements"]["C10.2.6"] = data["requirements"]["C10.2.5"]

    _edit(workdir / "C10.yaml", add_removed)
    with pytest.raises(GuidanceError, match="not active requirements"):
        load_guidance(workdir, catalog)


def test_missing_chapter_file_is_reported(catalog, workdir):
    (workdir / "C2.yaml").unlink()
    with pytest.raises(GuidanceError, match="C2: no guidance file"):
        load_guidance(workdir, catalog)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d["requirements"]["C1.1.1"].pop("test"), "'test' is a required property"),
        (lambda d: d["requirements"]["C1.1.1"].update(build="x" * 451), "too long"),
        (lambda d: d["requirements"]["C1.1.1"].update(evidence=[]), "non-empty|too short"),
        (lambda d: d["requirements"]["C1.1.1"].update(extra="no"), "Additional properties"),
        (lambda d: d.update(chapter="C2"), "says chapter C2"),
        (lambda d: d["standard"].update(version="1.02"), "expected 1.01"),
    ],
)
def test_invalid_guidance_file_is_rejected(catalog, workdir, change, message):
    _edit(workdir / "C1.yaml", change)
    with pytest.raises(GuidanceError, match=message):
        load_guidance(workdir, catalog)


def test_chapter_page_quotes_the_requirement_and_marks_guidance(catalog, guidance):
    chapter = next(c for c in catalog["chapters"] if c["id"] == "C10")
    page = chapter_page(chapter, guidance, "1.01")
    assert "### C10.2.5\n" in page
    assert "### C10.2.6\n" not in page  # removed upstream
    assert "not part of the standard" in " ".join(page.split())
    assert "License-Identifier: CC-BY-SA-4.0" in page
    assert max(len(line) for line in page.splitlines()) <= 100
    # The escaped requirement text is the catalogue text.
    block = page.split("### C10.2.1\n")[1].split("**")[0]
    quoted = " ".join(line[2:] for line in block.splitlines() if line.startswith("> "))
    original = chapter["sections"][1]["requirements"][0]["description"]
    assert re.sub(r"\\(.)", r"\1", quoted).strip() == original


def test_anchor():
    assert anchor("C9.1.1") == "c911"
    assert anchor("AC.12.3") == "ac123"


def test_profiles_are_valid_and_point_at_real_sections(catalog, questionnaire):
    capability_ids = {c.id for c in questionnaire.capabilities}
    profiles = load_profiles(PROFILES_DIR, catalog, capability_ids)
    assert [p.id for p in profiles] == ["agentic", "llm-application", "mcp", "rag"]
    for profile in profiles:
        assert profile.capabilities["llm"] is True
        # A profile's focus chapters are ones the questionnaire also suggests reviewing.
        for section_id, _reason in profile.focus:
            chapter_id = section_id.split(".")[0]
            assert questionnaire.suggestion(chapter_id, profile.capabilities) == "Review", (
                profile.id,
                section_id,
            )


def test_profile_page_links_to_guidance(catalog, questionnaire):
    questions = {c.id: c.question for c in questionnaire.capabilities}
    profile = load_profile(PROFILES_DIR / "agentic.yaml", catalog, set(questions))
    page = profile_page(profile, catalog, questions)
    assert "```mermaid\nflowchart LR" in page
    assert "[C9.1.1](../../guidance/v1.01/C9.md#c911)" in page
    assert "Depends on your application" in page
    assert "does not take any requirement out of scope" in " ".join(page.split())


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d["focus"].append({"section": "C99.1", "reason": "x" * 12}), "not in AISVS"),
        (lambda d: d["capabilities"].update(quantum=True), "not in the questionnaire"),
        (lambda d: d["focus"].append(dict(d["focus"][0])), "listed twice"),
        (lambda d: d.update(id="other"), "has id other"),
    ],
)
def test_invalid_profile_is_rejected(catalog, questionnaire, tmp_path, change, message):
    path = tmp_path / "rag.yaml"
    shutil.copy(PROFILES_DIR / "rag.yaml", path)
    _edit(path, change)
    with pytest.raises(GuidanceError, match=message):
        load_profile(path, catalog, {c.id for c in questionnaire.capabilities})


def test_generated_files_are_up_to_date(capsys):
    assert main(["--root", str(ROOT), "check"]) == 0


def test_guidance_json_has_no_requirement_text(catalog, guidance):
    data = json.loads((GUIDANCE_DIR / "guidance.json").read_text("utf-8"))
    assert list(data["requirements"]) == list(guidance)
    assert data["requirements"]["C1.1.1"] == guidance["C1.1.1"].to_dict()
    assert data["license"]["spdx"] == "CC-BY-SA-4.0"


def test_show_prints_requirement_and_guidance(capsys):
    assert main(["--root", str(ROOT), "show", "v1.01-C9.1.1"]) == 0
    out = capsys.readouterr().out
    assert "Requirement (OWASP AISVS text)" in out and "What to build (toolkit guidance)" in out
    assert main(["--root", str(ROOT), "show", "C10.2.6"]) == 2
    assert "removed from AISVS" in capsys.readouterr().err


def test_every_chapter_states_its_review_status(catalog):
    reviews = load_reviews(ROOT / "guidance" / "v1.01")
    assert set(reviews) == {c["id"] for c in catalog["chapters"]}
    assert {r.status for r in reviews.values()} <= {"draft", "reviewed"}
    assert all(r.reviewed_by and r.reviewed_on for r in reviews.values() if r.status == "reviewed")


def test_a_reviewed_chapter_must_name_its_reviewer(catalog, workdir):
    path = workdir / "C1.yaml"
    path.write_text(path.read_text().replace("  status: draft", "  status: reviewed"))
    with pytest.raises(GuidanceError, match="reviewed_by"):
        load_guidance(workdir, catalog)


def test_interpretation_and_review_status_are_shown(catalog, guidance):
    chapter = next(c for c in catalog["chapters"] if c["id"] == "C10")
    page = chapter_page(chapter, guidance, "1.01")
    assert "**Review status.** Draft." in page
    assert "**How we read the requirement.** MCP revision 2026-07-28" in page
    reviewed = Review("reviewed", ("A. Reviewer",), "2027-01-15")
    assert "Reviewed by A. Reviewer on 2027-01-15" in chapter_page(
        chapter, guidance, "1.01", reviewed
    )
