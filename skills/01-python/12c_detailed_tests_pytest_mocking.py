"""
Skill 01c - Tests + fixtures + mocking for 11c_pytest_mocking.

Covers:
  - @pytest.fixture (yield-fixture: setup before yield, teardown after)
  - pytest.raises(Exc, match=...)   (replace manual try/except + assert False)
  - @pytest.mark.parametrize        (one test body, many cases)
  - MagicMock(spec=...)             (fake a dependency, assert calls)
  - patch.object(...)               (temporarily replace a method on the class)
  - closure counter via dict        (count calls inside a nested fake)

Run:  pytest 12c_tests_pytest_mocking.py -v
      or  python 12c_tests_pytest_mocking.py   (manual runner below)
"""

from __future__ import annotations

import sys
from importlib import import_module
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Make sibling module importable regardless of cwd. Filename starts with a
# digit, so `import 11c_...` is a syntax error -> use import_module.
sys.path.insert(0, str(Path(__file__).parent))
mod = import_module("11c_pytest_mocking")

LLMClient = mod.LLMClient
answer_question = mod.answer_question
retry = mod.retry


# ---------------------------------------------------------------------------
# 1. FIXTURE — reusable, auto-cleaned object injected by pytest
# ---------------------------------------------------------------------------


@pytest.fixture
def client():
    # setup
    c = LLMClient(model="test-model", delay=0.0)  # 0.0 = no sleep in tests
    yield c
    # teardown (runs after the test, even on failure) — would close DB/HTTP here


def test_answer_question_happy_path(client):
    assert answer_question(client, "abc") == "[test-model] cba"


def test_answer_question_empty_raises(client):
    with pytest.raises(ValueError, match="empty"):
        answer_question(client, "   ")


# ---------------------------------------------------------------------------
# 2. PARAMETRIZE — one test, many cases (each reported separately)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "input_text,expected",
    [
        ("a", "[test-model] a"),
        ("ab", "[test-model] ba"),
        ("xyz", "[test-model] zyx"),
    ],
)
def test_answer_question_parametrized(client, input_text, expected):
    assert answer_question(client, input_text) == expected


# ---------------------------------------------------------------------------
# 3. MOCKING — remove the slow/flaky dependency
# ---------------------------------------------------------------------------


def test_answer_question_uses_mock_no_network():
    # MagicMock(spec=LLMClient) -> fake object shaped like LLMClient.
    # spec= prevents typos (unknown attrs raise AttributeError).
    fake_client = MagicMock(spec=LLMClient)
    fake_client.generate.return_value = "MOCKED"

    assert answer_question(fake_client, "hello") == "MOCKED"
    # behavioral assertion: was the dependency called correctly?
    fake_client.generate.assert_called_once_with("hello")


def test_answer_question_with_patch():
    # patch.object temporarily replaces LLMClient.generate for the with-block.
    # Restored automatically on exit (even on exception).
    with patch.object(LLMClient, "generate", return_value="PATCHED"):
        c = LLMClient(model="m", delay=0.0)
        assert answer_question(c, "hi") == "PATCHED"


# ---------------------------------------------------------------------------
# 4. TESTING RETRY — scripted fakes, then mock-style call-count assertions
# ---------------------------------------------------------------------------


def test_retry_succeeds_on_third_attempt():
    calls = {"n": 0}  # dict-as-counter (closure mutation without nonlocal)

    def flaky() -> str:
        calls["n"] += 1
        if calls["n"] < 3:
            raise ConnectionError("boom")
        return "ok"

    assert retry(flaky, attempts=3) == "ok"
    assert calls["n"] == 3  # behavioral check: called exactly 3 times


def test_retry_raises_when_all_attempts_fail():
    def always_fail() -> str:
        raise ConnectionError("nope")

    # RuntimeError is what retry raises (chained from the last ConnectionError).
    with pytest.raises(RuntimeError, match="all 3 attempts failed"):
        retry(always_fail, attempts=3)


# ---------------------------------------------------------------------------
# Manual runner (so `python 12c_tests_pytest_mocking.py` works without pytest)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print(f"PASS {t.__name__}")
    print(f"\n{len(tests)} passed")
