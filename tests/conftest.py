# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

import json
from pathlib import Path

import pytest

from aisvs_toolkit.assessment import load_questionnaire
from aisvs_toolkit.guidance import load_guidance

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "customer-support-assistant" / "aisvs-assessment.yml"


@pytest.fixture(scope="session")
def catalog():
    return json.loads((ROOT / "catalog" / "json" / "aisvs-v1.01.json").read_text("utf-8"))


@pytest.fixture(scope="session")
def questionnaire():
    return load_questionnaire(ROOT / "profiles" / "applicability.yaml")


@pytest.fixture(scope="session")
def guidance(catalog):
    return load_guidance(ROOT / "guidance" / "v1.01", catalog)


def minimal_assessment(**overrides):
    data = {
        "schema_version": "1.0.0",
        "standard": {"id": "OWASP-AISVS", "version": "1.01"},
        "application": {"name": "demo"},
        "target_level": 1,
        "capabilities": {"llm": True},
    }
    data.update(overrides)
    return data
