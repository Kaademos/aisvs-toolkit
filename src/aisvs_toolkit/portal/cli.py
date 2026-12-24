# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Command line for the portal file kept in the repository: ``aisvs-portal build | check``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from aisvs_toolkit.data import DEFAULT_VERSION, DataError
from aisvs_toolkit.portal.build import PortalError, build_portal


def _target(args: argparse.Namespace) -> Path:
    return args.root / "portal" / f"aisvs-portal-v{args.version}.html"


def cmd_build(args: argparse.Namespace) -> int:
    target = _target(args)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(build_portal(args.version, args.root), encoding="utf-8")
    print(f"Wrote {target.relative_to(args.root)}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    target = _target(args)
    expected = build_portal(args.version, args.root)
    if not target.is_file() or target.read_text(encoding="utf-8") != expected:
        print(
            f"{target.relative_to(args.root)} is missing or out of date. "
            "Run: uv run aisvs-portal build",
            file=sys.stderr,
        )
        return 1
    print("The portal matches the catalogue, guidance, questionnaire and portal code.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="aisvs-portal", description="Build the self-service portal HTML file."
    )
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="repository root")
    parser.add_argument("--version", default=DEFAULT_VERSION, help="AISVS version")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build", help="write the portal file").set_defaults(func=cmd_build)
    commands.add_parser("check", help="fail if the portal file is stale").set_defaults(
        func=cmd_check
    )
    args = parser.parse_args(argv)
    args.root = args.root.resolve()
    try:
        return args.func(args)
    except (PortalError, DataError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
