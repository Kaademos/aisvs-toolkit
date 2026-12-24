# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""File format versions and the compatibility rules in docs/compatibility.md."""

import json
import re

import jsonschema
import pytest
import yaml
from conftest import EXAMPLE, ROOT, minimal_assessment

from aisvs_toolkit import evidence, scaffold
from aisvs_toolkit.assessment.model import AssessmentError, parse_assessment
from aisvs_toolkit.catalog import model as catalog_model
from aisvs_toolkit.cli import main
from aisvs_toolkit.evidence import EvidenceError, parse_evidence
from aisvs_toolkit.formats import FORMATS, version_problem
from aisvs_toolkit.guidance import render as guidance_render
from aisvs_toolkit.starter.profile import ProfileError, parse_profile

PROFILE = {
    "schema_version": "1.0.0",
    "standard": {"id": "OWASP-AISVS", "version": "1.01"},
    "application": {"name": "demo", "owner": "Team A"},
    "target_level": 1,
    "capabilities": {"llm": True},
}
EVIDENCE = {
    "schema_version": "1.0.0",
    "standard": {"id": "OWASP-AISVS", "version": "1.01"},
    "requirements": {"C2.1.1": [{"test": "t", "outcome": "passed"}]},
}


@pytest.mark.parametrize(
    ("found", "expected"),
    [
        ("1.0.0", None),
        ("1.0.7", None),  # a patch release never changes what a file may contain
        ("1.1.0", "newer than this version"),
        ("2.0.0", "newer than this version"),
        ("0.9.0", "older format"),
        ("one", None),  # malformed: left for the schema to report
        (None, None),
    ],
)
def test_version_rule(found, expected):
    problem = version_problem("assessment", {"schema_version": found})
    assert problem is None if expected is None else expected in problem


@pytest.mark.parametrize(
    ("parse", "document", "error"),
    [
        (parse_assessment, minimal_assessment(), AssessmentError),
        (parse_profile, PROFILE, ProfileError),
        (parse_evidence, EVIDENCE, EvidenceError),
    ],
)
def test_each_reader_applies_the_rule(parse, document, error):
    parse(document)
    parse({**document, "schema_version": "1.0.9"})
    with pytest.raises(error, match="Upgrade AISVS Toolkit"):
        parse({**document, "schema_version": "1.1.0"})
    with pytest.raises(error, match="Upgrade AISVS Toolkit"):
        parse({**document, "schema_version": "2.0.0"})
    with pytest.raises(error, match="older format"):
        parse({**document, "schema_version": "0.3.0"})
    with pytest.raises(error, match="schema_version"):
        parse({**document, "schema_version": "latest"})
    missing = {k: v for k, v in document.items() if k != "schema_version"}
    with pytest.raises(error, match="schema_version"):
        parse(missing)


@pytest.mark.parametrize("name", sorted(FORMATS))
def test_every_format_has_a_valid_schema(name):
    schema = FORMATS[name].load_schema()
    jsonschema.Draft202012Validator.check_schema(schema)
    assert schema["$id"].startswith("https://github.com/Kaademos/aisvs-toolkit/blob/main/")
    assert (ROOT / schema["$id"].split("/blob/main/")[1]).is_file()
    assert "schema_version" in schema["required"]


def test_writers_use_the_registered_versions(catalog):
    """What the toolkit writes must carry the version the registry says it reads."""
    assert catalog_model.SCHEMA_VERSION == FORMATS["catalog"].version == catalog["schema_version"]
    assert FORMATS["guidance"].version == guidance_render.SCHEMA_VERSION
    assert FORMATS["evidence"].version == evidence.SCHEMA_VERSION
    written = json.loads((ROOT / "guidance" / "v1.01" / "guidance.json").read_text("utf-8"))
    assert written["schema_version"] == FORMATS["guidance"].version

    files = {
        "assessment": [EXAMPLE, ROOT / "starter-kit" / "security" / "aisvs-assessment.yml"],
        "profile": [
            EXAMPLE.with_name("aisvs-profile.yml"),
            ROOT / "starter-kit" / "security" / "aisvs-profile.yml",
        ],
        "architecture-profile": sorted((ROOT / "profiles" / "architectures").glob("*.yaml")),
        "guidance": sorted((ROOT / "guidance" / "v1.01").glob("*.yaml")),
    }
    for name, paths in files.items():
        assert paths, name
        for path in paths:
            document = yaml.safe_load(path.read_text("utf-8"))
            assert document["schema_version"] == FORMATS[name].version, path

    source = (ROOT / "src" / "aisvs_toolkit" / "scaffold.py").read_text("utf-8")
    assert set(re.findall(r'schema_version: "([^"]+)"', source)) == {"1.0.0"}
    assert scaffold  # the module the versions above are read from
    core = (ROOT / "src/aisvs_toolkit/portal/assets/core.js").read_text("utf-8")
    assert f'FORMAT_VERSION = "{FORMATS["assessment"].version}"' in core


def test_schema_command_lists_and_prints(capsys, tmp_path):
    assert main(["schema"]) == 0
    listing = capsys.readouterr().out
    for name, fmt in FORMATS.items():
        assert re.search(rf"^{name}\s+{re.escape(fmt.version)}\s", listing, re.M)

    assert main(["schema", "assessment"]) == 0
    assert json.loads(capsys.readouterr().out)["title"]

    target = tmp_path / "profile.schema.json"
    assert main(["schema", "profile", "--output", str(target)]) == 0
    jsonschema.validate(PROFILE, json.loads(target.read_text("utf-8")))

    with pytest.raises(SystemExit):
        main(["schema", "nonsense"])
