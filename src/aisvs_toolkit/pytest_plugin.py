# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""pytest plugin that links tests to AISVS requirements.

Installed with the package, so there is nothing to configure::

    @pytest.mark.aisvs("C9.1.2")
    def test_agent_is_stopped_at_its_budget(): ...

    pytest --aisvs-evidence aisvs-evidence.json

The marker accepts one or more requirement IDs and rejects IDs that are not active
requirements of the AISVS version in use. The evidence file lists, for each
requirement, the tests that ran and their outcome. ``aisvs validate --evidence`` and
``aisvs report --evidence`` read it.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from aisvs_toolkit import data
from aisvs_toolkit.evidence import build_document

_OUTCOMES = pytest.StashKey[dict]()
_TESTS = pytest.StashKey[dict]()


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("aisvs", "OWASP AISVS")
    group.addoption(
        "--aisvs-evidence",
        metavar="FILE",
        help="write test results per AISVS requirement to FILE (JSON)",
    )
    group.addoption(
        "--aisvs-version",
        metavar="VERSION",
        default=data.DEFAULT_VERSION,
        help="AISVS version the requirement IDs refer to (default: %(default)s)",
    )


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers", "aisvs(requirement_id, ...): AISVS requirements this test helps to verify"
    )
    config.stash[_OUTCOMES] = {}
    config.stash[_TESTS] = {}


def _requirement_ids(item: pytest.Item) -> list[str]:
    return [str(rid) for marker in item.iter_markers("aisvs") for rid in marker.args]


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    version = config.getoption("--aisvs-version")
    try:
        catalog = data.load_catalog(version)
    except data.DataError as exc:
        if any(_requirement_ids(item) for item in items):
            raise pytest.UsageError(str(exc)) from exc
        return
    status = {
        r["id"]: r["status"]
        for c in catalog["chapters"]
        for s in c["sections"]
        for r in s["requirements"]
    }
    tests = config.stash[_TESTS]
    for item in items:
        ids = _requirement_ids(item)
        for requirement_id in ids:
            if status.get(requirement_id) != "active":
                reason = "was removed from" if requirement_id in status else "is not in"
                raise pytest.UsageError(
                    f"{item.nodeid}: {requirement_id!r} {reason} OWASP AISVS {version}"
                )
        if ids:
            tests[item.nodeid] = ids


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    # Set in pytest_runtest_makereport below.
    outcomes = getattr(report, "_aisvs_outcomes", None)
    if outcomes is None:
        return
    # A failure or skip in setup or teardown overrides a passing call.
    relevant = report.when == "call" or report.outcome != "passed"
    if relevant and outcomes.get(report.nodeid) != "failed":
        outcomes[report.nodeid] = report.outcome


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    outcome = yield
    outcome.get_result()._aisvs_outcomes = item.config.stash[_OUTCOMES]


def pytest_sessionfinish(session: pytest.Session) -> None:
    config = session.config
    target = config.getoption("--aisvs-evidence")
    if not target or hasattr(config, "workerinput"):
        return
    outcomes = config.stash[_OUTCOMES]
    requirements: dict[str, list[dict[str, str]]] = {}
    for nodeid, requirement_ids in config.stash[_TESTS].items():
        for requirement_id in requirement_ids:
            requirements.setdefault(requirement_id, []).append(
                {"test": nodeid, "outcome": outcomes.get(nodeid, "not run")}
            )
    document = build_document(config.getoption("--aisvs-version"), requirements, "pytest")
    Path(target).write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
