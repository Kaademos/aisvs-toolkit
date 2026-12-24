# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Load the application profile (``security/aisvs-profile.yml``)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

import jsonschema
import yaml

from aisvs_toolkit.assessment.model import _load_yaml
from aisvs_toolkit.formats import version_problem

DEFAULT_PROFILE = "security/aisvs-profile.yml"
DEFAULT_ASSESSMENT = "security/aisvs-assessment.yml"


class ProfileError(ValueError):
    """Raised when a profile file cannot be read or does not match the schema."""


@dataclass(frozen=True)
class Profile:
    version: str
    application: dict[str, str]
    target_level: int
    capabilities: dict[str, bool]
    architectures: tuple[str, ...] = ()
    assessment: str | None = None
    review: dict[str, str] | None = None


def profile_schema() -> dict[str, Any]:
    text = resources.files("aisvs_toolkit.starter").joinpath("profile.schema.json")
    return json.loads(text.read_text(encoding="utf-8"))


def parse_profile(data: Any, source: str = "profile") -> Profile:
    if problem := version_problem("profile", data):
        raise ProfileError(f"{source}: {problem}")
    validator = jsonschema.Draft202012Validator(profile_schema())
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path))
    if errors:
        lines = [
            f"{'/'.join(str(p) for p in e.absolute_path) or '(top level)'}: {e.message}"
            for e in errors
        ]
        raise ProfileError(f"{source}: " + "; ".join(lines))
    return Profile(
        version=data["standard"]["version"],
        application=dict(data["application"]),
        target_level=data["target_level"],
        capabilities=dict(data["capabilities"]),
        architectures=tuple(data.get("architectures", ())),
        assessment=data.get("assessment"),
        review=data.get("review"),
    )


def load_profile(path: Path) -> Profile:
    try:
        data = _load_yaml(path)
    except yaml.YAMLError as exc:
        raise ProfileError(f"{path}: not valid YAML: {exc}") from exc
    return parse_profile(data, str(path))
