# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Command line for the developer guidance: ``aisvs-guidance build | check | show``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from aisvs_toolkit.assessment.model import AssessmentError, load_questionnaire
from aisvs_toolkit.guidance.model import GuidanceError, load_guidance, load_reviews
from aisvs_toolkit.guidance.profiles import load_profiles
from aisvs_toolkit.guidance.render import (
    chapter_page,
    guidance_json,
    index_page,
    profile_page,
    requirement_text,
)

DEFAULT_VERSION = "1.01"


def _catalog(args: argparse.Namespace) -> dict:
    path = args.root / "catalog" / "json" / f"aisvs-v{args.version}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _outputs(args: argparse.Namespace) -> dict[Path, str]:
    """Every generated file and the content it should have."""
    catalog = _catalog(args)
    guidance_dir = args.root / "guidance" / f"v{args.version}"
    guidance = load_guidance(guidance_dir, catalog)
    reviews = load_reviews(guidance_dir)
    outputs = {
        guidance_dir / "README.md": index_page(catalog, guidance, reviews),
        guidance_dir / "guidance.json": guidance_json(catalog, guidance, reviews),
    }
    for chapter in catalog["chapters"]:
        outputs[guidance_dir / f"{chapter['id']}.md"] = chapter_page(
            chapter, guidance, args.version, reviews.get(chapter["id"])
        )

    questionnaire = load_questionnaire(args.root / "profiles" / "applicability.yaml")
    questions = {c.id: c.question for c in questionnaire.capabilities}
    profiles_dir = args.root / "profiles" / "architectures"
    for profile in load_profiles(profiles_dir, catalog, set(questions)):
        outputs[profiles_dir / f"{profile.id}.md"] = profile_page(profile, catalog, questions)
    return outputs


def cmd_build(args: argparse.Namespace) -> int:
    for path, content in _outputs(args).items():
        path.write_text(content, encoding="utf-8", newline="\n")
        print(f"Wrote {path}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    stale = [
        path
        for path, content in _outputs(args).items()
        if not path.is_file() or path.read_text(encoding="utf-8") != content
    ]
    for path in stale:
        print(f"Out of date: {path}", file=sys.stderr)
    if stale:
        print("Run 'aisvs-guidance build' and commit the result.", file=sys.stderr)
        return 1
    print("Guidance covers every active requirement and the generated pages are up to date.")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    catalog = _catalog(args)
    guidance = load_guidance(args.root / "guidance" / f"v{args.version}", catalog)
    print(requirement_text(catalog, guidance, args.requirement))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="aisvs-guidance", description="Build and read the AISVS developer guidance."
    )
    parser.add_argument(
        "--version", default=DEFAULT_VERSION, help="AISVS version (default: %(default)s)"
    )
    parser.add_argument(
        "--root", type=Path, default=Path(), help="repository root (default: current folder)"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build", help="generate the guidance and profile pages").set_defaults(
        func=cmd_build
    )
    sub.add_parser(
        "check", help="fail if guidance is incomplete or generated pages are out of date"
    ).set_defaults(func=cmd_check)
    show = sub.add_parser("show", help="print the guidance for one requirement")
    show.add_argument("requirement", help="requirement ID, for example C9.1.1")
    show.set_defaults(func=cmd_show)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (GuidanceError, AssessmentError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
