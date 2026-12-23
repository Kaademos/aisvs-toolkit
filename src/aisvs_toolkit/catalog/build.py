# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Assemble the catalogue from vendored sources and render it as JSON, YAML and CSV."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

import yaml

from aisvs_toolkit.catalog.model import Catalog
from aisvs_toolkit.catalog.parser import ParseError, parse_chapter
from aisvs_toolkit.catalog.upstream import verify_sources

CSV_COLUMNS = (
    "versioned_id",
    "id",
    "kind",
    "chapter_id",
    "chapter_title",
    "section_id",
    "section_title",
    "level",
    "status",
    "description",
)


def _sort_key(chapter_id: str) -> tuple[int, int | str]:
    # Core chapters (C1..C12) in numeric order, then appendices.
    return (0, int(chapter_id[1:])) if chapter_id[1:].isdigit() else (1, chapter_id)


def build_catalog(version: str, source_dir: Path) -> Catalog:
    source, files = verify_sources(source_dir)
    chapters = [parse_chapter(p.read_text(encoding="utf-8"), p.name) for p in files]
    chapters.sort(key=lambda c: _sort_key(c.id))

    seen: set[str] = set()
    for requirement in (r for c in chapters for r in c.requirements()):
        if requirement.id in seen:
            raise ParseError(f"duplicate requirement id {requirement.id}")
        seen.add(requirement.id)
    return Catalog(version=version, source=source, chapters=tuple(chapters))


def render_json(catalog: Catalog) -> str:
    return json.dumps(catalog.to_dict(), indent=2, ensure_ascii=False) + "\n"


def render_yaml(catalog: Catalog) -> str:
    return yaml.safe_dump(catalog.to_dict(), sort_keys=False, allow_unicode=True, width=100)


def render_csv(catalog: Catalog) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=CSV_COLUMNS, lineterminator="\n")
    writer.writeheader()
    for chapter in catalog.chapters:
        for section in chapter.sections:
            for req in section.requirements:
                writer.writerow(
                    {
                        "versioned_id": f"v{catalog.version}-{req.id}",
                        "id": req.id,
                        "kind": chapter.kind,
                        "chapter_id": chapter.id,
                        "chapter_title": chapter.title,
                        "section_id": section.id,
                        "section_title": section.title,
                        "level": "" if req.level is None else req.level,
                        "status": req.status,
                        "description": req.description,
                    }
                )
    return buffer.getvalue()


def outputs(catalog: Catalog, catalog_dir: Path) -> dict[Path, str]:
    """Map each output file path to its rendered content."""
    name = f"aisvs-v{catalog.version}"
    return {
        catalog_dir / "json" / f"{name}.json": render_json(catalog),
        catalog_dir / "yaml" / f"{name}.yaml": render_yaml(catalog),
        catalog_dir / "csv" / f"{name}.csv": render_csv(catalog),
    }
