import sys
from pathlib import Path
from importlib import import_module

sys.path.insert(0, str(Path(__file__).parent))
mod = import_module("17e_python_internals")


def test_countdown_iterates():
    assert list(mod.Countdown(3)) == [3, 2, 1]


def test_countdown_stops():
    c = Countdown = mod.Countdown(0)
    assert list(c) == []


def test_money_eq_and_hash():
    assert mod.Money(10) == mod.Money(10)
    assert mod.Money(10) != mod.Money(11)
    assert hash(mod.Money(10)) == hash(mod.Money(10))
    # usable in a set:
    assert len({mod.Money(10), mod.Money(10), mod.Money(5)}) == 2


def test_money_len():
    assert len(mod.Money(-7)) == 7


def test_timer_context_sets_elapsed():
    with mod.Timer() as t:
        pass
    assert t.elapsed >= 0


def test_timer_does_not_suppress_exceptions():
    try:
        with mod.Timer():
            raise ValueError("boom")
        assert False, "exception should have propagated"
    except ValueError:
        pass


def test_exception_chaining():
    try:
        mod.safe_parse("no_equals_here")
        assert False
    except RuntimeError as e:
        assert e.__cause__ is not None
        assert isinstance(e.__cause__, mod.ConfigError)


def test_lru_cache_is_fast():
    import time
    t0 = time.perf_counter()
    mod.fibonacci(30)
    t_first = time.perf_counter() - t0
    t0 = time.perf_counter()
    mod.fibonacci(30)
    t_second = time.perf_counter() - t0
    assert t_second < t_first * 0.2   # cached call must be much faster


def test_partial_bakes_argument():
    assert mod.add_five(6, 7) == 18


def test_collections():
    assert mod.count_words("a b a") == {"a": 2, "b": 1}
    assert mod.group_by_parity([1, 2, 3]) == {"odd": [1, 3], "even": [2]}
    assert mod.rolling_window([1, 2, 3, 4], 2) == [[1, 2], [2, 3], [3, 4]]