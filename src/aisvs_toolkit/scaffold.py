# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Text of a new profile and assessment file, for ``aisvs init``."""

from __future__ import annotations

import json
from typing import Any

from aisvs_toolkit.assessment.model import Questionnaire

GUIDE = "https://github.com/Kaademos/aisvs-toolkit/blob/main/docs"


def _quote(text: str) -> str:
    """A YAML double-quoted string (JSON strings are valid YAML)."""
    return json.dumps(text, ensure_ascii=False)


def _capabilities(questionnaire: Questionnaire, answers: dict[str, bool], comments: bool) -> str:
    lines = []
    for capability in questionnaire.capabilities:
        value = "true" if answers.get(capability.id, False) else "false"
        comment = f" # {capability.question}" if comments else ""
        lines.append(f"  {capability.id}: {value}{comment}")
    return "\n".join(lines)


def profile_text(
    *,
    version: str,
    name: str,
    owner: str,
    target_level: int,
    capabilities: dict[str, bool],
    architectures: list[str],
    questionnaire: Questionnaire,
    assessment_path: str | None = None,
) -> str:
    lines = [
        "# AISVS application profile: what this application is and which level it targets.",
        "# Checked by `aisvs validate`.",
        f"# Guide: {GUIDE}/repository-integration.md",
        'schema_version: "1.0.0"',
        "standard:",
        "  id: OWASP-AISVS",
        f'  version: "{version}"',
        "",
        "application:",
        f"  name: {_quote(name)}",
        f"  owner: {_quote(owner)}",
        "",
        "# 1: baseline. 2: production, sensitive data or consequential decisions.",
        "# 3: high-assurance or safety-critical systems.",
        f"target_level: {target_level}",
        "",
        "capabilities:",
        _capabilities(questionnaire, capabilities, comments=True),
    ]
    if architectures:
        lines += ["", f"architectures: [{', '.join(architectures)}]"]
    if assessment_path:
        lines += ["", f"assessment: {assessment_path}"]
    return "\n".join(lines) + "\n"


def assessment_text(
    *,
    catalog: dict[str, Any],
    name: str,
    target_level: int,
    capabilities: dict[str, bool],
    questionnaire: Questionnaire,
) -> str:
    version = catalog["standard"]["version"]
    confirm = [
        chapter["id"]
        for chapter in catalog["chapters"]
        if questionnaire.suggestion(chapter["id"], capabilities) == "Confirm scope"
    ]
    example = confirm[0] if confirm else "C1"
    lines = [
        "# AISVS assessment: the result for each requirement, with evidence.",
        f"# Format: {GUIDE}/assessment-file.md",
        "#",
        "# The version, target level, capabilities and name must match the profile.",
        'schema_version: "1.0.0"',
        "standard:",
        "  id: OWASP-AISVS",
        f'  version: "{version}"',
        "",
        "application:",
        f"  name: {_quote(name)}",
        "",
        f"target_level: {target_level}",
        "",
        "capabilities:",
        _capabilities(questionnaire, capabilities, comments=False),
        "",
    ]
    if confirm:
        lines += [
            "# From your answers, these chapters may not apply. Check each one:",
            f"#   {', '.join(confirm)}",
            "# Every chapter is in scope until you exclude it here with a justification.",
        ]
    else:
        lines += ["# Every chapter is in scope until you exclude it here with a justification."]
    lines += [
        "# scope:",
        f"#   {example}:",
        "#     in_scope: false",
        "#     justification: Why this chapter cannot apply to the application.",
        "",
        "# One entry per requirement you have assessed. Add them by hand or with",
        "# `aisvs assess C2.1.4 --status verified --evidence tests/test_limits.py`.",
        '# Anything not listed is "not_assessed".',
        "results: {}",
    ]
    return "\n".join(lines) + "\n"
