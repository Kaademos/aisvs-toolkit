# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Load and validate the developer guidance files (one YAML file per chapter)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from importlib import resources
from pathlib import Path
from typing import Any

import jsonschema
import yaml

FIELDS = ("build", "why", "applies_when", "test", "evidence")
#: The five questions the guidance answers, in the order they are shown.
LABELS = {
    "build": "What to build",
    "why": "Why it matters",
    "applies_when": "When it applies",
    "test": "How to test it",
    "evidence": "Evidence to keep",
    "interpretation": "How we read the requirement",
}
REVIEW_LABELS = {
    "draft": "Draft. No security practitioner has reviewed this chapter yet",
    "reviewed": "Reviewed",
}


class GuidanceError(ValueError):
    """Raised when a guidance file is not valid or does not match the catalogue."""


@dataclass(frozen=True)
class Guidance:
    """Guidance for one requirement."""

    build: str
    why: str
    applies_when: str
    test: str
    evidence: tuple[str, ...]
    #: Set when the requirement's wording is open to more than one reading.
    interpretation: str = ""

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["evidence"] = list(self.evidence)
        if not self.interpretation:
            del data["interpretation"]
        return data


@dataclass(frozen=True)
class Review:
    """Who has checked a chapter's guidance."""

    status: str = "draft"
    reviewed_by: tuple[str, ...] = ()
    reviewed_on: str = ""

    @property
    def label(self) -> str:
        if self.status != "reviewed":
            return REVIEW_LABELS["draft"]
        return f"Reviewed by {', '.join(self.reviewed_by)} on {self.reviewed_on}"


def guidance_schema() -> dict[str, Any]:
    text = resources.files("aisvs_toolkit.guidance").joinpath("guidance.schema.json")
    return json.loads(text.read_text(encoding="utf-8"))


def schema_problems(errors: list[jsonschema.ValidationError]) -> str:
    """Readable list of schema errors, with long values shortened."""
    lines = []
    for error in errors:
        where = "/".join(str(part) for part in error.absolute_path) or "(file)"
        message = error.message
        if len(message) > 160:
            message = f"{message[:60]} ... {message[-80:]}"
        lines.append(f"  {where}: {message}")
    return f"{len(errors)} problem(s):\n" + "\n".join(lines)


def _one_line(text: str) -> str:
    return " ".join(text.split())


def load_chapter(path: Path, version: str) -> tuple[str, dict[str, Guidance]]:
    """Read one chapter file. Returns the chapter ID and its guidance by requirement ID."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise GuidanceError(f"{path}: not valid YAML: {exc}") from exc
    validator = jsonschema.Draft202012Validator(guidance_schema())
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path))
    if errors:
        raise GuidanceError(f"{path}: {schema_problems(errors)}")
    chapter = data["chapter"]
    problems = []
    if path.stem != chapter:
        problems.append(f"file is named {path.name} but says chapter {chapter}")
    if data["standard"]["version"] != version:
        problems.append(f"is for AISVS {data['standard']['version']}, expected {version}")
    for requirement_id in data["requirements"]:
        if not requirement_id.startswith(f"{chapter}."):
            problems.append(f"{requirement_id} does not belong to chapter {chapter}")
    if problems:
        raise GuidanceError(f"{path}: " + "; ".join(problems))
    return chapter, {
        requirement_id: Guidance(
            build=_one_line(entry["build"]),
            why=_one_line(entry["why"]),
            applies_when=_one_line(entry["applies_when"]),
            test=_one_line(entry["test"]),
            evidence=tuple(_one_line(item) for item in entry["evidence"]),
            interpretation=_one_line(entry.get("interpretation", "")),
        )
        for requirement_id, entry in data["requirements"].items()
    }


def load_guidance(
    directory: Path, catalog: dict[str, Any], *, complete: bool = True
) -> dict[str, Guidance]:
    """Read every chapter file in ``directory`` and check it against the catalogue.

    Guidance must exist for active requirements only, in catalogue order. With
    ``complete`` (the default) every active requirement must have guidance.
    """
    version = catalog["standard"]["version"]
    active = {
        chapter["id"]: [
            r["id"]
            for s in chapter["sections"]
            for r in s["requirements"]
            if r["status"] == "active"
        ]
        for chapter in catalog["chapters"]
    }
    found: dict[str, dict[str, Guidance]] = {}
    for path in sorted(directory.glob("*.yaml")):
        chapter, entries = load_chapter(path, version)
        found[chapter] = entries

    problems = []
    for chapter in sorted(set(found) - set(active)):
        problems.append(f"{chapter}: no such chapter in AISVS {version}")
    result: dict[str, Guidance] = {}
    for chapter, expected in active.items():
        entries = found.get(chapter)
        if entries is None:
            if complete:
                problems.append(f"{chapter}: no guidance file")
            continue
        unknown = [r for r in entries if r not in expected]
        missing = [r for r in expected if r not in entries]
        if unknown:
            problems.append(f"{chapter}: not active requirements in AISVS {version}: {unknown}")
        if missing and complete:
            problems.append(f"{chapter}: no guidance for: {missing}")
        if not unknown and [r for r in expected if r in entries] != list(entries):
            problems.append(f"{chapter}: requirements are not in catalogue order")
        result.update({r: entries[r] for r in expected if r in entries})
    if problems:
        raise GuidanceError("guidance does not match the catalogue:\n  " + "\n  ".join(problems))
    return result


def load_reviews(directory: Path) -> dict[str, Review]:
    """Review status of each chapter file in ``directory``, by chapter ID."""
    reviews = {}
    for path in sorted(directory.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        review = data.get("review", {}) if isinstance(data, dict) else {}
        reviews[path.stem] = Review(
            status=review.get("status", "draft"),
            reviewed_by=tuple(review.get("reviewed_by", ())),
            reviewed_on=review.get("reviewed_on", ""),
        )
    return reviews
