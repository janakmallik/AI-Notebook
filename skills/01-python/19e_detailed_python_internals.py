"""
Skill 01e - Python internals that interviews actually ask about.

  1. Iterator protocol      __iter__ / __next__
  2. Dunder methods         __repr__, __eq__, __hash__, __len__
  3. Class-based context    __enter__ / __exit__
  4. *args / **kwargs       argument unpacking
  5. Exception patterns     try/except/else/finally, raise ... from ...
  6. functools              lru_cache, partial
  7. collections            defaultdict, Counter, deque
  8. Imports / modules      __name__ == "__main__"

Run:  python 17e_detailed_python_internals.py
"""

from __future__ import annotations

import functools
from collections import Counter, defaultdict, deque
from typing import Any, Iterator


# ---------------------------------------------------------------------------
# 1. ITERATOR PROTOCOL
#    Iterable: has __iter__ (returns an iterator).
#    Iterator: has __next__ (returns next value or raises StopIteration).
#    `for x in obj` = iter(obj) then next(...) until StopIteration.
# ---------------------------------------------------------------------------

class Countdown:
    def __init__(self, start: int):
        self.n = start

    def __iter__(self) -> "Countdown":
        return self                          # self is its own iterator

    def __next__(self) -> int:
        if self.n <= 0:
            raise StopIteration              # signal "done"
        v = self.n
        self.n -= 1
        return v


# ---------------------------------------------------------------------------
# 2. DUNDER METHODS — make a custom class behave like a built-in.
#    Rule: if you define __eq__, define __hash__ too (Python sets
#    __hash__ = None otherwise, making instances unhashable).
# ---------------------------------------------------------------------------

class Money:
    def __init__(self, amount: int, currency: str = "USD"):
        self.amount = amount
        self.currency = currency

    def __repr__(self) -> str:
        # !r applies repr() to that value -> 'USD' (round-trippable repr)
        return f"Money({self.amount}, {self.currency!r})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return NotImplemented           # let Python try other.__eq__
        return self.amount == other.amount and self.currency == other.currency

    def __hash__(self) -> int:
        # hash the tuple of fields used in __eq__ (keeps the contract)
        return hash((self.amount, self.currency))

    def __len__(self) -> int:
        # must return a non-negative int -> abs() is required, not decorative
        return abs(self.amount)


# ---------------------------------------------------------------------------
# 3. CLASS-BASED CONTEXT MANAGER
#    __enter__'s return value binds to the `as` variable.
#    __exit__ returns True to SUPPRESS an exception, False/None to propagate.
#    Use class-based when you need a useful `as` value (Timer.elapsed).
# ---------------------------------------------------------------------------

class Timer:
    def __enter__(self) -> "Timer":
        import time
        self._t0 = time.perf_counter()
        return self                          # bound to `as t`

    def __exit__(self, exc_type, exc, tb) -> bool:
        import time
        self.elapsed = time.perf_counter() - self._t0
        return False                         # do NOT suppress exceptions


# ---------------------------------------------------------------------------
# 4. *args / **kwargs + keyword-only params (bare `*`)
# ---------------------------------------------------------------------------

def log_call(fn):
    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        print(f"calling {fn.__name__} args={args} kwargs={kwargs}")
        return fn(*args, **kwargs)           # unpack back into the real call
    return wrapper


@log_call
def add(a: int, b: int, *, c: int = 0) -> int:
    # bare `*` -> c is keyword-only: add(1, 2, 3) is a TypeError
    return a + b + c


# ---------------------------------------------------------------------------
# 5. EXCEPTION PATTERNS
#    else    runs ONLY if try did not raise
#    finally runs ALWAYS (cleanup)
#    raise X from e  -> chains e as X.__cause__
# ---------------------------------------------------------------------------

class ConfigError(Exception):
    pass


def parse_config(raw: str) -> dict[str, str]:
    if "=" not in raw:
        raise ConfigError(f"bad config line: {raw!r}")
    k, v = raw.split("=", 1)
    return {k.strip(): v.strip()}


def safe_parse(raw: str) -> dict[str, str]:
    try:
        result = parse_config(raw)
    except ConfigError as e:
        raise RuntimeError("config parse failed") from e
    else:
        return result                        # success path kept out of `try`
    finally:
        pass                                 # cleanup would go here


# ---------------------------------------------------------------------------
# 6. functools — lru_cache (memoize) and partial (bake in args)
# ---------------------------------------------------------------------------

@functools.lru_cache(maxsize=128)
def fibonacci(n: int) -> int:
    return n if n < 2 else fibonacci(n - 1) + fibonacci(n - 2)


def add3(a: int, b: int, c: int) -> int:
    return a + b + c

add_five = functools.partial(add3, 5)        # a=5 baked in


# ---------------------------------------------------------------------------
# 7. collections — the three you see constantly
#    Counter      -> frequency count
#    defaultdict  -> auto-initialise missing keys
#    deque(maxlen)-> ring buffer; oldest auto-dropped
# ---------------------------------------------------------------------------

def count_words(text: str) -> dict[str, int]:
    return dict(Counter(text.split()))


def group_by_parity(nums: list[int]) -> dict[str, list[int]]:
    groups: dict[str, list[int]] = defaultdict(list)
    for n in nums:
        groups["even" if n % 2 == 0 else "odd"].append(n)
    return dict(groups)


def rolling_window(nums: list[int], k: int) -> list[list[int]]:
    q: deque[int] = deque(maxlen=k)          # appending past k drops leftmost
    out: list[list[int]] = []
    for n in nums:
        q.append(n)
        if len(q) == k:                      # skip partial windows at start
            out.append(list(q))
    return out


# ---------------------------------------------------------------------------
# DEMO
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("iterator:", list(Countdown(3)))

    m = Money(10)
    print("repr:", repr(m), "| len:", len(m), "| eq:", m == Money(10))
    print("set dedup:", len({Money(10), Money(10), Money(5)}))

    with Timer() as t:
        sum(range(100_000))
    print("timer elapsed:", round(t.elapsed, 4))

    print("add:", add(1, 2, c=3))

    print("fib(30):", fibonacci(30))
    print("partial add_five(6, 7):", add_five(6, 7))

    print("words:", count_words("a b a c a"))
    print("parity:", group_by_parity([1, 2, 3, 4]))
    print("window:", rolling_window([1, 2, 3, 4, 5], 3))