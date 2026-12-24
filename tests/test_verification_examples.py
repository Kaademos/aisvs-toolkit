# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Run the verification examples the way an adopting team would: as their own suite."""

import json
import re
import subprocess
import sys

from conftest import ROOT

from aisvs_toolkit.evidence import load_evidence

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


def test_marker_rejects_ids_that_are_not_active_requirements(tmp_path):
    test = "import pytest\n\n@pytest.mark.aisvs({id!r})\ndef test_x():\n    pass\n"
    for requirement_id, message in [
        ("nine point one", "is not in OWASP AISVS 1.01"),
        ("C99.1.1", "is not in OWASP AISVS 1.01"),
        ("C10.2.6", "was removed from OWASP AISVS 1.01"),
    ]:
        (tmp_path / "test_bad.py").write_text(test.format(id=requirement_id), "utf-8")
        result = _run(cwd=tmp_path)
        assert result.returncode != 0
        assert message in result.stdout + result.stderr


def test_failed_and_skipped_tests_are_recorded(tmp_path):
    (tmp_path / "test_mixed.py").write_text(
        "import pytest\n\n"
        "@pytest.mark.aisvs('C2.1.4', 'C7.1.1')\ndef test_ok():\n    pass\n\n"
        "@pytest.mark.aisvs('C2.1.4')\ndef test_bad():\n    assert False\n\n"
        "@pytest.mark.aisvs('C9.1.2')\n@pytest.mark.skip\ndef test_later():\n    pass\n\n"
        "def test_unrelated():\n    pass\n",
        "utf-8",
    )
    target = tmp_path / "evidence.json"
    assert _run("--aisvs-evidence", str(target), cwd=tmp_path).returncode == 1
    evidence = load_evidence(target)
    assert evidence.tool == "pytest" and evidence.version == "1.01"
    assert evidence.state("C2.1.4") == "failing" and evidence.summary("C2.1.4") == (
        "1 passed, 1 failed"
    )
    assert evidence.state("C7.1.1") == "passing"
    assert evidence.state("C9.1.2") == "not run" and evidence.summary("C9.1.2") == "1 skipped"
    assert evidence.state("C1.1.1") == "none" and evidence.summary("C1.1.1") == ""
