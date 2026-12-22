"""
Skill 01b - Typing, Pydantic, Async (self-contained lesson).

Three things you'll see in every AI/ML codebase:
  1. Type hints + typing module   (documentation only — NOT enforced at runtime)
  2. Pydantic models              (runtime-validated — enforced)
  3. async / await                (concurrent I/O — LLM calls, DB, HTTP)

One sentence to remember:
  type hints are NOT enforced at runtime; Pydantic IS.

Run:  python 07b_typing_pydantic.py
"""

from __future__ import annotations

import asyncio
from typing import Literal, Protocol

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# 1. TYPE HINTS — metadata only. Python does NOT check them at runtime.
# ---------------------------------------------------------------------------


def greet(name: str, times: int = 1) -> str:
    return " ".join([f"hi {name}"] * times)


# Passing an int where a str is annotated: mypy complains, Python runs fine.
# greet(123, 2) -> "hi 123 hi 123"


# ---------------------------------------------------------------------------
# 2. PYDANTIC — validates at runtime, raises ValidationError if wrong.
#    BaseModel is like @dataclass but with enforced types + constraints.
# ---------------------------------------------------------------------------


class EvalConfig(BaseModel):
    name: str
    # Literal = "must be exactly one of these strings" (enum-like, enforced)
    metric: Literal["recall", "precision", "faithfulness"]
    # Field(ge=..., le=...) = numeric constraints (>= 0.0 and <= 1.0)
    threshold: float = Field(ge=0.0, le=1.0)
    # default_factory = fresh list per instance (same trap as dataclasses)
    tags: list[str] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        # Raise ValueError -> Pydantic wraps it into ValidationError
        if not v.strip():
            raise ValueError("name must not be empty")
        # Return value REPLACES the field value (validator can transform too)
        return v.strip()


# Valid:   EvalConfig(name="rag-v1", metric="recall", threshold=0.85)   -> ok
# Invalid: EvalConfig(name="rag-v1", metric="accuracy", threshold=0.85) -> ValidationError
# Invalid: EvalConfig(name="rag-v1", metric="recall", threshold=1.5)    -> ValidationError
# Invalid: EvalConfig(name="  ", metric="recall", threshold=0.5)        -> ValidationError


# ---------------------------------------------------------------------------
# 3. ASYNC / AWAIT — concurrency for I/O-bound work.
#    Single thread, cooperative multitasking. NOT parallelism.
#    Does not make CPU-bound work faster.
# ---------------------------------------------------------------------------


async def fake_llm_call(prompt: str, delay: float) -> str:
    # await = pause here, let other coroutines run while we "wait"
    await asyncio.sleep(delay)  # simulates network wait
    return f"answer({prompt})"


async def run_sequential() -> list[str]:
    # Await one at a time. Total time ~= sum of delays (0.1 + 0.1 = 0.2s)
    a = await fake_llm_call("q1", 0.1)
    b = await fake_llm_call("q2", 0.1)
    return [a, b]


async def run_concurrent() -> list[str]:
    # asyncio.gather schedules all coroutines at once; waits are overlapped.
    # Total time ~= max of delays (0.1s). Results come back in input order.
    return await asyncio.gather(
        fake_llm_call("q1", 0.1),
        fake_llm_call("q2", 0.1),
    )


# ---------------------------------------------------------------------------
# 4. PROTOCOL — structural typing ("duck typing, but typed").
#    A static-typing construct; NOT checked at runtime.
# ---------------------------------------------------------------------------


class Retriever(Protocol):
    # Shape/contract only. No inheritance required to satisfy it.
    def search(self, query: str, k: int) -> list[str]: ...


class DummyRetriever:
    # Does NOT inherit from Retriever — but has the matching method.
    # mypy/pyright accept it where a Retriever is expected.
    def search(self, query: str, k: int) -> list[str]:
        return [f"doc{i}" for i in range(k)]


def use_retriever(r: Retriever, q: str) -> list[str]:
    return r.search(q, k=3)


# ---------------------------------------------------------------------------
# DEMO
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("== type hints: not enforced ==")
    print(greet(123, 2))  # runs fine, returns "hi 123 hi 123"

    print("\n== pydantic: valid ==")
    c = EvalConfig(name="rag-v1", metric="recall", threshold=0.85)
    print(c)
    print("tags fresh per instance:", c.tags == [])

    print("\n== pydantic: validation errors ==")
    from pydantic import ValidationError

    for kwargs in [
        dict(name="rag-v1", metric="accuracy", threshold=0.85),
        dict(name="rag-v1", metric="recall", threshold=1.5),
        dict(name="  ", metric="recall", threshold=0.5),
    ]:
        try:
            EvalConfig(**kwargs)
            print("UNEXPECTED: accepted", kwargs)
        except ValidationError as e:
            print("rejected:", list(kwargs.values())[0], "->", e.errors()[0]["msg"])

    print("\n== async: sequential vs concurrent ==")
    import time

    t0 = time.perf_counter()
    asyncio.run(run_sequential())
    t_seq = time.perf_counter() - t0

    t0 = time.perf_counter()
    asyncio.run(run_concurrent())
    t_conc = time.perf_counter() - t0

    print(f"sequential: {t_seq * 1000:.0f} ms")
    print(f"concurrent: {t_conc * 1000:.0f} ms")

    print("\n== protocol: structural typing ==")
    print(use_retriever(DummyRetriever(), "hello"))
