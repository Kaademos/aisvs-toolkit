# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

import pytest
from conftest import EXAMPLE, ROOT, minimal_assessment

from aisvs_toolkit.assessment import AssessmentError, load_assessment, load_questionnaire, score
from aisvs_toolkit.assessment.model import check_against_catalog, parse_assessment

ALL_OUT = {
    chapter: {"in_scope": False, "justification": "not used"}
    for chapter in ["C1", "C3", "C4", "C5", "C6", "C7", "C8", "C9", "C10", "C11", "C12", "AC"]
}


def _score(catalog, **overrides):
    return score(catalog, parse_assessment(minimal_assessment(**overrides)))


def test_questionnaire_matches_the_catalogue(catalog, questionnaire):
    assert set(questionnaire.chapters) == {c["id"] for c in catalog["chapters"]}
    assert len(questionnaire.capabilities) == 10


def test_suggestions_for_an_llm_and_rag_application(questionnaire):
    answers = {"llm": True, "rag": True}
    confirm = [
        c for c in questionnaire.chapters if questionnaire.suggestion(c, answers) != "Review"
    ]
    assert confirm == ["C1", "C9", "C10", "AC"]


def test_only_ai_assisted_coding_points_to_appendix_c(questionnaire):
    answers = {"ai_assisted_coding": True}
    review = [c for c in questionnaire.chapters if questionnaire.suggestion(c, answers) == "Review"]
    assert review == ["AC"]


def test_sensitive_data_raises_the_suggested_level(questionnaire):
    assert questionnaire.suggested_level({"llm": True}) == 1
    assert questionnaire.suggested_level({"llm": True, "sensitive_data": True}) == 2


def test_level_hint_follows_the_typical_use_in_aisvs(questionnaire):
    assert questionnaire.suggested_level({"llm": True, "production": True}) == 2
    assert questionnaire.suggested_level({"high_assurance": True}) == 3
    assert questionnaire.suggested_level({"sensitive_data": True, "high_assurance": True}) == 3


def test_requirements_that_apply_to_every_ai_application_are_named(catalog, questionnaire):
    active = {
        r["id"]
        for c in catalog["chapters"]
        for s in c["sections"]
        for r in s["requirements"]
        if r["status"] == "active"
    }
    rule = questionnaire.chapters["C9"]
    assert rule.check_anyway == ("C9.5.3", "C9.5.4", "C9.6.1")
    assert "Still check C9.5.3, C9.5.4 and C9.6.1" in rule.reason
    for chapter, other in questionnaire.chapters.items():
        assert set(other.check_anyway) <= active
        assert all(rid.startswith(f"{chapter}.") for rid in other.check_anyway)
    assert questionnaire.suggestion("C9", {"mcp": True}) == "Review"


def test_questionnaire_rejects_unknown_capability(tmp_path):
    text = (ROOT / "profiles" / "applicability.yaml").read_text("utf-8")
    broken = tmp_path / "q.yaml"
    broken.write_text(text.replace("review_if: [mcp]", "review_if: [telepathy]"), "utf-8")
    with pytest.raises(AssessmentError, match="telepathy"):
        load_questionnaire(broken)


def test_example_assessment_scores(catalog, questionnaire):
    assessment = load_assessment(EXAMPLE)
    check_against_catalog(assessment, catalog, questionnaire)
    card = score(catalog, assessment)
    assert card.overall.counts == {
        "verified": 70,
        "partial": 5,
        "failed": 3,
        "not_assessed": 67,
        "not_applicable": 27,
    }
    assert (card.overall.in_scope, card.overall.applicable, card.overall.gaps) == (172, 145, 75)
    assert card.overall.coverage == pytest.approx(70 / 145)
    assert card.by_chapter["C1"].in_scope == card.by_chapter["C10"].in_scope == 0
    # C9 stays in scope: a few of its requirements apply even without tools.
    c9 = card.by_chapter["C9"]
    assert (c9.in_scope, c9.applicable, c9.counts["verified"]) == (28, 4, 4)
    assert not card.target_demonstrated


def test_dates_stay_strings():
    assert load_assessment(EXAMPLE).application["assessment_date"] == "2026-12-01"


def test_levels_are_cumulative_and_everything_starts_unassessed(catalog):
    level1 = _score(catalog, target_level=1).overall
    level2 = _score(catalog, target_level=2).overall
    assert level1.in_scope == 79
    assert level2.in_scope == 79 + 141
    assert level1.counts["not_assessed"] == 79
    assert level1.coverage == 0


def test_verified_needs_evidence(catalog):
    without = _score(catalog, scope=ALL_OUT, results={"C2.1.1": {"status": "verified"}})
    assert without.overall.counts["verified"] == 0
    assert without.verified_without_evidence == 1
    with_evidence = _score(
        catalog, scope=ALL_OUT, results={"C2.1.1": {"status": "verified", "evidence": "tests/x.py"}}
    )
    assert with_evidence.overall.counts["verified"] == 1


def test_not_applicable_needs_justification_and_leaves_coverage(catalog):
    bare = _score(catalog, scope=ALL_OUT, results={"C2.1.1": {"status": "not_applicable"}})
    assert bare.overall.counts["not_applicable"] == 0
    assert bare.not_applicable_without_justification == 1
    justified = _score(
        catalog,
        scope=ALL_OUT,
        results={"C2.1.1": {"status": "not_applicable", "notes": "no such feature"}},
    )
    assert justified.overall.applicable == justified.overall.in_scope - 1


def test_chapter_exclusion_needs_justification(catalog):
    card = _score(catalog, scope={"C2": {"in_scope": False}})
    assert card.by_chapter["C2"].in_scope > 0
    assert card.chapters_excluded_without_justification == 1


def test_full_verification_is_reported(catalog):
    level1_c2 = [
        r["id"]
        for c in catalog["chapters"]
        if c["id"] == "C2"
        for s in c["sections"]
        for r in s["requirements"]
        if r["level"] == 1
    ]
    results = {rid: {"status": "verified", "evidence": "tests/x.py"} for rid in level1_c2}
    card = _score(catalog, scope=ALL_OUT, results=results)
    assert card.overall.coverage == 1
    assert card.target_demonstrated


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"target_level": 4}, "target_level"),
        ({"results": {"C2.1.1": {"status": "passed"}}}, "results/C2.1.1/status"),
        ({"results": {"bogus": {"status": "verified"}}}, "results"),
        ({"application": {}}, "application"),
        ({"application": {"name": "x", "assessment_date": "1 Dec"}}, "assessment_date"),
    ],
)
def test_invalid_assessments_are_rejected(overrides, message):
    with pytest.raises(AssessmentError, match=message):
        parse_assessment(minimal_assessment(**overrides))


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"results": {"C99.1.1": {"status": "failed"}}}, "C99.1.1"),
        ({"results": {"C10.2.6": {"status": "failed"}}}, "C10.2.6"),  # removed upstream
        ({"scope": {"C99": {"in_scope": False}}}, "C99"),
        ({"capabilities": {"telepathy": True}}, "telepathy"),
        ({"standard": {"id": "OWASP-AISVS", "version": "9.99"}}, "9.99"),
    ],
)
def test_references_must_exist_in_the_catalogue(catalog, questionnaire, overrides, message):
    assessment = parse_assessment(minimal_assessment(**overrides))
    with pytest.raises(AssessmentError, match=message):
        check_against_catalog(assessment, catalog, questionnaire)
