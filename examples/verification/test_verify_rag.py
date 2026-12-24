# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""Verification examples for tenant separation (C8.1.1) and real citations (C7.4.2)."""

import pytest
from toy_assistant import FakeModel, VectorStore, answer_with_sources


@pytest.fixture
def store():
    store = VectorStore()
    store.add("acme", "doc-1", "acme refund policy is 30 days", source="acme/refunds.md")
    store.add("globex", "doc-1", "globex refund policy is 7 days", source="globex/refunds.md")
    return store


@pytest.mark.aisvs("C8.1.1")
def test_same_document_id_in_two_tenants_does_not_collide(store):
    # Both tenants used the ID "doc-1". Each still gets its own document back.
    assert [c.text for c in store.search("acme", "refund")] == ["acme refund policy is 30 days"]
    assert [c.text for c in store.search("globex", "refund")] == ["globex refund policy is 7 days"]


@pytest.mark.aisvs("C8.1.1")
def test_search_never_returns_another_tenants_content(store):
    assert store.search("acme", "globex") == []
    assert store.search("unknown-tenant", "refund") == []


@pytest.mark.aisvs("C7.4.2")
def test_sources_come_from_retrieval_even_when_the_model_invents_one(store):
    # The fake model plays a model that makes up a convincing citation.
    model = FakeModel("Refunds take 30 days (source: official-legal-handbook.pdf)")

    result = answer_with_sources(store, model, "acme", "what is the refund policy")

    assert result["sources"] == ["acme/refunds.md"]


@pytest.mark.aisvs("C7.4.2")
def test_no_sources_are_shown_when_nothing_was_retrieved(store):
    model = FakeModel("The moon is 384,400 km away (source: acme/space.md)")

    result = answer_with_sources(store, model, "acme", "distance moon")

    assert result["sources"] == []
