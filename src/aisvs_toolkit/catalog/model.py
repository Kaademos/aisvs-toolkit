# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Data model for the requirements catalogue."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

#: Version of the catalogue file format (not of AISVS). Follows semantic versioning.
SCHEMA_VERSION = "1.0.0"

STANDARD_ID = "OWASP-AISVS"
STANDARD_NAME = "OWASP Artificial Intelligence Security Verification Standard"
LICENSE_SPDX = "CC-BY-SA-4.0"
LICENSE_URL = "https://creativecommons.org/licenses/by-sa/4.0/"
TOOLKIT_URL = "https://github.com/Kaademos/aisvs-toolkit"


@dataclass(frozen=True)
class Requirement:
    id: str
    description: str
    level: int | None
    status: str  # "active" or "removed"

    def to_dict(self, version: str) -> dict[str, Any]:
        return {
            "id": self.id,
            "versioned_id": f"v{version}-{self.id}",
            "level": self.level,
            "status": self.status,
            "description": self.description,
        }


@dataclass(frozen=True)
class Section:
    id: str
    title: str
    description: str
    requirements: tuple[Requirement, ...]

    def to_dict(self, version: str) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "requirements": [r.to_dict(version) for r in self.requirements],
        }


@dataclass(frozen=True)
class Chapter:
    id: str
    kind: str  # "chapter" or "appendix"
    title: str
    objective: str
    source_file: str
    sections: tuple[Section, ...]

    def requirements(self) -> list[Requirement]:
        return [r for s in self.sections for r in s.requirements]

    def to_dict(self, version: str) -> dict[str, Any]:
        return {
            "id": self.id,
            "kind": self.kind,
            "title": self.title,
            "objective": self.objective,
            "source_file": self.source_file,
            "sections": [s.to_dict(version) for s in self.sections],
        }


@dataclass(frozen=True)
class Source:
    repository: str
    tag: str
    commit: str
    path: str
    copyright: str


@dataclass(frozen=True)
class Catalog:
    version: str
    source: Source
    chapters: tuple[Chapter, ...] = field(default_factory=tuple)

    def requirements(self) -> list[Requirement]:
        return [r for c in self.chapters for r in c.requirements()]

    def summary(self) -> dict[str, Any]:
        reqs = self.requirements()
        active = [r for r in reqs if r.status == "active"]
        return {
            "chapters": sum(c.kind == "chapter" for c in self.chapters),
            "appendices": sum(c.kind == "appendix" for c in self.chapters),
            "sections": sum(len(c.sections) for c in self.chapters),
            "requirements": {
                "total": len(reqs),
                "active": len(active),
                "removed": len(reqs) - len(active),
                "by_level": {
                    str(level): sum(r.level == level for r in active) for level in (1, 2, 3)
                },
                "by_kind": {
                    kind: sum(
                        r.status == "active"
                        for c in self.chapters
                        if c.kind == kind
                        for r in c.requirements()
                    )
                    for kind in ("chapter", "appendix")
                },
            },
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "standard": {"id": STANDARD_ID, "name": STANDARD_NAME, "version": self.version},
            "source": {
                "repository": self.source.repository,
                "tag": self.source.tag,
                "commit": self.source.commit,
                "path": self.source.path,
            },
            "license": {
                "spdx": LICENSE_SPDX,
                "url": LICENSE_URL,
                "copyright": f"Copyright © {self.source.copyright}",
                "attribution": (
                    f"Adapted from OWASP AISVS {self.version} ({self.source.repository}), "
                    f"© {self.source.copyright}, licensed under CC BY-SA 4.0. "
                    f"Converted to structured data by AISVS Toolkit ({TOOLKIT_URL})."
                ),
                "changes": [
                    "Converted from Markdown tables to structured data.",
                    "Removed the bold markup around 'Verify that'.",
                    "Requirement wording and levels are unchanged.",
                ],
            },
            "summary": self.summary(),
            "chapters": [c.to_dict(self.version) for c in self.chapters],
        }
