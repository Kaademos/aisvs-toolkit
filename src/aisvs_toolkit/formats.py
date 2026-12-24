# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""The file formats AISVS Toolkit reads and writes, and their versions.

Each format carries its own ``schema_version`` (semantic versioning), separate from the
toolkit version and from the AISVS version. The rules, which docs/compatibility.md
explains for users:

* same major version, same or older minor version: the file is read;
* same major version, newer minor version: refused, because the file may hold fields
  this copy of the toolkit does not understand. Upgrading the toolkit fixes it;
* different major version: refused, with a pointer to the migration notes.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from importlib import resources
from typing import Any

_VERSION = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
_POLICY = "https://github.com/Kaademos/aisvs-toolkit/blob/main/docs/compatibility.md"


@dataclass(frozen=True)
class Format:
    name: str
    version: str
    title: str
    package: str | None  # Python package holding the schema, or None for a data file
    schema: str  # file name in the package, or path under the data folder

    def load_schema(self) -> dict[str, Any]:
        if self.package is None:
            from aisvs_toolkit import data  # imported here: data imports the loaders

            text = (data.data_root() / self.schema).read_text(encoding="utf-8")
        else:
            text = resources.files(self.package).joinpath(self.schema).read_text(encoding="utf-8")
        return json.loads(text)


FORMATS: dict[str, Format] = {
    f.name: f
    for f in (
        Format(
            "assessment",
            "1.0.0",
            "Assessment file (security/aisvs-assessment.yml)",
            "aisvs_toolkit.assessment",
            "assessment.schema.json",
        ),
        Format(
            "profile",
            "1.0.0",
            "Application profile (security/aisvs-profile.yml)",
            "aisvs_toolkit.starter",
            "profile.schema.json",
        ),
        Format(
            "evidence",
            "1.0.0",
            "Automated evidence file (written by pytest --aisvs-evidence)",
            "aisvs_toolkit",
            "evidence.schema.json",
        ),
        Format(
            "catalog",
            "1.0.0",
            "Requirements catalogue (catalog/json, yaml and csv)",
            None,
            "catalog/schema/catalog.schema.json",
        ),
        Format(
            "guidance",
            "1.0.0",
            "Developer guidance (guidance/v*/guidance.json and the chapter .yaml files)",
            "aisvs_toolkit.guidance",
            "guidance.schema.json",
        ),
        Format(
            "architecture-profile",
            "1.0.0",
            "Architecture profile (profiles/architectures/*.yaml)",
            "aisvs_toolkit.guidance",
            "architecture-profile.schema.json",
        ),
    )
}


def version_problem(name: str, document: Any) -> str | None:
    """Why this document's format version cannot be read, or None if it can.

    A missing or malformed ``schema_version`` returns None: the schema reports that
    with the rest of the structural problems.
    """
    supported = FORMATS[name].version
    found = document.get("schema_version") if isinstance(document, dict) else None
    match = _VERSION.match(found) if isinstance(found, str) else None
    if match is None:
        return None
    major, minor = int(match[1]), int(match[2])
    known_major, known_minor = (int(part) for part in supported.split(".")[:2])
    if major == known_major and minor <= known_minor:
        return None
    if (major, minor) > (known_major, known_minor):
        return (
            f"schema_version {found} is newer than this version of AISVS Toolkit "
            f"understands ({supported}). Upgrade AISVS Toolkit to read this file."
        )
    return (
        f"schema_version {found} is an older format that this version of AISVS Toolkit "
        f"no longer reads (it reads {known_major}.x). See {_POLICY}"
    )
