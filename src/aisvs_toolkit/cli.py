# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""The ``aisvs`` command, for use in an application's own repository and CI.

==========  ===========================================================
init        create the profile and assessment files
scope       list the requirements to review, most relevant first
show        explain one requirement
assess      record the result for one or more requirements
validate    check the profile and assessment for integrity problems
report      write a Markdown report
export      export the assessment as CSV, JSON or an Excel workbook
issues      draft an issue for each failed or partial requirement
portal      write the browser portal as one HTML file
diff        compare two versions of AISVS
schema      list the file formats, or print the JSON Schema of one
==========  ===========================================================
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from aisvs_toolkit import __version__, data
from aisvs_toolkit.assessment.model import (
    METHODS,
    STATUS_LABELS,
    Assessment,
    AssessmentError,
    check_against_catalog,
    load_assessment,
)
from aisvs_toolkit.assessment.scoring import Scorecard, score
from aisvs_toolkit.diff import diff_catalogs
from aisvs_toolkit.diff import render as render_diff
from aisvs_toolkit.edit import set_results
from aisvs_toolkit.evidence import Evidence, EvidenceError, load_evidence
from aisvs_toolkit.formats import FORMATS
from aisvs_toolkit.guidance.model import GuidanceError
from aisvs_toolkit.guidance.profiles import load_profile as load_architecture
from aisvs_toolkit.guidance.render import requirement_text
from aisvs_toolkit.portal.build import PortalError, build_portal
from aisvs_toolkit.report import markdown_report, rows_csv, rows_json
from aisvs_toolkit.rows import PRIORITIES, Row, build_rows, by_priority
from aisvs_toolkit.scaffold import assessment_text, profile_text
from aisvs_toolkit.starter.issues import draft_issues
from aisvs_toolkit.starter.profile import (
    DEFAULT_ASSESSMENT,
    DEFAULT_PROFILE,
    Profile,
    ProfileError,
    load_profile,
)
from aisvs_toolkit.starter.validate import Report, validate


class UsageError(Exception):
    """A problem with how the command was called."""


def _percent(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.0%}"


def _write(text: str, output: Path | None) -> None:
    if output is None:
        sys.stdout.write(text)
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding="utf-8", newline="\n")
        print(f"Wrote {output}")


# -------------------------------------------------------------------------- context


@dataclass
class Context:
    """The files a command works on, loaded and checked."""

    name: str
    version: str
    target_level: int
    capabilities: dict[str, bool]
    catalog: dict[str, Any]
    profile: Profile | None
    profile_path: Path
    assessment: Assessment | None
    assessment_path: Path
    evidence: Evidence | None = None

    def rows(self) -> list[Row]:
        questionnaire = data.questionnaire()
        folder = data.data_root() / "profiles" / "architectures"
        known = {c.id for c in questionnaire.capabilities}
        architectures = tuple(
            load_architecture(folder / f"{name}.yaml", self.catalog, known)
            for name in (self.profile.architectures if self.profile else ())
            if (folder / f"{name}.yaml").is_file()
        )
        return build_rows(
            self.catalog,
            target_level=self.target_level,
            capabilities=self.capabilities,
            questionnaire=questionnaire,
            assessment=self.assessment,
            architectures=architectures,
            evidence=self.evidence,
        )

    def scorecard(self) -> Scorecard:
        assessment = self.assessment or Assessment(
            self.version, {"name": self.name}, self.target_level, self.capabilities
        )
        return score(self.catalog, assessment)


def _paths(args: argparse.Namespace) -> tuple[Path, Path, Profile | None]:
    profile_path = args.profile or args.repository / DEFAULT_PROFILE
    profile = load_profile(profile_path) if profile_path.is_file() else None
    if profile is None and args.profile:
        raise FileNotFoundError(f"{profile_path}: profile file not found")
    named = profile.assessment if profile else None
    assessment_path = args.assessment or args.repository / (named or DEFAULT_ASSESSMENT)
    return profile_path, assessment_path, profile


def _context(args: argparse.Namespace, *, need_assessment: bool = False) -> Context:
    profile_path, assessment_path, profile = _paths(args)
    assessment = None
    if assessment_path.is_file():
        assessment = load_assessment(assessment_path)
    elif args.assessment or need_assessment:
        raise FileNotFoundError(f"{assessment_path}: assessment file not found")
    source = profile or assessment
    if source is None:
        raise UsageError(
            f"no profile at {profile_path} and no assessment at {assessment_path}. "
            "Run 'aisvs init' to create them."
        )
    catalog = data.load_catalog(source.version)
    if assessment:
        check_against_catalog(assessment, catalog, data.questionnaire())
    evidence_path = getattr(args, "evidence", None)
    return Context(
        name=source.application["name"],
        version=source.version,
        target_level=source.target_level,
        capabilities=source.capabilities,
        catalog=catalog,
        profile=profile,
        profile_path=profile_path,
        assessment=assessment,
        assessment_path=assessment_path,
        evidence=load_evidence(evidence_path) if evidence_path else None,
    )


def _validation(args: argparse.Namespace, context: Context) -> Report:
    if context.profile is None:
        return Report()
    return validate(
        args.repository,
        context.profile_path,
        args.assessment,
        today=args.today,
        evidence_path=getattr(args, "evidence", None),
    )


# ----------------------------------------------------------------------------- init


def _ask(question: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    answer = input(f"{question}{suffix}: ").strip()
    return answer or default


def _ask_yes_no(question: str, default: bool) -> bool:
    answer = _ask(f"{question} (y/n)", "y" if default else "n").lower()
    return answer.startswith("y")


def cmd_init(args: argparse.Namespace) -> int:
    questionnaire = data.questionnaire()
    catalog = data.load_catalog(args.aisvs_version)
    known = [c.id for c in questionnaire.capabilities]
    if unknown := sorted(set(args.capability) - set(known)):
        raise UsageError(f"unknown capabilities: {', '.join(unknown)}. Known: {', '.join(known)}")
    if unknown := sorted(set(args.architecture) - set(data.architecture_ids())):
        raise UsageError(
            f"unknown architecture profiles: {', '.join(unknown)}. "
            f"Known: {', '.join(data.architecture_ids())}"
        )

    profile_path = args.repository / DEFAULT_PROFILE
    assessment_path = args.repository / DEFAULT_ASSESSMENT
    existing = [str(p) for p in (profile_path, assessment_path) if p.exists()]
    if existing and not args.force:
        raise UsageError(f"already exists: {', '.join(existing)}. Use --force to overwrite.")

    capabilities = dict.fromkeys(known, False)
    folder = data.data_root() / "profiles" / "architectures"
    for name in args.architecture:
        preset = load_architecture(folder / f"{name}.yaml", catalog, set(known)).capabilities
        capabilities.update({key: True for key, value in preset.items() if value})
    capabilities.update(dict.fromkeys(args.capability, True))

    name, owner, level = args.name, args.owner, args.level
    interactive = sys.stdin.isatty() and not (name and owner)
    if interactive:
        print("Creating an AISVS profile. Press Enter to accept the value in brackets.")
        name = name or _ask("Application name", args.repository.resolve().name)
        owner = owner or _ask("Owner (person or team accountable)")
        for capability in questionnaire.capabilities:
            capabilities[capability.id] = _ask_yes_no(
                capability.question, capabilities[capability.id]
            )
    if not name or not owner:
        raise UsageError("--name and --owner are required")
    suggested = questionnaire.suggested_level(capabilities)
    if level is None:
        level = int(_ask("Target level (1, 2 or 3)", str(suggested))) if interactive else suggested
    if level not in (1, 2, 3):
        raise UsageError("the target level must be 1, 2 or 3")

    profile_path.parent.mkdir(parents=True, exist_ok=True)
    profile_path.write_text(
        profile_text(
            version=args.aisvs_version,
            name=name,
            owner=owner,
            target_level=level,
            capabilities=capabilities,
            architectures=args.architecture,
            questionnaire=questionnaire,
        ),
        encoding="utf-8",
        newline="\n",
    )
    assessment_path.write_text(
        assessment_text(
            catalog=catalog,
            name=name,
            target_level=level,
            capabilities=capabilities,
            questionnaire=questionnaire,
        ),
        encoding="utf-8",
        newline="\n",
    )
    print(f"Wrote {profile_path}")
    print(f"Wrote {assessment_path}")
    ci = args.ci
    if ci is None and interactive:
        answer = _ask("Add a CI check? (circleci, github or none)", "none").lower()
        if answer not in ("circleci", "github", "none"):
            raise UsageError("the CI check must be circleci, github or none")
        ci = answer
    wanted = list(CI_FILES.get(ci or "none", ()))
    if args.github_templates:
        wanted += GITHUB_TEMPLATES
    _copy_templates(args.repository, wanted)
    if level < suggested:
        print(f"Note: the questionnaire suggests at least level {suggested} for these answers.")
    print("Next: run 'aisvs scope' to see which requirements to review first.")
    return 0


#: Files `aisvs init` can add next to the profile, by path in the repository.
CI_FILES = {
    "circleci": (".circleci/config.yml",),
    "github": (".github/workflows/aisvs.yml",),
    "none": (),
}
GITHUB_TEMPLATES = [
    ".github/pull_request_template.md",
    ".github/ISSUE_TEMPLATE/aisvs-requirement.yml",
]
_STARTER_KIT = "https://github.com/Kaademos/aisvs-toolkit/tree/main/starter-kit"


def _copy_templates(repository: Path, names: list[str]) -> None:
    """Copy starter kit files. A file that already exists is never overwritten."""
    source = data.data_root() / "starter-kit"
    for name in names:
        target = repository / name
        if target.exists():
            print(
                f"Left {target} alone: it already exists. "
                f"Merge in the contents of {_STARTER_KIT}/{name}"
            )
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((source / name).read_bytes())
        print(f"Wrote {target}")


# ---------------------------------------------------------------------------- scope


def cmd_scope(args: argparse.Namespace) -> int:
    context = _context(args)
    rows = by_priority(context.rows())
    if args.level:
        rows = [row for row in rows if row.level <= args.level]
    if args.chapter:
        wanted = {chapter.upper() for chapter in args.chapter}
        rows = [row for row in rows if row.chapter in wanted]
    if args.status:
        rows = [row for row in rows if row.counted_as in args.status]
    if args.format == "csv":
        _write(rows_csv(rows), args.output)
        return 0
    if args.format == "json":
        _write(json.dumps([row.to_dict() for row in rows], indent=2) + "\n", args.output)
        return 0

    explain = {
        "Start here": "sections your architecture profile says to do first",
        "Review": "chapters that apply to an application like yours",
        "Confirm scope": "chapters that may not apply; exclude them only with a justification",
    }
    markdown = args.format == "markdown"
    lines = [
        f"{'# ' if markdown else ''}AISVS scope: {context.name} "
        f"(OWASP AISVS {context.version}, target level {context.target_level})",
        "",
        f"{len(rows)} requirement(s). Status is taken from the assessment.",
    ]
    for priority in PRIORITIES:
        group = [row for row in rows if row.priority == priority]
        if not group:
            continue
        title = f"{priority}: {explain[priority]} ({len(group)})"
        lines += ["", f"## {title}" if markdown else title, ""]
        if markdown:
            lines += ["| Requirement | Level | Status | Text |", "| --- | :---: | --- | --- |"]
            lines += [
                f"| `{row.versioned_id}` | {row.level} | {STATUS_LABELS[row.counted_as]} "
                f"| {row.description.replace('|', chr(92) + '|')} |"
                for row in group
            ]
        else:
            lines += [
                f"  {row.id:<10} L{row.level}  {STATUS_LABELS[row.counted_as]:<14}  "
                f"{row.description}"
                for row in group
            ]
    _write("\n".join(lines) + "\n", args.output)
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    version = args.aisvs_version
    print(requirement_text(data.load_catalog(version), data.guidance(version), args.requirement))
    return 0


# --------------------------------------------------------------------------- assess


def cmd_assess(args: argparse.Namespace) -> int:
    _profile_path, assessment_path, _profile = _paths(args)
    assessment = load_assessment(assessment_path)
    catalog = data.load_catalog(assessment.version)
    changes = {
        field: value
        for field in ("status", "method", "evidence", "owner", "ticket", "review_date", "notes")
        if (value := getattr(args, field)) is not None
    }
    if not changes:
        raise UsageError("nothing to record. Give --status or another field.")
    prefix = f"v{assessment.version}-"
    ids = [rid.removeprefix(prefix) for rid in args.requirement]
    original = assessment_path.read_text(encoding="utf-8")
    set_results(assessment_path, catalog, ids, changes)
    try:  # the edited file must still be a valid assessment
        updated = load_assessment(assessment_path)
        check_against_catalog(updated, catalog, data.questionnaire())
    except AssessmentError:
        assessment_path.write_text(original, encoding="utf-8", newline="\n")
        raise
    in_scope = {
        r["id"]
        for c in catalog["chapters"]
        if updated.chapter_in_scope(c["id"])
        for s in c["sections"]
        for r in s["requirements"]
        if r["status"] == "active" and r["level"] <= updated.target_level
    }
    for rid in ids:
        result = updated.result(rid)
        note = "" if rid in in_scope else " (not in scope at the target level)"
        print(f"{rid}: {STATUS_LABELS[result.status]}{note}")
    print(f"Updated {assessment_path}")
    return 0


# ------------------------------------------------------------------------- validate


def _print_report(report: Report, strict: bool) -> None:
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
    if report.evidence and report.assessment:
        states = [report.evidence.state(rid) for rid in report.evidence.requirements]
        print(
            f"Automated tests: {len(states)} requirement(s) with linked tests | "
            f"passing: {states.count('passing')} | failing: {states.count('failing')}"
        )
    verdict = "passed" if report.passed(strict) else "failed"
    print(
        f"Validation {verdict}: {len(report.errors)} error(s), {len(report.warnings)} warning(s)"
        + (" (warnings count as errors)" if strict and report.warnings else "")
    )


def cmd_validate(args: argparse.Namespace) -> int:
    report = validate(
        args.repository,
        args.profile or args.repository / DEFAULT_PROFILE,
        args.assessment,
        today=args.today,
        evidence_path=args.evidence,
    )
    if args.format == "github":
        # GitHub Actions workflow commands, so findings show up as annotations.
        for finding in report.findings:
            text = f"{finding.message} [{finding.code}]".replace("%", "%25").replace("\n", "%0A")
            location = f" file={finding.file}" if finding.file else ""
            print(f"::{finding.level}{location}::{text}")
    _print_report(report, args.strict)
    return 0 if report.passed(args.strict) else 1


# ------------------------------------------------------------------ report / export


def cmd_report(args: argparse.Namespace) -> int:
    context = _context(args, need_assessment=True)
    text = markdown_report(
        name=context.name,
        version=context.version,
        target_level=context.target_level,
        rows=context.rows(),
        card=context.scorecard(),
        catalog=context.catalog,
        assessment=context.assessment,
        evidence=context.evidence,
        findings=_validation(args, context).findings,
        today=args.today or dt.date.today(),
    )
    _write(text, args.output)
    return 0


def cmd_portal(args: argparse.Namespace) -> int:
    """Write the self-service portal: one HTML file to open in a browser."""
    args.output.write_text(build_portal(args.aisvs_version), encoding="utf-8")
    print(f"Wrote {args.output}. Open it in a browser. It works offline and sends nothing.")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    context = _context(args, need_assessment=True)
    if args.format == "xlsx":
        if args.output is None:
            raise UsageError("--output is required for the xlsx format")
        from aisvs_toolkit.toolbox.workbook import build_workbook, save_workbook

        workbook = build_workbook(
            context.catalog,
            data.questionnaire(),
            context.assessment,
            guidance=data.guidance(context.version),
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        save_workbook(workbook, args.output)
        print(f"Wrote {args.output}")
        return 0
    rows = context.rows()
    if args.format == "csv":
        _write(rows_csv(rows), args.output)
    else:
        _write(
            rows_json(
                rows,
                name=context.name,
                version=context.version,
                target_level=context.target_level,
                card=context.scorecard(),
            ),
            args.output,
        )
    return 0


def cmd_issues(args: argparse.Namespace) -> int:
    context = _context(args, need_assessment=True)
    drafts = draft_issues(
        context.catalog,
        context.assessment,
        data.guidance(context.version),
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


# ----------------------------------------------------------------------------- diff


def _catalog_argument(value: str) -> dict[str, Any]:
    """A supported version such as ``1.01``, or the path of a catalogue JSON file."""
    if value in data.supported_versions():
        return data.load_catalog(value)
    path = Path(value)
    if not path.is_file():
        raise UsageError(
            f"'{value}' is not a supported AISVS version "
            f"({', '.join(data.supported_versions())}) or a catalogue JSON file"
        )
    try:
        catalog = json.loads(path.read_text(encoding="utf-8"))
        _ = catalog["standard"]["version"], catalog["chapters"]
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        raise UsageError(f"{path}: not a catalogue JSON file") from exc
    return catalog


def cmd_diff(args: argparse.Namespace) -> int:
    old, new = _catalog_argument(args.old), _catalog_argument(args.new)
    result = diff_catalogs(old, new)
    assessed = None
    if args.assessment:
        assessment = load_assessment(args.assessment)
        assessed = {
            rid: STATUS_LABELS[item.status]
            for rid, item in assessment.results.items()
            if item.status != "not_assessed"
        }
    if args.format == "json":
        document = {
            "from": result.old_version,
            "to": result.new_version,
            "unchanged": result.unchanged,
            "changes": [
                {"id": c.id, "kind": c.kind, "old": c.old, "new": c.new} for c in result.changes
            ],
            "assessed_and_changed": list(
                dict.fromkeys(c.id for c in result.changes if c.id in (assessed or {}))
            ),
        }
        _write(json.dumps(document, indent=2, ensure_ascii=False) + "\n", args.output)
    else:
        _write(render_diff(result, assessed), args.output)
    return 0


# --------------------------------------------------------------------------- parser


def cmd_schema(args: argparse.Namespace) -> int:
    if args.name is None:
        width = max(len(name) for name in FORMATS)
        lines = [f"{f.name:<{width}}  {f.version}  {f.title}" for f in FORMATS.values()]
        _write("\n".join(lines) + "\n", args.output)
        return 0
    schema = FORMATS[args.name].load_schema()
    _write(json.dumps(schema, indent=2, ensure_ascii=False) + "\n", args.output)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aisvs",
        description="Work with OWASP AISVS in your own repository.",
        epilog="Guide: https://github.com/Kaademos/aisvs-toolkit/blob/main/docs/cli.md",
    )
    parser.add_argument("--version", action="version", version=f"aisvs-toolkit {__version__}")
    sub = parser.add_subparsers(dest="command", required=True, metavar="command")

    def repository(command: argparse.ArgumentParser) -> None:
        command.add_argument(
            "--repository",
            type=Path,
            default=Path(),
            help="root of the application repository (default: current folder)",
        )

    def files(command: argparse.ArgumentParser) -> None:
        repository(command)
        command.add_argument("--profile", type=Path, help=f"default: {DEFAULT_PROFILE}")
        command.add_argument(
            "--assessment",
            type=Path,
            help=f"default: the path in the profile, or {DEFAULT_ASSESSMENT}",
        )

    def evidence(command: argparse.ArgumentParser) -> None:
        command.add_argument(
            "--evidence",
            type=Path,
            metavar="FILE",
            help="automated test results, as written by 'pytest --aisvs-evidence FILE'",
        )
        command.add_argument(
            "--today",
            type=dt.date.fromisoformat,
            metavar="YYYY-MM-DD",
            help="date to use for expiry checks (default: today)",
        )

    def output(command: argparse.ArgumentParser) -> None:
        command.add_argument("--output", type=Path, help="write to this file (default: screen)")

    init = sub.add_parser("init", help="create the profile and assessment files")
    repository(init)
    init.add_argument("--name", help="application name")
    init.add_argument("--owner", help="person or team accountable for the application")
    init.add_argument("--level", type=int, choices=(1, 2, 3), help="target level")
    init.add_argument(
        "--architecture",
        action="append",
        default=[],
        metavar="NAME",
        help="architecture profile to start from: llm-application, rag, agentic or mcp. "
        "May be repeated",
    )
    init.add_argument(
        "--capability",
        action="append",
        default=[],
        metavar="ID",
        help="capability the application has, for example sensitive_data. May be repeated",
    )
    init.add_argument("--aisvs-version", default=data.DEFAULT_VERSION, help="default: %(default)s")
    init.add_argument(
        "--force", action="store_true", help="overwrite an existing profile and assessment"
    )
    init.add_argument(
        "--ci",
        choices=tuple(CI_FILES),
        help="also add a CI check that runs 'aisvs validate'. An existing CI file is kept",
    )
    init.add_argument(
        "--github-templates",
        action="store_true",
        help="also add a pull request checklist and an issue form for GitHub",
    )
    init.set_defaults(func=cmd_init)

    scope = sub.add_parser("scope", help="list the requirements to review, most relevant first")
    files(scope)
    scope.add_argument("--level", type=int, choices=(1, 2, 3), help="only up to this level")
    scope.add_argument("--chapter", action="append", metavar="ID", help="only this chapter")
    scope.add_argument(
        "--status", action="append", choices=tuple(STATUS_LABELS), help="only this status"
    )
    scope.add_argument("--format", choices=("text", "markdown", "csv", "json"), default="text")
    output(scope)
    scope.set_defaults(func=cmd_scope)

    show = sub.add_parser("show", help="explain one requirement")
    show.add_argument("requirement", help="requirement ID, for example C9.1.1")
    show.add_argument("--aisvs-version", default=data.DEFAULT_VERSION, help="default: %(default)s")
    show.set_defaults(func=cmd_show)

    assess = sub.add_parser("assess", help="record the result for one or more requirements")
    assess.add_argument("requirement", nargs="+", help="requirement ID, for example C2.1.4")
    files(assess)
    assess.add_argument("--status", choices=tuple(STATUS_LABELS))
    assess.add_argument("--method", choices=METHODS)
    assess.add_argument("--evidence", help="link or reference. Needed for 'verified'")
    assess.add_argument("--owner")
    assess.add_argument("--ticket")
    assess.add_argument("--review-date", metavar="YYYY-MM-DD")
    assess.add_argument("--notes", help="needed for 'not_applicable'")
    assess.set_defaults(func=cmd_assess)

    check = sub.add_parser(
        "validate", help="check the profile and assessment for integrity problems"
    )
    files(check)
    evidence(check)
    check.add_argument("--strict", action="store_true", help="treat warnings as errors")
    check.add_argument(
        "--format",
        choices=("text", "github"),
        default="text",
        help="'github' also prints GitHub Actions annotations",
    )
    check.set_defaults(func=cmd_validate)

    report = sub.add_parser("report", help="write a Markdown report")
    files(report)
    evidence(report)
    output(report)
    report.set_defaults(func=cmd_report)

    export = sub.add_parser("export", help="export the assessment as CSV, JSON or Excel")
    files(export)
    export.add_argument(
        "--evidence", type=Path, metavar="FILE", help="include automated test results"
    )
    export.add_argument("--format", choices=("csv", "json", "xlsx"), default="csv")
    output(export)
    export.set_defaults(func=cmd_export)

    portal = sub.add_parser("portal", help="write the browser portal as one HTML file")
    portal.add_argument(
        "--aisvs-version", default=data.DEFAULT_VERSION, help="default: %(default)s"
    )
    portal.add_argument(
        "--output", type=Path, default=Path("aisvs-portal.html"), help="default: %(default)s"
    )
    portal.set_defaults(func=cmd_portal)

    issues = sub.add_parser("issues", help="draft an issue for each failed or partial requirement")
    files(issues)
    issues.add_argument(
        "--output-dir", type=Path, default=Path("aisvs-issues"), help="default: %(default)s"
    )
    issues.add_argument(
        "--include-ticketed",
        action="store_true",
        help="also draft issues for requirements that already have a ticket",
    )
    issues.set_defaults(func=cmd_issues)

    diff = sub.add_parser("diff", help="compare two versions of AISVS")
    diff.add_argument("old", help="AISVS version, or a catalogue JSON file")
    diff.add_argument("new", help="AISVS version, or a catalogue JSON file")
    diff.add_argument("--assessment", type=Path, help="mark requirements you have assessed")
    diff.add_argument("--format", choices=("markdown", "json"), default="markdown")
    output(diff)
    diff.set_defaults(func=cmd_diff)

    schema = sub.add_parser("schema", help="list the file formats, or print the JSON Schema of one")
    schema.add_argument("name", nargs="?", choices=tuple(FORMATS), help="format to print")
    output(schema)
    schema.set_defaults(func=cmd_schema)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (
        UsageError,
        PortalError,
        AssessmentError,
        ProfileError,
        GuidanceError,
        EvidenceError,
        data.DataError,
        FileNotFoundError,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except BrokenPipeError:  # output was piped to a command that stopped reading
        sys.stderr.close()
        return 0


if __name__ == "__main__":
    sys.exit(main())
