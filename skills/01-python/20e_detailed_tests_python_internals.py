"""
Skill 01e - Tests for Python internals.

Covers:
  - iterator protocol via list(...)
  - __eq__/__hash__ contract (set dedup proves it)
  - __len__ must be non-negative
  - __enter__ binds the `as` value; __exit__ False -> no suppress
  - exception chaining inspected via e.__cause__
  - lru_cache timing via ratio (2nd call much faster)
  - partial bakes arguments
  - Counter / defaultdict / deque(maxlen)

Run:  pytest 18e_detailed_tests_python_internals.py -v
      or  python 18e_detailed_tests_python_internals.py
"""

from __future__ import annotations

import sys
import time
from importlib import import_module
from pathlib import Path

# Filename starts with a digit -> import_module with a string name.
sys.path.insert(0, str(Path(__file__).parent))
mod = import_module("19e_detailed_python_internals")


# ---------------------------------------------------------------------------
# iterator protocol
# ---------------------------------------------------------------------------

def test_countdown_iterates():
    # list() calls __iter__ then repeated __next__ until StopIteration
    assert list(mod.Countdown(3)) == [3, 2, 1]


def test_countdown_stops_immediately_when_empty():
    c = mod.Countdown(0)
    assert list(c) == []                     # StopIteration on first __next__


# ---------------------------------------------------------------------------
# __eq__ / __hash__ contract
# ---------------------------------------------------------------------------

def test_money_eq_and_hash():
    assert mod.Money(10) == mod.Money(10)
    assert mod.Money(10) != mod.Money(11)
    # equal objects MUST hash equal (contract) — else sets break
    assert hash(mod.Money(10)) == hash(mod.Money(10))
    # set uses hash to bucket, __eq__ to dedup -> 2 equal Money = 1 element
    assert len({mod.Money(10), mod.Money(10), mod.Money(5)}) == 2


# ---------------------------------------------------------------------------
# __len__ must return a non-negative int (hence abs() in the module)
# ---------------------------------------------------------------------------

def test_money_len():
    assert len(mod.Money(-7)) == 7


# ---------------------------------------------------------------------------
# context manager: __enter__ binds `as`, __exit__ False -> propagates
# ---------------------------------------------------------------------------

def test_timer_context_sets_elapsed():
    with mod.Timer() as t:
        pass
    assert t.elapsed >= 0                    # __enter__ returned self


def test_timer_does_not_suppress_exceptions():
    try:
        with mod.Timer():
            raise ValueError("boom")
        assert False, "exception should have propagated"
    except ValueError:
        pass                                 # __exit__ returned False


# ---------------------------------------------------------------------------
# exception chaining: raise X from e -> e.__cause__ is the original
# ---------------------------------------------------------------------------

def test_exception_chaining():
    try:
        mod.safe_parse("no_equals_here")
        assert False
    except RuntimeError as e:
        assert e.__cause__ is not None
        assert isinstance(e.__cause__, mod.ConfigError)


# ---------------------------------------------------------------------------
# lru_cache: 2nd call is a dict hit -> ~microseconds.
# Ratio assertion (robust to machine speed). NOTE: assumes fib(30) is not
# already cached when this test runs.
# ---------------------------------------------------------------------------

def test_lru_cache_is_fast():
    t0 = time.perf_counter()
    mod.fibonacci(30)
    t_first = time.perf_counter() - t0

    t0 = time.perf_counter()
    mod.fibonacci(30)
    t_second = time.perf_counter() - t0

    assert t_second < t_first * 0.2


# ---------------------------------------------------------------------------
# functools.partial
# ---------------------------------------------------------------------------

def test_partial_bakes_argument():
    assert mod.add_five(6, 7) == 18          # add3(5, 6, 7)


# ---------------------------------------------------------------------------
# collections: Counter / defaultdict / deque(maxlen)
# ---------------------------------------------------------------------------

def test_collections():
    assert mod.count_words("a b a") == {"a": 2, "b": 1}
    assert mod.group_by_parity([1, 2, 3]) == {"odd": [1, 3], "even": [2]}
    # deque(maxlen=2) drops leftmost on each append -> sliding windows
    assert mod.rolling_window([1, 2, 3, 4], 2) == [[1, 2], [2, 3], [3, 4]]


# ---------------------------------------------------------------------------
# Manual runner
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print(f"PASS {t.__name__}")
    print(f"\n{len(tests)} passed")