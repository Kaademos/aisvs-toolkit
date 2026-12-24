# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Checks on the committed catalogue for AISVS 1.01."""

import csv
import json
from pathlib import Path

import jsonschema
import pytest
import yaml

from aisvs_toolkit.catalog import upstream
from aisvs_toolkit.catalog.build import build_catalog, outputs
from aisvs_toolkit.catalog.cli import main

ROOT = Path(__file__).resolve().parents[1]
CATALOG_DIR = ROOT / "catalog"
VERSION = "1.01"
SOURCE_DIR = CATALOG_DIR / "sources" / f"v{VERSION}"


@pytest.fixture(scope="module")
def data():
    return json.loads((CATALOG_DIR / "json" / f"aisvs-v{VERSION}.json").read_text("utf-8"))


def _requirements(data):
    return [r for c in data["chapters"] for s in c["sections"] for r in s["requirements"]]


def test_committed_files_match_vendored_sources():
    catalog = build_catalog(VERSION, SOURCE_DIR)
    for path, content in outputs(catalog, CATALOG_DIR).items():
        assert path.read_text("utf-8") == content, f"{path} is stale: run 'aisvs-catalog build'"


def test_json_validates_against_schema(data):
    schema = json.loads((CATALOG_DIR / "schema" / "catalog.schema.json").read_text("utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.validate(data, schema)


def test_pinned_to_upstream_release(data):
    assert data["standard"]["version"] == VERSION
    assert data["source"]["tag"] == "v1.01"
    assert data["source"]["commit"] == "3ae3af45c363467b8ad823ef79219236e67ca22f"
    assert data["license"]["spdx"] == "CC-BY-SA-4.0"
    assert data["license"]["copyright"] == "Copyright © 2025-2026 The AISVS Project"
    assert "The AISVS Project" in data["license"]["attribution"]


def test_structure_of_aisvs_1_01(data):
    assert [c["id"] for c in data["chapters"]] == [f"C{n}" for n in range(1, 13)] + ["AC"]
    assert data["summary"]["requirements"] == {
        "total": 283,
        "active": 282,
        "removed": 1,
        "by_level": {"1": 79, "2": 141, "3": 62},
        "by_kind": {"chapter": 213, "appendix": 69},
    }


def test_identifiers_are_unique_and_nested(data):
    ids = [r["id"] for r in _requirements(data)]
    assert len(ids) == len(set(ids))
    for chapter in data["chapters"]:
        for section in chapter["sections"]:
            assert section["id"].startswith(chapter["id"] + ".")
            for req in section["requirements"]:
                assert req["id"].startswith(section["id"] + ".")
                assert req["versioned_id"] == f"v{VERSION}-{req['id']}"


def test_known_requirements(data):
    by_id = {r["id"]: r for r in _requirements(data)}
    assert by_id["C9.1.1"] == {
        "id": "C9.1.1",
        "versioned_id": "v1.01-C9.1.1",
        "level": 1,
        "status": "active",
        "description": (
            "Verify that per-tool quotas and timeouts (e.g., CPU, memory, disk, egress, "
            "and execution time) are enforced by the runtime."
        ),
    }
    assert by_id["C10.2.6"]["status"] == "removed"
    assert by_id["AC.1.1"]["level"] == 1


def test_yaml_and_csv_carry_the_same_requirements(data):
    as_yaml = yaml.safe_load((CATALOG_DIR / "yaml" / f"aisvs-v{VERSION}.yaml").read_text("utf-8"))
    assert as_yaml == data

    with (CATALOG_DIR / "csv" / f"aisvs-v{VERSION}.csv").open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    expected = _requirements(data)
    assert [r["versioned_id"] for r in rows] == [r["versioned_id"] for r in expected]
    assert [r["description"] for r in rows] == [r["description"] for r in expected]
    assert [r["level"] for r in rows] == [str(r["level"] or "") for r in expected]


def test_tampered_source_is_rejected(tmp_path):
    source_dir = tmp_path / "sources" / f"v{VERSION}"
    source_dir.mkdir(parents=True)
    for path in SOURCE_DIR.iterdir():
        (source_dir / path.name).write_bytes(path.read_bytes())
    victim = next(source_dir.glob("*C09*.md"))
    victim.write_text(victim.read_text("utf-8").replace("| 1 |", "| 3 |"), "utf-8")

    with pytest.raises(upstream.IntegrityError, match="checksum"):
        build_catalog(VERSION, source_dir)
    assert main(["--catalog-dir", str(tmp_path), "check"]) == 2


def test_check_command_passes_on_repository(capsys):
    assert main(["--catalog-dir", str(CATALOG_DIR), "check"]) == 0
    assert "matches" in capsys.readouterr().out
