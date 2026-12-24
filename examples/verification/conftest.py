# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Link tests to AISVS requirements with ``@pytest.mark.aisvs("C9.1.2")``.

Copy this file next to your own tests to use the marker. With
``--aisvs-evidence FILE`` pytest also writes which requirement each test covers and
whether it passed, as a JSON file you can attach to an assessment as evidence.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

REQUIREMENT_ID = re.compile(r"^(C\d+|AC)\.\d+\.\d+$")
RESULTS = pytest.StashKey[dict]()


def pytest_addoption(parser):
    parser.addoption(
        "--aisvs-evidence",
        metavar="FILE",
        help="write a JSON summary of test results per AISVS requirement",
    )


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "aisvs(requirement_id, ...): AISVS requirements this test helps to verify"
    )
    config.stash[RESULTS] = {}


def _requirement_ids(item) -> list[str]:
    return [rid for marker in item.iter_markers("aisvs") for rid in marker.args]


def pytest_collection_modifyitems(items):
    for item in items:
        for requirement_id in _requirement_ids(item):
            if not REQUIREMENT_ID.match(str(requirement_id)):
                raise pytest.UsageError(
                    f"{item.nodeid}: {requirement_id!r} is not an AISVS requirement ID"
                )


def pytest_runtest_logreport(report):
    if report.when == "call" or (report.when == "setup" and report.outcome != "passed"):
        report.config_results[report.nodeid] = report.outcome


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    # Give the report access to the shared results, which live on the config.
    outcome.get_result().config_results = item.config.stash[RESULTS]


def pytest_collection_finish(session):
    session.config.stash[RESULTS].clear()
    session.aisvs_tests = {item.nodeid: _requirement_ids(item) for item in session.items}


def pytest_sessionfinish(session):
    target = session.config.getoption("--aisvs-evidence")
    if not target:
        return
    outcomes = session.config.stash[RESULTS]
    requirements: dict[str, list[dict[str, str]]] = {}
    for nodeid, requirement_ids in getattr(session, "aisvs_tests", {}).items():
        for requirement_id in requirement_ids:
            requirements.setdefault(requirement_id, []).append(
                {"test": nodeid, "outcome": outcomes.get(nodeid, "not run")}
            )
    summary = {
        "note": (
            "Automated test results. A passing test is evidence for the behaviour it "
            "checks, not proof that the whole requirement is met."
        ),
        "requirements": dict(sorted(requirements.items())),
    }
    Path(target).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
