# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Compare two versions of the requirements catalogue."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Change:
    id: str
    kind: str  # added, removed, text, level
    old: str = ""
    new: str = ""


@dataclass
class CatalogDiff:
    old_version: str
    new_version: str
    changes: list[Change] = field(default_factory=list)
    unchanged: int = 0

    def of_kind(self, kind: str) -> list[Change]:
        return [c for c in self.changes if c.kind == kind]

    @property
    def changed_ids(self) -> set[str]:
        return {c.id for c in self.changes}


KINDS = {
    "added": "Added",
    "removed": "Removed",
    "text": "Wording changed",
    "level": "Level changed",
}


def _active(catalog: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        r["id"]: r
        for c in catalog["chapters"]
        for s in c["sections"]
        for r in s["requirements"]
        if r["status"] == "active"
    }


def diff_catalogs(old: dict[str, Any], new: dict[str, Any]) -> CatalogDiff:
    """Changes to active requirements from ``old`` to ``new``, matched by ID.

    AISVS does not reuse identifiers, so a requirement that moved shows as one removed
    and one added.
    """
    before, after = _active(old), _active(new)
    result = CatalogDiff(old["standard"]["version"], new["standard"]["version"])
    for rid, requirement in after.items():
        if rid not in before:
            result.changes.append(Change(rid, "added", new=requirement["description"]))
    for rid, requirement in before.items():
        if rid not in after:
            result.changes.append(Change(rid, "removed", old=requirement["description"]))
            continue
        other = after[rid]
        changed = False
        if requirement["description"] != other["description"]:
            result.changes.append(
                Change(rid, "text", requirement["description"], other["description"])
            )
            changed = True
        if requirement["level"] != other["level"]:
            result.changes.append(
                Change(rid, "level", str(requirement["level"]), str(other["level"]))
            )
            changed = True
        result.unchanged += not changed
    return result


def render(result: CatalogDiff, assessed: dict[str, str] | None = None) -> str:
    """Markdown summary. ``assessed`` maps requirement IDs to their status label."""
    lines = [
        f"# OWASP AISVS {result.old_version} to {result.new_version}",
        "",
        "| Change | Requirements |",
        "| --- | ---: |",
    ]
    lines += [f"| {label} | {len(result.of_kind(kind))} |" for kind, label in KINDS.items()]
    lines.append(f"| Unchanged | {result.unchanged} |")

    def mark(rid: str) -> str:
        return f" (your status: {assessed[rid]})" if assessed and rid in assessed else ""

    for kind, label in KINDS.items():
        changes = result.of_kind(kind)
        if not changes:
            continue
        lines += ["", f"## {label}", ""]
        for change in changes:
            if kind == "added":
                lines.append(f"- `{change.id}`: {change.new}")
            elif kind == "removed":
                lines.append(f"- `{change.id}`{mark(change.id)}: {change.old}")
            elif kind == "level":
                lines.append(
                    f"- `{change.id}`{mark(change.id)}: Level {change.old} to Level {change.new}"
                )
            else:
                lines += [
                    f"- `{change.id}`{mark(change.id)}",
                    f"  - Was: {change.old}",
                    f"  - Now: {change.new}",
                ]
    if assessed is not None:
        affected = list(dict.fromkeys(c.id for c in result.changes if c.id in assessed))
        lines += ["", "## Your assessment", ""]
        if affected:
            lines.append(
                f"{len(affected)} requirement(s) you have assessed changed. Review them "
                f"again before you move to AISVS {result.new_version}: "
                + ", ".join(f"`{rid}`" for rid in affected)
            )
        else:
            lines.append("None of the requirements you have assessed changed.")
    return "\n".join(lines) + "\n"
