# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Find the toolkit's data files: the catalogue, the questionnaire and the guidance.

An installed copy carries them inside the package (``aisvs_toolkit/_data``). A clone of
the repository uses the files in the repository itself. Both have the same layout.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from aisvs_toolkit.assessment.model import Questionnaire, load_questionnaire
from aisvs_toolkit.guidance.model import Guidance, load_guidance

DEFAULT_VERSION = "1.01"


class DataError(RuntimeError):
    """Raised when the toolkit's data files cannot be found."""


def data_root() -> Path:
    """Folder that holds ``catalog/``, ``profiles/`` and ``guidance/``."""
    package = Path(__file__).resolve().parent
    for candidate in (package / "_data", package.parents[1]):
        if (candidate / "catalog" / "json").is_dir():
            return candidate
    raise DataError("AISVS Toolkit data files were not found. Reinstall the package.")


def supported_versions(root: Path | None = None) -> list[str]:
    folder = (root or data_root()) / "catalog" / "json"
    return sorted(p.stem.removeprefix("aisvs-v") for p in folder.glob("aisvs-v*.json"))


@lru_cache(maxsize=4)
def load_catalog(version: str = DEFAULT_VERSION, root: Path | None = None) -> dict[str, Any]:
    path = (root or data_root()) / "catalog" / "json" / f"aisvs-v{version}.json"
    if not path.is_file():
        raise DataError(f"AISVS {version} is not supported by this version of the toolkit")
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=2)
def questionnaire(root: Path | None = None) -> Questionnaire:
    return load_questionnaire((root or data_root()) / "profiles" / "applicability.yaml")


@lru_cache(maxsize=4)
def guidance(version: str = DEFAULT_VERSION, root: Path | None = None) -> dict[str, Guidance]:
    base = root or data_root()
    return load_guidance(base / "guidance" / f"v{version}", load_catalog(version, base))


def architecture_ids(root: Path | None = None) -> list[str]:
    folder = (root or data_root()) / "profiles" / "architectures"
    return sorted(p.stem for p in folder.glob("*.yaml"))
