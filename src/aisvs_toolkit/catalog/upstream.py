# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Vendor the pinned upstream AISVS Markdown and verify it has not been altered."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from aisvs_toolkit.catalog.model import Source

UPSTREAM_REPOSITORY = "https://github.com/OWASP/AISVS"
MANIFEST_NAME = "SOURCE.json"
#: Upstream files that contain requirements: the core chapters and Appendix C.
SOURCE_GLOBS = ("0x10-C*.md", "0x92-Appendix-C*.md")
#: Upstream file that carries the copyright notice for the release.
COPYRIGHT_FILE = "0x01-Frontispiece.md"
_COPYRIGHT_RE = re.compile(r"^Copyright (?:&copy;|©) (?P<holder>.+?)\.?$", re.MULTILINE)


class IntegrityError(RuntimeError):
    """Raised when vendored sources do not match their recorded checksums or pin."""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_manifest(source_dir: Path) -> dict:
    manifest_path = source_dir / MANIFEST_NAME
    if not manifest_path.is_file():
        raise IntegrityError(f"{manifest_path} is missing; run 'aisvs-catalog fetch' first")
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def verify_sources(source_dir: Path) -> tuple[Source, list[Path]]:
    """Check every vendored file against the manifest and return them in manifest order."""
    manifest = load_manifest(source_dir)
    expected: dict[str, str] = manifest["files"]
    on_disk = {p.name for p in source_dir.glob("*.md")}
    if on_disk != set(expected):
        raise IntegrityError(
            f"{source_dir}: files differ from manifest "
            f"(unexpected: {sorted(on_disk - set(expected))}, "
            f"missing: {sorted(set(expected) - on_disk)})"
        )
    files = []
    for name, digest in expected.items():
        path = source_dir / name
        if sha256(path) != digest:
            raise IntegrityError(f"{path}: checksum does not match {MANIFEST_NAME}")
        files.append(path)
    source = Source(
        repository=manifest["repository"],
        tag=manifest["tag"],
        commit=manifest["commit"],
        path=manifest["path"],
        copyright=manifest["copyright"],
    )
    return source, files


def _git(*args: str, cwd: Path | None = None) -> str:
    git = shutil.which("git")
    if git is None:
        raise RuntimeError("git is required to fetch the upstream standard")
    result = subprocess.run(  # noqa: S603 - fixed executable, arguments are not shell-parsed
        [git, *args], cwd=cwd, check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def fetch(version: str, source_dir: Path, expected_commit: str | None = None) -> Source:
    """Download the upstream release tag and vendor its requirement files.

    If ``expected_commit`` is given (or a manifest already pins one), the tag must still
    point at that commit. This protects against an upstream tag being moved.
    """
    tag = f"v{version}"
    upstream_path = f"{version}/en"
    if expected_commit is None and (source_dir / MANIFEST_NAME).is_file():
        expected_commit = load_manifest(source_dir)["commit"]

    with tempfile.TemporaryDirectory() as tmp:
        clone = Path(tmp) / "aisvs"
        _git("clone", "--quiet", "--depth", "1", "--branch", tag, UPSTREAM_REPOSITORY, str(clone))
        commit = _git("rev-parse", "HEAD^{commit}", cwd=clone)
        if expected_commit and commit != expected_commit:
            raise IntegrityError(
                f"upstream tag {tag} now points at {commit}, expected {expected_commit}"
            )
        notice = _COPYRIGHT_RE.search(
            (clone / upstream_path / COPYRIGHT_FILE).read_text(encoding="utf-8")
        )
        if notice is None:
            raise IntegrityError(f"no copyright notice found in upstream {COPYRIGHT_FILE}")
        files = sorted(p for glob in SOURCE_GLOBS for p in (clone / upstream_path).glob(glob))
        if not files:
            raise IntegrityError(f"no requirement files found in upstream {upstream_path}")

        source_dir.mkdir(parents=True, exist_ok=True)
        for stale in source_dir.glob("*.md"):
            stale.unlink()
        for path in files:
            shutil.copyfile(path, source_dir / path.name)

    manifest = {
        "repository": UPSTREAM_REPOSITORY,
        "tag": tag,
        "commit": commit,
        "path": upstream_path,
        "license": "CC-BY-SA-4.0",
        "copyright": notice["holder"],
        "files": {p.name: sha256(source_dir / p.name) for p in files},
    }
    (source_dir / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return Source(UPSTREAM_REPOSITORY, tag, commit, upstream_path, notice["holder"])
