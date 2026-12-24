# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Run the verification examples the way an adopting team would: as their own suite."""

import json
import re
import subprocess
import sys

from conftest import ROOT

EXAMPLES = ROOT / "examples" / "verification"


def _run(*args, cwd=EXAMPLES):
    return subprocess.run(  # noqa: S603
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def test_examples_pass_and_write_evidence(tmp_path, guidance):
    evidence = tmp_path / "aisvs-evidence.json"
    result = _run("--aisvs-evidence", str(evidence))
    assert result.returncode == 0, result.stdout + result.stderr

    summary = json.loads(evidence.read_text("utf-8"))
    covered = summary["requirements"]
    assert sorted(covered) == ["C2.1.4", "C7.1.1", "C7.4.2", "C8.1.1", "C9.1.2", "C9.2.1"]
    assert set(covered) <= set(guidance)  # every ID is an active AISVS requirement
    assert all(test["outcome"] == "passed" for tests in covered.values() for test in tests)
    assert "not proof" in summary["note"]


def test_readme_lists_exactly_the_requirements_the_examples_cover():
    marked = set()
    for path in EXAMPLES.glob("test_*.py"):
        marked |= set(re.findall(r'@pytest\.mark\.aisvs\("([^"]+)"\)', path.read_text("utf-8")))
    readme = (EXAMPLES / "README.md").read_text("utf-8")
    listed = set(re.findall(r"^\| \[((?:C\d+|AC)\.\d+\.\d+)\]", readme, flags=re.MULTILINE))
    assert listed == marked


def test_marker_rejects_something_that_is_not_a_requirement_id(tmp_path):
    for name in ("conftest.py", "toy_assistant.py"):
        (tmp_path / name).write_text((EXAMPLES / name).read_text("utf-8"), "utf-8")
    (tmp_path / "test_bad.py").write_text(
        'import pytest\n\n@pytest.mark.aisvs("nine point one")\ndef test_x():\n    pass\n', "utf-8"
    )
    result = _run(cwd=tmp_path)
    assert result.returncode != 0
    assert "is not an AISVS requirement ID" in result.stdout + result.stderr
