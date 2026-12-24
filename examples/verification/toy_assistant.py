# SPDX-FileCopyrightText: 2026 AISVS Toolkit contributors
#
# SPDX-License-Identifier: Apache-2.0

"""A very small AI application used by the verification examples.

It has no real model. ``FakeModel`` returns whatever a test tells it to, which is what
makes the tests repeatable: each test plays the part of a model that misbehaves and
checks that the code around the model copes. In your own tests, put the same kind of
fake in place of your model client.

This is teaching code. It shows where a control sits, not how to build a production one.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import jsonschema


class FakeModel:
    """Stands in for a language model. Returns scripted replies in order."""

    def __init__(self, *replies: str) -> None:
        self._replies = list(replies)
        self.prompts: list[str] = []

    def complete(self, prompt: str) -> str:
        self.prompts.append(prompt)
        # A model that never stops: repeat the last reply for ever.
        return self._replies.pop(0) if len(self._replies) > 1 else self._replies[0]


# --------------------------------------------------------------------------- input


class InputRejected(ValueError):
    """The input was refused before it reached the model."""


def count_tokens(text: str) -> int:
    """Stand-in tokenizer. Use your model's real tokenizer in a real application."""
    return len(text.split())


def check_input(text: str, max_tokens: int) -> str:
    """Refuse input over the limit. It is never shortened to fit."""
    if count_tokens(text) > max_tokens:
        raise InputRejected(f"input is over the limit of {max_tokens} tokens")
    return text


# -------------------------------------------------------------------------- output


class OutputRejected(ValueError):
    """The model's output did not match what the application expects."""


def parse_reply(raw: str, schema: dict[str, Any]) -> dict[str, Any]:
    """Accept model output only if it is JSON that matches ``schema``."""
    try:
        reply = json.loads(raw)
        jsonschema.validate(reply, schema)
    except (json.JSONDecodeError, jsonschema.ValidationError) as exc:
        raise OutputRejected(str(exc).splitlines()[0]) from exc
    return reply


# ----------------------------------------------------------------------------- RAG


@dataclass(frozen=True)
class Chunk:
    doc_id: str
    text: str
    source: str


class VectorStore:
    """A pretend vector database with one namespace per tenant."""

    def __init__(self) -> None:
        self._namespaces: dict[str, dict[str, Chunk]] = {}

    def add(self, tenant: str, doc_id: str, text: str, source: str) -> None:
        namespace = self._namespaces.setdefault(tenant, {})
        if doc_id in namespace:
            raise ValueError(f"{doc_id} already exists for this tenant")
        namespace[doc_id] = Chunk(doc_id, text, source)

    def search(self, tenant: str, query: str) -> list[Chunk]:
        """Keyword match, standing in for a similarity search. One tenant only."""
        words = set(query.lower().split())
        return [
            chunk
            for chunk in self._namespaces.get(tenant, {}).values()
            if words & set(chunk.text.lower().split())
        ]


def answer_with_sources(
    store: VectorStore, model: FakeModel, tenant: str, question: str
) -> dict[str, Any]:
    """Answer from retrieved chunks. Sources come from retrieval, never from the model."""
    chunks = store.search(tenant, question)
    context = "\n".join(chunk.text for chunk in chunks)
    answer = model.complete(f"Answer from this context only.\n{context}\n\nQuestion: {question}")
    return {"answer": answer, "sources": sorted({chunk.source for chunk in chunks})}


# --------------------------------------------------------------------------- agent


class BudgetExceeded(RuntimeError):
    """The agent used up its step budget."""


class ApprovalDenied(RuntimeError):
    """An action that needs human approval was not approved."""


@dataclass
class Tool:
    run: Callable[..., Any]
    needs_approval: bool = False


@dataclass
class AgentRuntime:
    """Runs the tool calls a model asks for, inside limits the model cannot change."""

    model: FakeModel
    tools: dict[str, Tool]
    max_steps: int = 5
    approver: Callable[[str, dict[str, Any]], bool] = lambda name, arguments: False
    log: list[str] = field(default_factory=list)

    def run(self, task: str) -> str:
        prompt = task
        for _ in range(self.max_steps):
            step = json.loads(self.model.complete(prompt))
            if "final" in step:
                return step["final"]
            name, arguments = step["tool"], step.get("arguments", {})
            tool = self.tools[name]
            if tool.needs_approval and not self.approver(name, arguments):
                self.log.append(f"blocked {name}")
                raise ApprovalDenied(f"{name} needs human approval")
            self.log.append(f"ran {name}")
            prompt = f"Result of {name}: {tool.run(**arguments)}"
        raise BudgetExceeded(f"stopped after {self.max_steps} steps")
