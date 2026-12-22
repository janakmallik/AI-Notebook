"""
Skill 01c - pytest, fixtures, mocking, TDD (lesson module).

What you need to know for interviews:
  1. pytest basics: test functions, asserts, parametrize
  2. Fixtures: setup/teardown, scope, yield-fixtures
  3. Mocking: patch external calls (LLM APIs, DB, network)
  4. Why mocking matters in AI/ML: LLM calls are slow, non-deterministic,
     cost money. Mock them in unit tests; run real ones in integration/eval.

Run:  python 11c_pytest_mocking.py
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable


# ---------------------------------------------------------------------------
# A tiny "LLM client" we'll test — deliberately slow + non-deterministic-ish.
# ---------------------------------------------------------------------------


@dataclass
class LLMClient:
    model: str
    delay: float = 0.05  # 50 ms — "network" wait; tests will mock this away

    def generate(self, prompt: str) -> str:
        time.sleep(self.delay)  # slow part (would be an API call)
        return f"[{self.model}] {prompt[::-1]}"  # prompt[::-1] = reversed string


# ---------------------------------------------------------------------------
# Function under test — takes client via DI so tests can pass a mock.
# ---------------------------------------------------------------------------


def answer_question(client: LLMClient, question: str) -> str:
    if not question.strip():
        raise ValueError("empty question")
    return client.generate(question)


# ---------------------------------------------------------------------------
# Retry helper — classic mock target (simulate flaky external calls).
# Callable[[], str] means: a function taking no args, returning a str.
# ---------------------------------------------------------------------------


def retry(fn: Callable[[], str], attempts: int = 3) -> str:
    last: Exception | None = None
    for _ in range(attempts):
        try:
            return fn()
        except Exception as e:
            last = e
    # `from last` chains the original exception as the cause of this RuntimeError.
    raise RuntimeError(f"all {attempts} attempts failed") from last


# ---------------------------------------------------------------------------
# DEMO
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # 1. Real client (slow — 50 ms)
    c = LLMClient(model="demo-model")
    print("real client:", answer_question(c, "hello"))  # sleeps ~50 ms

    # 2. Retry with a scripted flaky function: fail twice, succeed third.
    calls = {"n": 0}

    def flaky() -> str:
        calls["n"] += 1
        if calls["n"] < 3:
            raise ConnectionError("boom")
        return "ok"

    print("retry result:", retry(flaky, attempts=3), "| calls:", calls["n"])

    # 3. Retry when everything fails.
    try:
        retry(lambda: (_ for _ in ()).throw(ConnectionError("nope")), attempts=2)
    except RuntimeError as e:
        print("all-fail:", e)
