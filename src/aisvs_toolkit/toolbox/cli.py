# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Command line for the assessment workbook: ``aisvs-toolbox build | check``."""

from __future__ import annotations

import argparse
import io
import json
import sys
from pathlib import Path

from openpyxl import load_workbook

from aisvs_toolkit.assessment.model import (
    AssessmentError,
    check_against_catalog,
    load_assessment,
    load_questionnaire,
)
from aisvs_toolkit.guidance.model import GuidanceError, load_guidance
from aisvs_toolkit.toolbox.workbook import build_workbook, workbook_bytes

DEFAULT_VERSION = "1.01"
EXAMPLE_FILE = "aisvs-assessment.yml"


def _render(args: argparse.Namespace, assessment_path: Path | None) -> bytes:
    catalog_path = args.root / "catalog" / "json" / f"aisvs-v{args.version}.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    questionnaire = load_questionnaire(args.root / "profiles" / "applicability.yaml")
    assessment = None
    if assessment_path is not None:
        assessment = load_assessment(assessment_path)
        check_against_catalog(assessment, catalog, questionnaire)
    guidance = load_guidance(args.root / "guidance" / f"v{args.version}", catalog)
    return workbook_bytes(build_workbook(catalog, questionnaire, assessment, guidance=guidance))


def _targets(args: argparse.Namespace) -> dict[Path, Path | None]:
    """Workbooks kept in the repository: the blank template and one per example."""
    blank = args.root / "toolbox" / "excel" / f"AISVS-Assessment-Toolbox-v{args.version}.xlsx"
    targets: dict[Path, Path | None] = {blank: None}
    for assessment in sorted((args.root / "examples").glob(f"*/{EXAMPLE_FILE}")):
        targets[assessment.with_name(f"{assessment.parent.name}-assessment.xlsx")] = assessment
    return targets


def _cells(data: bytes) -> dict[str, dict[str, object]]:
    workbook = load_workbook(io.BytesIO(data))
    return {
        ws.title: {
            c.coordinate: c.value for row in ws.iter_rows() for c in row if c.value is not None
        }
        for ws in workbook.worksheets
    }


def cmd_build(args: argparse.Namespace) -> int:
    if args.assessment or args.output:
        if not (args.assessment and args.output):
            print("error: --assessment and --output must be used together", file=sys.stderr)
            return 2
        targets = {args.output: args.assessment}
    else:
        targets = _targets(args)
    for output, assessment in targets.items():
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(_render(args, assessment))
        print(f"Wrote {output}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    stale = []
    for output, assessment in _targets(args).items():
        expected = _cells(_render(args, assessment))
        if not output.is_file() or _cells(output.read_bytes()) != expected:
            stale.append(output)
            print(f"Out of date: {output}", file=sys.stderr)
    if stale:
        print("Run 'aisvs-toolbox build' and commit the result.", file=sys.stderr)
        return 1
    print("Workbooks match the catalogue, questionnaire, guidance and examples.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="aisvs-toolbox", description="Build the AISVS assessment workbook."
    )
    parser.add_argument(
        "--version", default=DEFAULT_VERSION, help="AISVS version (default: %(default)s)"
    )
    parser.add_argument(
        "--root", type=Path, default=Path(), help="repository root (default: current folder)"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build", help="generate the workbooks kept in the repository")
    build.add_argument("--assessment", type=Path, help="fill the workbook from this YAML file")
    build.add_argument("--output", type=Path, help="where to write that workbook")
    build.set_defaults(func=cmd_build)
    sub.add_parser("check", help="fail if the committed workbooks are out of date").set_defaults(
        func=cmd_check
    )

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (AssessmentError, GuidanceError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
