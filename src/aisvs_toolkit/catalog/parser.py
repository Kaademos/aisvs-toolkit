# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Parse one upstream AISVS chapter (or Appendix C) Markdown file.

The parser is deliberately strict: anything that looks like a requirement row but does
not match the expected shape raises :class:`ParseError`, so an upstream format change
fails the build instead of silently dropping requirements.
"""

from __future__ import annotations

import re

from aisvs_toolkit.catalog.model import Chapter, Requirement, Section

_CHAPTER_RE = re.compile(r"^# C(?P<num>\d+) (?P<title>.+)$")
_APPENDIX_RE = re.compile(r"^# Appendix (?P<letter>[A-Z]): (?P<title>.+)$")
_ROW_RE = re.compile(
    r"^\|\s*\*\*(?P<id>(?:A[A-Z]\.)?\d+(?:\.\d+)+)\*\*\s*\|\s*(?P<text>.+?)\s*\|\s*(?P<level>[123]?)\s*\|$"
)
_VERIFY_RE = re.compile(r"^\*\*Verify that\*\*")
_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_REMOVED_TEXT = "Requirement removed."
_OBJECTIVE_HEADINGS = {"## Control Objective", "## Objective"}


class ParseError(ValueError):
    """Raised when an upstream file does not match the expected AISVS layout."""


def _paragraphs(lines: list[str]) -> str:
    """Join prose lines into paragraphs, ignoring rules, tables and blank runs."""
    paragraphs: list[str] = []
    current: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") or stripped.startswith("**Mappings"):
            break
        if not stripped or stripped == "---":
            if current:
                paragraphs.append(" ".join(current))
                current = []
            continue
        current.append(stripped)
    if current:
        paragraphs.append(" ".join(current))
    return "\n\n".join(paragraphs)


def _parse_row(line: str, section_id: str, source_file: str, lineno: int) -> Requirement:
    match = _ROW_RE.match(line.strip())
    if not match:
        raise ParseError(f"{source_file}:{lineno}: unrecognised requirement row: {line!r}")
    raw_id, text, level = match["id"], match["text"], match["level"]
    req_id = raw_id if raw_id[0].isalpha() else f"C{raw_id}"
    if not req_id.startswith(section_id + "."):
        raise ParseError(f"{source_file}:{lineno}: {req_id} is not inside section {section_id}")

    if text == _REMOVED_TEXT:
        if level:
            raise ParseError(f"{source_file}:{lineno}: removed requirement {req_id} has a level")
        return Requirement(id=req_id, description=text, level=None, status="removed")

    if not _VERIFY_RE.match(text):
        raise ParseError(f"{source_file}:{lineno}: {req_id} does not start with 'Verify that'")
    if not level:
        raise ParseError(f"{source_file}:{lineno}: {req_id} has no level")
    description = _VERIFY_RE.sub("Verify that", text, count=1)
    return Requirement(id=req_id, description=description, level=int(level), status="active")


def parse_chapter(markdown: str, source_file: str) -> Chapter:
    """Parse the Markdown of one chapter or appendix into a :class:`Chapter`."""
    lines = _COMMENT_RE.sub("", markdown).splitlines()

    chapter_id = kind = title = None
    for line in lines:
        if m := _CHAPTER_RE.match(line):
            chapter_id, kind, title = f"C{m['num']}", "chapter", m["title"].strip()
            break
        if m := _APPENDIX_RE.match(line):
            chapter_id, kind, title = f"A{m['letter']}", "appendix", m["title"].strip()
            break
    if chapter_id is None:
        raise ParseError(f"{source_file}: no chapter or appendix heading found")

    section_re = re.compile(rf"^## (?P<id>{re.escape(chapter_id)}\.\d+) (?P<title>.+)$")

    # Split the file into blocks, one per level-2 heading.
    blocks: list[tuple[str, int, list[str]]] = []
    for lineno, line in enumerate(lines, start=1):
        if line.startswith("## "):
            blocks.append((line.strip(), lineno, []))
        elif blocks:
            blocks[-1][2].append(line)

    objective = ""
    sections: list[Section] = []
    for heading, start, body in blocks:
        if heading in _OBJECTIVE_HEADINGS:
            objective = _paragraphs(body)
            continue
        m = section_re.match(heading)
        if not m:
            if any(line.lstrip().startswith("| **") for line in body):
                raise ParseError(
                    f"{source_file}:{start}: requirement rows under unexpected heading {heading!r}"
                )
            continue
        requirements = [
            _parse_row(line, m["id"], source_file, start + offset)
            for offset, line in enumerate(body, start=1)
            if line.lstrip().startswith("| **")
        ]
        if not requirements:
            raise ParseError(f"{source_file}:{start}: section {m['id']} has no requirements")
        sections.append(
            Section(
                id=m["id"],
                title=m["title"].strip(),
                description=_paragraphs(body),
                requirements=tuple(requirements),
            )
        )

    if not objective:
        raise ParseError(f"{source_file}: no objective found")
    if not sections:
        raise ParseError(f"{source_file}: no requirement sections found")
    return Chapter(
        id=chapter_id,
        kind=kind,
        title=title,
        objective=objective,
        source_file=source_file,
        sections=tuple(sections),
    )
