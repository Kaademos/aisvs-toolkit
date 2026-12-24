# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Load and validate architecture profiles (``profiles/architectures/*.yaml``)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

import jsonschema
import yaml

from aisvs_toolkit.guidance.model import GuidanceError, schema_problems


@dataclass(frozen=True)
class ArchitectureProfile:
    id: str
    title: str
    summary: str
    use_cases: tuple[str, ...]
    capabilities: dict[str, bool]
    diagram: str
    components: tuple[tuple[str, str], ...]
    trust_boundaries: tuple[str, ...]
    risks: tuple[tuple[str, str], ...]
    focus: tuple[tuple[str, str], ...]
    references: tuple[tuple[str, str], ...] = ()


def profile_schema() -> dict[str, Any]:
    text = resources.files("aisvs_toolkit.guidance").joinpath("architecture-profile.schema.json")
    return json.loads(text.read_text(encoding="utf-8"))


def _one_line(text: str) -> str:
    return " ".join(text.split())


def load_profile(
    path: Path, catalog: dict[str, Any], capability_ids: set[str]
) -> ArchitectureProfile:
    """Read one profile and check it against the catalogue and the questionnaire."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise GuidanceError(f"{path}: not valid YAML: {exc}") from exc
    validator = jsonschema.Draft202012Validator(profile_schema())
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path))
    if errors:
        raise GuidanceError(f"{path}: {schema_problems(errors)}")

    problems = []
    if path.stem != data["id"]:
        problems.append(f"file is named {path.name} but has id {data['id']}")
    version = catalog["standard"]["version"]
    if data["standard"]["version"] != version:
        problems.append(f"is for AISVS {data['standard']['version']}, expected {version}")
    unknown = sorted(set(data["capabilities"]) - capability_ids)
    if unknown:
        problems.append(f"capabilities not in the questionnaire: {unknown}")
    sections = {s["id"] for c in catalog["chapters"] for s in c["sections"]}
    focus = [item["section"] for item in data["focus"]]
    missing = [s for s in focus if s not in sections]
    if missing:
        problems.append(f"focus sections not in AISVS {version}: {missing}")
    if len(set(focus)) != len(focus):
        problems.append("a focus section is listed twice")
    if problems:
        raise GuidanceError(f"{path}: " + "; ".join(problems))

    return ArchitectureProfile(
        id=data["id"],
        title=data["title"],
        summary=_one_line(data["summary"]),
        use_cases=tuple(_one_line(item) for item in data["use_cases"]),
        capabilities=dict(data["capabilities"]),
        diagram=data["diagram"],
        components=tuple(
            (_one_line(c["name"]), _one_line(c["description"])) for c in data["components"]
        ),
        trust_boundaries=tuple(_one_line(item) for item in data["trust_boundaries"]),
        risks=tuple((_one_line(r["title"]), _one_line(r["description"])) for r in data["risks"]),
        focus=tuple((item["section"], _one_line(item["reason"])) for item in data["focus"]),
        references=tuple((_one_line(r["title"]), r["url"]) for r in data["references"]),
    )


def load_profiles(
    directory: Path, catalog: dict[str, Any], capability_ids: set[str]
) -> list[ArchitectureProfile]:
    return [
        load_profile(path, catalog, capability_ids) for path in sorted(directory.glob("*.yaml"))
    ]
