"""
Skill 01c - pytest, fixtures, mocking, TDD.

What you need to know for interviews:
1. pytest basics: test functions, asserts, parametrize
2. Fixtures: setup/teardown, scope, yield-fixtures
3. Mocking: patch external calls (LLM APIs, DB, network)
4. Why mocking matters in AI/ML: LLM calls are slow, non-deterministic,
   cost money. You mock them in unit tests, run real ones only in
   integration/eval tests.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable


# ------------------------------------------------------------------
# A tiny "LLM client" we'll test — deliberately slow + non-deterministic
# ------------------------------------------------------------------
@dataclass
class LLMClient:
    model: str
    delay: float = 0.05

    def generate(self, prompt: str) -> str:
        time.sleep(self.delay)  # simulates network
        return f"[{self.model}] {prompt[::-1]}"  # reverses prompt (fake "answer")


# ------------------------------------------------------------------
# A function under test that calls the LLM
# ------------------------------------------------------------------
def answer_question(client: LLMClient, question: str) -> str:
    if not question.strip():
        raise ValueError("empty question")
    return client.generate(question)


# ------------------------------------------------------------------
# Retry helper — common pattern: retry flaky LLM calls
# ------------------------------------------------------------------
def retry(fn: Callable[[], str], attempts: int = 3) -> str:
    last: Exception | None = None
    for _ in range(attempts):
        try:
            return fn()
        except Exception as e:
            last = e
    raise RuntimeError(f"all {attempts} attempts failed") from last


# ------------------------------------------------------------------
# Interview questions (Skill 01c)
#
# 1. Why mock an LLM call in a unit test?
#    - It's slow (network), non-deterministic (temperature > 0),
#      costs money, and may not even be reachable in CI. Mocks make
#      the test fast, deterministic, offline, and free.
#    - Real LLM calls belong in *integration* or *eval* tests, not unit
#      tests. That's the split: unit = mock; eval = real + scored.
#
# 2. What's the difference between `MagicMock(spec=...)` and plain
#    `MagicMock()`?
#    - `spec=LLMClient` enforces that the mock only has attributes the
#      real class has, and raises AttributeError on typos
#      (e.g. mock.genrate). Plain MagicMock accepts anything — masks
#      bugs.
#
# 3. What does a yield-fixture give you over a return-fixture?
#    - yield-fixtures have teardown: everything after `yield` runs
#      after each test, even if the test fails. That's where you close
#      DB connections, stop containers, delete temp files, restore
#      patches. return-fixtures have no cleanup hook.
#
# 4. When would you use `patch.object` vs constructing a mock and
#    injecting it?
#    - Prefer injecting a mock (dependency injection): the code under
#      test takes its dependency as an argument, so tests pass a fake.
#      Clearer, no global state.
#    - `patch.object` is for when the dependency is created *inside*
#      the code (e.g. `self.client = OpenAI()`), so you can't inject.
#      Patch replaces it temporarily at the class/module level.
# ------------------------------------------------------------------