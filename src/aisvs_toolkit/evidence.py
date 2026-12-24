# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Automated evidence: results of tests that are linked to AISVS requirements.

Automated evidence is kept apart from the assessment. A test result is a fact about one
behaviour on one run. Whether a requirement is met is a judgement recorded by a person
in the assessment file. The toolkit compares the two and never turns a passing test
into a "verified" status by itself.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

import jsonschema

from aisvs_toolkit.formats import FORMATS, version_problem

SCHEMA_VERSION = FORMATS["evidence"].version
NOTE = (
    "Automated test results. A passing test is evidence for the behaviour it checks, "
    "not proof that the whole requirement is met."
)
#: Verification methods that claim an automated test exists.
AUTOMATED_METHODS = ("Automated test", "Automated and manual")


class EvidenceError(ValueError):
    """Raised when an evidence file cannot be read or does not match the schema."""


@dataclass(frozen=True)
class TestResult:
    __test__ = False  # not a pytest test class

    test: str
    outcome: str


@dataclass(frozen=True)
class Evidence:
    version: str
    tool: str
    requirements: dict[str, tuple[TestResult, ...]]

    def results(self, requirement_id: str) -> tuple[TestResult, ...]:
        return self.requirements.get(requirement_id, ())

    def state(self, requirement_id: str) -> str:
        """``failing``, ``passing``, ``not run`` or ``none`` for one requirement.

        ``passing`` means at least one test passed and none failed. Skipped tests alone
        do not count as passing.
        """
        outcomes = [r.outcome for r in self.results(requirement_id)]
        if not outcomes:
            return "none"
        if "failed" in outcomes:
            return "failing"
        return "passing" if "passed" in outcomes else "not run"

    def summary(self, requirement_id: str) -> str:
        """Short text such as ``2 passed, 1 failed``; empty when there are no tests."""
        outcomes = [r.outcome for r in self.results(requirement_id)]
        parts = [
            f"{outcomes.count(outcome)} {outcome}"
            for outcome in ("passed", "failed", "skipped", "not run")
            if outcome in outcomes
        ]
        return ", ".join(parts)


def evidence_schema() -> dict[str, Any]:
    text = resources.files("aisvs_toolkit").joinpath("evidence.schema.json")
    return json.loads(text.read_text(encoding="utf-8"))


def build_document(
    version: str, requirements: dict[str, list[dict[str, str]]], tool: str
) -> dict[str, Any]:
    """The evidence file content for the given results."""
    return {
        "schema_version": SCHEMA_VERSION,
        "standard": {"id": "OWASP-AISVS", "version": version},
        "tool": tool,
        "note": NOTE,
        "requirements": dict(sorted(requirements.items())),
    }


def parse_evidence(data: Any, source: str = "evidence") -> Evidence:
    if problem := version_problem("evidence", data):
        raise EvidenceError(f"{source}: {problem}")
    errors = sorted(
        jsonschema.Draft202012Validator(evidence_schema()).iter_errors(data),
        key=lambda e: list(e.absolute_path),
    )
    if errors:
        first = errors[0]
        location = "/".join(str(p) for p in first.absolute_path) or "(top level)"
        raise EvidenceError(f"{source}: {location}: {first.message}")
    return Evidence(
        version=data["standard"]["version"],
        tool=data.get("tool", ""),
        requirements={
            rid: tuple(TestResult(item["test"], item["outcome"]) for item in items)
            for rid, items in data["requirements"].items()
        },
    )


def load_evidence(path: Path) -> Evidence:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise EvidenceError(f"{path}: not valid JSON: {exc}") from exc
    return parse_evidence(data, str(path))
