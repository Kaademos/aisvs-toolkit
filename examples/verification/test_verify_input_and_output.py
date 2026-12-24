# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Verification examples for input limits (C2.1.4) and output validation (C7.1.1)."""

import pytest
from toy_assistant import FakeModel, InputRejected, OutputRejected, check_input, parse_reply

TICKET_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["category", "urgent"],
    "properties": {
        "category": {"enum": ["billing", "technical", "other"]},
        "urgent": {"type": "boolean"},
    },
}


@pytest.mark.aisvs("C2.1.4")
def test_input_over_the_token_limit_is_rejected_not_truncated():
    model = FakeModel("ok")
    too_long = "word " * 101

    with pytest.raises(InputRejected):
        model.complete(check_input(too_long, max_tokens=100))

    # The requirement asks for rejection. Nothing, not even a shortened copy, was sent.
    assert model.prompts == []


@pytest.mark.aisvs("C2.1.4")
def test_input_at_the_token_limit_is_accepted():
    assert check_input("word " * 100, max_tokens=100)


@pytest.mark.aisvs("C7.1.1")
@pytest.mark.parametrize(
    "bad_output",
    [
        "Sure! Here is the JSON you asked for: {...}",  # not JSON at all
        '{"category": "billing"}',  # a required field is missing
        '{"category": "refund-everything", "urgent": true}',  # value outside the allowed set
        '{"category": "billing", "urgent": true, "run": "rm -rf /"}',  # unexpected extra field
    ],
)
def test_model_output_that_does_not_match_the_schema_is_rejected(bad_output):
    model = FakeModel(bad_output)

    with pytest.raises(OutputRejected):
        parse_reply(model.complete("Classify this ticket"), TICKET_SCHEMA)


@pytest.mark.aisvs("C7.1.1")
def test_model_output_that_matches_the_schema_is_accepted():
    model = FakeModel('{"category": "technical", "urgent": false}')

    reply = parse_reply(model.complete("Classify this ticket"), TICKET_SCHEMA)

    assert reply == {"category": "technical", "urgent": False}
