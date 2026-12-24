# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Record results in an assessment file without disturbing the rest of it.

The file is edited in place with a round-trip YAML parser, so comments, ordering and
quoting written by people are kept.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap
from ruamel.yaml.scalarstring import DoubleQuotedScalarString

from aisvs_toolkit.assessment.model import METHODS, STATUS_LABELS, AssessmentError

#: Result fields in the order they are written.
FIELDS = ("status", "method", "evidence", "owner", "ticket", "review_date", "notes")


def _yaml() -> YAML:
    yaml = YAML()
    yaml.preserve_quotes = True
    yaml.width = 4096  # never re-wrap lines that people wrote
    yaml.indent(mapping=2, sequence=4, offset=2)
    return yaml


def _scalar(field: str, value: str) -> Any:
    # Quote values a YAML reader could take for a number, date or boolean.
    return DoubleQuotedScalarString(value) if field in ("ticket", "review_date") else value


def set_results(
    path: Path, catalog: dict[str, Any], requirement_ids: list[str], changes: dict[str, str]
) -> list[str]:
    """Apply ``changes`` to each requirement's result and save the file.

    Returns the IDs that were changed. Raises :class:`AssessmentError` when the change
    would record "verified" without evidence or "not applicable" without a reason.
    """
    unknown = sorted(set(changes) - set(FIELDS))
    if unknown:
        raise AssessmentError(f"unknown result fields: {', '.join(unknown)}")
    if "status" in changes and changes["status"] not in STATUS_LABELS:
        raise AssessmentError(f"status must be one of: {', '.join(STATUS_LABELS)}")
    if changes.get("method") and changes["method"] not in METHODS:
        raise AssessmentError(f"method must be one of: {', '.join(METHODS)}")

    order = [
        r["id"]
        for c in catalog["chapters"]
        for s in c["sections"]
        for r in s["requirements"]
        if r["status"] == "active"
    ]
    position = {rid: index for index, rid in enumerate(order)}
    if bad := [rid for rid in requirement_ids if rid not in position]:
        version = catalog["standard"]["version"]
        raise AssessmentError(f"not active requirements of AISVS {version}: {', '.join(bad)}")

    yaml = _yaml()
    document = yaml.load(path.read_text(encoding="utf-8"))
    if not isinstance(document, CommentedMap):
        raise AssessmentError(f"{path}: not an assessment file")
    results = document.get("results")
    if not results:  # missing, null or the empty `{}` written by `aisvs init`
        results = CommentedMap()
        document["results"] = results

    for rid in requirement_ids:
        entry = results.get(rid)
        if entry is None:
            entry = CommentedMap()
            # Keep the results in the order of the standard.
            after = [key for key in results if position.get(key, -1) < position[rid]]
            results.insert(len(after), rid, entry)
        for field in FIELDS:
            if field not in changes:
                continue
            if changes[field] == "":
                entry.pop(field, None)
            else:
                entry[field] = _scalar(field, changes[field])
        if "status" not in entry:
            raise AssessmentError(f"{rid}: no status yet. Add --status")
        if entry["status"] == "verified" and not str(entry.get("evidence", "")).strip():
            raise AssessmentError(f"{rid}: 'verified' needs evidence. Add --evidence")
        if entry["status"] == "not_applicable" and not str(entry.get("notes", "")).strip():
            raise AssessmentError(f"{rid}: 'not_applicable' needs a reason. Add --notes")

    buffer = io.StringIO()
    yaml.dump(document, buffer)
    path.write_text(buffer.getvalue(), encoding="utf-8", newline="\n")
    return list(requirement_ids)


def round_trip(text: str) -> str:
    """Load and dump ``text`` unchanged. Used to check that editing keeps a file intact."""
    yaml = _yaml()
    buffer = io.StringIO()
    yaml.dump(yaml.load(text), buffer)
    return buffer.getvalue()
