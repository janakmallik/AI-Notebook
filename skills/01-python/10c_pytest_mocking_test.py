import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from importlib import import_module

mod = import_module("09c_pytest_mocking")

LLMClient = mod.LLMClient
answer_question = mod.answer_question
retry = mod.retry


# ------------------------------------------------------------------
# 1. Fixture: a reusable, auto-cleaned object
# ------------------------------------------------------------------
@pytest.fixture
def client():
    # setup
    c = LLMClient(model="test-model", delay=0.0)
    yield c
    # teardown (nothing to clean here — but this is where you'd close DB/HTTP)
    # print("teardown")


def test_answer_question_happy_path(client):
    out = answer_question(client, "abc")
    assert out == "[test-model] cba"


def test_answer_question_empty_raises(client):
    with pytest.raises(ValueError, match="empty"):
        answer_question(client, "   ")


# ------------------------------------------------------------------
# 2. Parametrize: one test, many cases
# ------------------------------------------------------------------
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


# ------------------------------------------------------------------
# 3. Mocking: replace the slow/flaky LLM call with a fake
# ------------------------------------------------------------------
def test_answer_question_uses_mock_no_network():
    # MagicMock replaces client.generate — no sleep, deterministic
    fake_client = MagicMock(spec=LLMClient)
    fake_client.generate.return_value = "MOCKED"
    assert answer_question(fake_client, "hello") == "MOCKED"
    fake_client.generate.assert_called_once_with("hello")


def test_answer_question_with_patch():
    # patch.object replaces the method on the class temporarily
    with patch.object(LLMClient, "generate", return_value="PATCHED"):
        c = LLMClient(model="m", delay=0.0)
        assert answer_question(c, "hi") == "PATCHED"


# ------------------------------------------------------------------
# 4. Testing retry: mock a function that fails twice, succeeds third
# ------------------------------------------------------------------
def test_retry_succeeds_on_third_attempt():
    calls = {"n": 0}

    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise ConnectionError("boom")
        return "ok"

    assert retry(flaky, attempts=3) == "ok"
    assert calls["n"] == 3


def test_retry_raises_when_all_attempts_fail():
    def always_fail():
        raise ConnectionError("nope")

    with pytest.raises(RuntimeError, match="all 3 attempts failed"):
        retry(always_fail, attempts=3)
