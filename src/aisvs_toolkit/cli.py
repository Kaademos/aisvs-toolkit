# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""The ``aisvs`` command, for use in an application's own repository and CI.

``aisvs validate`` checks the application profile and assessment.
``aisvs issues`` drafts an issue for each failed or partial requirement.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from aisvs_toolkit import __version__, data
from aisvs_toolkit.assessment.model import AssessmentError, check_against_catalog, load_assessment
from aisvs_toolkit.guidance.model import GuidanceError
from aisvs_toolkit.starter.issues import draft_issues
from aisvs_toolkit.starter.profile import (
    DEFAULT_ASSESSMENT,
    DEFAULT_PROFILE,
    ProfileError,
    load_profile,
)
from aisvs_toolkit.starter.validate import Report, validate


def _percent(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.0%}"


def _print_text(report: Report, strict: bool) -> None:
    for finding in report.findings:
        where = f"{finding.file}: " if finding.file else ""
        print(f"{finding.level.upper():7} {where}{finding.message} [{finding.code}]")
    if report.findings:
        print()
    if report.profile:
        profile = report.profile
        print(
            f"Application: {profile.application['name']} | OWASP AISVS {profile.version} | "
            f"target level {profile.target_level}"
        )
    if report.scorecard:
        overall = report.scorecard.overall
        counts = overall.counts
        print(
            f"In scope: {overall.in_scope} | verified: {counts['verified']} | "
            f"partial: {counts['partial']} | failed: {counts['failed']} | "
            f"not assessed: {counts['not_assessed']} | not applicable: {counts['not_applicable']}"
        )
        print(f"Evidence-backed coverage: {_percent(overall.coverage)} (verified / applicable)")
    verdict = "passed" if report.passed(strict) else "failed"
    print(
        f"Validation {verdict}: {len(report.errors)} error(s), {len(report.warnings)} warning(s)"
        + (" (warnings count as errors)" if strict and report.warnings else "")
    )


def _print_github(report: Report) -> None:
    """GitHub Actions workflow commands, so findings show up as annotations."""
    for finding in report.findings:
        message = f"{finding.message} [{finding.code}]".replace("%", "%25").replace("\n", "%0A")
        location = f" file={finding.file}" if finding.file else ""
        print(f"::{finding.level}{location}::{message}")


def cmd_validate(args: argparse.Namespace) -> int:
    report = validate(
        args.repository,
        args.profile or args.repository / DEFAULT_PROFILE,
        args.assessment,
        today=args.today,
    )
    if args.format == "github":
        _print_github(report)
    _print_text(report, args.strict)
    return 0 if report.passed(args.strict) else 1


def cmd_issues(args: argparse.Namespace) -> int:
    path = args.assessment
    if path is None:
        profile_path = args.profile or args.repository / DEFAULT_PROFILE
        named = load_profile(profile_path).assessment if profile_path.is_file() else None
        path = args.repository / (named or DEFAULT_ASSESSMENT)
    assessment = load_assessment(path)
    catalog = data.load_catalog(assessment.version)
    check_against_catalog(assessment, catalog, data.questionnaire())
    drafts = draft_issues(
        catalog,
        assessment,
        data.guidance(assessment.version),
        include_ticketed=args.include_ticketed,
    )
    args.output_dir.mkdir(parents=True, exist_ok=True)
    index = []
    for draft in drafts:
        body_file = args.output_dir / draft.filename
        body_file.write_text(draft.body, encoding="utf-8", newline="\n")
        index.append(
            {
                "requirement": draft.versioned_id,
                "title": draft.title,
                "labels": list(draft.labels),
                "body_file": body_file.as_posix(),
            }
        )
    index_file = args.output_dir / "issues.json"
    index_file.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {len(drafts)} issue draft(s) and {index_file}")
    if not args.include_ticketed:
        print("Requirements that already have a ticket were skipped.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="aisvs",
        description="Check an application's OWASP AISVS profile and assessment.",
    )
    parser.add_argument("--version", action="version", version=f"aisvs-toolkit {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    def common(command: argparse.ArgumentParser) -> None:
        command.add_argument(
            "--repository",
            type=Path,
            default=Path(),
            help="root of the application repository (default: current folder)",
        )
        command.add_argument("--profile", type=Path, help=f"default: {DEFAULT_PROFILE}")
        command.add_argument(
            "--assessment",
            type=Path,
            help=f"default: the path in the profile, or {DEFAULT_ASSESSMENT}",
        )

    check = sub.add_parser(
        "validate", help="check the profile and assessment for integrity problems"
    )
    common(check)
    check.add_argument("--strict", action="store_true", help="treat warnings as errors")
    check.add_argument(
        "--format",
        choices=("text", "github"),
        default="text",
        help="'github' also prints GitHub Actions annotations",
    )
    check.add_argument(
        "--today",
        type=dt.date.fromisoformat,
        help="date to use for expiry checks, as YYYY-MM-DD (default: today)",
    )
    check.set_defaults(func=cmd_validate)

    issues = sub.add_parser("issues", help="draft an issue for each failed or partial requirement")
    common(issues)
    issues.add_argument(
        "--output-dir", type=Path, default=Path("aisvs-issues"), help="default: %(default)s"
    )
    issues.add_argument(
        "--include-ticketed",
        action="store_true",
        help="also draft issues for requirements that already have a ticket",
    )
    issues.set_defaults(func=cmd_issues)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (
        AssessmentError,
        ProfileError,
        GuidanceError,
        data.DataError,
        FileNotFoundError,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
