# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Command line for maintaining the catalogue: ``aisvs-catalog fetch | build | check``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from aisvs_toolkit.catalog import upstream
from aisvs_toolkit.catalog.build import build_catalog, outputs
from aisvs_toolkit.catalog.parser import ParseError

DEFAULT_VERSION = "1.01"


def _source_dir(args: argparse.Namespace) -> Path:
    return args.catalog_dir / "sources" / f"v{args.version}"


def cmd_fetch(args: argparse.Namespace) -> int:
    source = upstream.fetch(args.version, _source_dir(args), args.commit)
    print(
        f"Vendored AISVS {args.version} ({source.tag} @ {source.commit}) into {_source_dir(args)}"
    )
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    catalog = build_catalog(args.version, _source_dir(args))
    for path, content in outputs(catalog, args.catalog_dir).items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
        print(f"Wrote {path}")
    reqs = catalog.summary()["requirements"]
    print(f"AISVS {args.version}: {reqs['active']} active requirements, {reqs['removed']} removed")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    catalog = build_catalog(args.version, _source_dir(args))
    stale = [
        path
        for path, content in outputs(catalog, args.catalog_dir).items()
        if not path.is_file() or path.read_text(encoding="utf-8") != content
    ]
    for path in stale:
        print(f"Out of date: {path}", file=sys.stderr)
    if stale:
        print("Run 'aisvs-catalog build' and commit the result.", file=sys.stderr)
        return 1
    print(f"Catalogue for AISVS {args.version} matches the vendored sources.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="aisvs-catalog", description="Maintain the machine-readable AISVS catalogue."
    )
    parser.add_argument(
        "--version", default=DEFAULT_VERSION, help="AISVS version (default: %(default)s)"
    )
    parser.add_argument(
        "--catalog-dir", type=Path, default=Path("catalog"), help="catalogue directory"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    fetch = sub.add_parser("fetch", help="vendor the upstream Markdown for a release tag")
    fetch.add_argument("--commit", help="commit the release tag is expected to point at")
    fetch.set_defaults(func=cmd_fetch)
    sub.add_parser("build", help="generate JSON, YAML and CSV").set_defaults(func=cmd_build)
    sub.add_parser("check", help="fail if the generated files are out of date").set_defaults(
        func=cmd_check
    )

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ParseError, upstream.IntegrityError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
