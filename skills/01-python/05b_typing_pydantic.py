"""
Skill 01b - Typing, Pydantic, Async.

Three things you'll see in every AI/ML codebase:
1. Type hints + typing module        (Optional, Literal, Protocol, Generic)
2. Pydantic models                    (runtime-validated, not just hints)
3. async / await                      (concurrent I/O — LLM calls, DB, HTTP)

Key distinction: type hints are NOT enforced at runtime.
Pydantic IS enforced at runtime.
"""

from __future__ import annotations

import asyncio
from typing import Literal, Protocol

from pydantic import BaseModel, Field, field_validator


# ------------------------------------------------------------------
# 1. Type hints — documentation + IDE/type-checker help.
#    Python does NOT check them at runtime.
# ------------------------------------------------------------------
def greet(name: str, times: int = 1) -> str:
    return " ".join([f"hi {name}"] * times)


# Runtime does not enforce:
bad = greet(123, 2)  # type checker complains; Python runs it fine -> "hi 123 hi 123"


# ------------------------------------------------------------------
# 2. Pydantic — validates at runtime, raises if wrong.
#    This is what FastAPI uses for request/response bodies.
# ------------------------------------------------------------------
class EvalConfig(BaseModel):
    name: str
    metric: Literal["recall", "precision", "faithfulness"]  # enum-ish
    threshold: float = Field(ge=0.0, le=1.0)  # constraints
    tags: list[str] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("name must not be empty")
        return v.strip()


# Usage:
#   EvalConfig(name="rag-v1", metric="recall", threshold=0.85)      -> ok
#   EvalConfig(name="rag-v1", metric="accuracy", threshold=0.85)    -> ValidationError
#   EvalConfig(name="rag-v1", metric="recall", threshold=1.5)       -> ValidationError


# ------------------------------------------------------------------
# 3. async / await — concurrency for I/O-bound work.
#    Not parallelism. Doesn't spawn threads. Does NOT make CPU work faster.
# ------------------------------------------------------------------
async def fake_llm_call(prompt: str, delay: float) -> str:
    await asyncio.sleep(delay)  # simulates network wait
    return f"answer({prompt})"


async def run_sequential() -> list[str]:
    """One after the other: total time = sum of delays."""
    a = await fake_llm_call("q1", 0.1)
    b = await fake_llm_call("q2", 0.1)
    return [a, b]


async def run_concurrent() -> list[str]:
    """Overlap the waits: total time = max of delays."""
    return await asyncio.gather(
        fake_llm_call("q1", 0.1),
        fake_llm_call("q2", 0.1),
    )


# ------------------------------------------------------------------
# Protocol — structural subtyping ("duck typing, but typed").
# Useful for "I don't care about the class, just that it has .search()"
# ------------------------------------------------------------------
class Retriever(Protocol):
    def search(self, query: str, k: int) -> list[str]: ...


class DummyRetriever:
    def search(self, query: str, k: int) -> list[str]:
        return [f"doc{i}" for i in range(k)]


def use_retriever(r: Retriever, q: str) -> list[str]:
    return r.search(q, k=3)


# ------------------------------------------------------------------
# Interview questions (Skill 01b)
#
# 1. Type hints vs Pydantic — what does each catch, and when?
#    - Type hints are checked only by static tools (mypy, IDE/Pylance).
#      Python does NOT enforce them at runtime. They're documentation.
#    - Pydantic validates at runtime: wrong type, out-of-range value,
#      bad enum, custom @field_validator rules -> raises ValidationError.
#    - FastAPI needs Pydantic because HTTP request bodies arrive as
#      untrusted JSON at runtime; it uses the Pydantic model to parse +
#      validate + return a 422 on bad input. Plain type hints would let
#      bad data through silently.
#
# 2. asyncio.gather — why is concurrent faster here?
#    - The two fake_llm_call coroutines are I/O-bound: they mostly
#      await asyncio.sleep (a network-like wait). Sequential awaits
#      serialize the waits (0.1 + 0.1 = 0.2s). gather() starts both and
#      overlaps the waiting, so total ~ max(0.1, 0.1) = 0.1s.
#    - What async does NOT speed up: CPU-bound work (math, parsing,
#      model inference on one core). One event loop = one thread, so
#      CPU work still blocks the loop. Use multiprocessing / threads /
#      native code for that.
#
# 3. Protocol — how is it different from inheriting from a base class?
#    - Inheritance is nominal: you must explicitly subclass the base.
#    - Protocol is structural ("duck typing, but typed"): any class
#      that has the right method signatures satisfies it — no
#      subclassing required. Static checkers verify shape.
#    - Reach for Protocol when you define a contract you don't want to
#      force implementers to inherit from (e.g. "anything with
#      .search(query, k)"), especially for third-party or mock objects.
# ------------------------------------------------------------------