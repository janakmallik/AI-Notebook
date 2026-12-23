"""
Skill 01e - Python internals that interviews actually ask about.

1. Iterator protocol      __iter__ / __next__
2. Dunder methods         __repr__, __eq__, __hash__, __len__
3. Class-based context    __enter__ / __exit__
4. *args / **kwargs       argument unpacking
5. Exception patterns     try/except/else/finally, raise ... from ...
6. functools              lru_cache, partial
7. collections            defaultdict, Counter, deque
8. Imports / modules      __init__.py, __name__ == "__main__"
"""

from __future__ import annotations

import functools
from collections import Counter, defaultdict, deque
from typing import Any, Iterator


# ------------------------------------------------------------------
# 1. Iterator protocol: any object with __iter__ + __next__
#    - __iter__ returns the iterator (often self)
#    - __next__ returns next item, or raises StopIteration
#    A class-based iterator is what `for x in obj` actually calls.
# ------------------------------------------------------------------
class Countdown:
    def __init__(self, start: int):
        self.n = start

    def __iter__(self) -> "Countdown":
        return self

    def __next__(self) -> int:
        if self.n <= 0:
            raise StopIteration
        self.n -= 1
        return self.n + 1


# ------------------------------------------------------------------
# 2. Dunder methods: why a custom class behaves like a built-in.
# ------------------------------------------------------------------
class Money:
    def __init__(self, amount: int, currency: str = "USD"):
        self.amount = amount
        self.currency = currency

    def __repr__(self) -> str:                       # for developers, in REPL/logs
        return f"Money({self.amount}, {self.currency!r})"

    def __eq__(self, other: object) -> bool:         # == comparison
        if not isinstance(other, Money):
            return NotImplemented
        return self.amount == other.amount and self.currency == other.currency

    def __hash__(self) -> int:                       # needed if __eq__ is defined
        return hash((self.amount, self.currency))

    def __len__(self) -> int:                        # len(money) — silly but legal
        return abs(self.amount)


# ------------------------------------------------------------------
# 3. Class-based context manager — what `with` expands to.
#    __enter__ returns the bound value (after `as`).
#    __exit__ receives any exception; return True to suppress it.
# ------------------------------------------------------------------
class Timer:
    def __enter__(self) -> "Timer":
        import time
        self._t0 = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        import time
        self.elapsed = time.perf_counter() - self._t0
        return False                                 # don't suppress exceptions


# ------------------------------------------------------------------
# 4. *args / **kwargs — variable positional / keyword arguments.
#    Used everywhere in decorators and forwarding wrappers.
# ------------------------------------------------------------------
def log_call(fn):
    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        print(f"calling {fn.__name__} args={args} kwargs={kwargs}")
        return fn(*args, **kwargs)
    return wrapper


@log_call
def add(a: int, b: int, *, c: int = 0) -> int:
    return a + b + c


# ------------------------------------------------------------------
# 5. Exception patterns
#    - raise ... from ... -> chains exceptions, preserves cause
#    - else runs only if no exception
#    - finally always runs (cleanup)
# ------------------------------------------------------------------
class ConfigError(Exception):
    pass


def parse_config(raw: str) -> dict[str, str]:
    if "=" not in raw:
        raise ConfigError(f"bad config line: {raw!r}")
    k, v = raw.split("=", 1)
    return {k.strip(): v.strip()}


def safe_parse(raw: str) -> dict[str, str] | None:
    try:
        result = parse_config(raw)
    except ConfigError as e:
        raise RuntimeError("config parse failed") from e     # chains the cause
    else:
        return result
    finally:
        pass  # cleanup happens here even if return/raise above


# ------------------------------------------------------------------
# 6. functools — lru_cache, partial
# ------------------------------------------------------------------
@functools.lru_cache(maxsize=128)
def fibonacci(n: int) -> int:
    return n if n < 2 else fibonacci(n - 1) + fibonacci(n - 2)


def add3(a: int, b: int, c: int) -> int:
    return a + b + c

add_five = functools.partial(add3, 5)     # bakes a=5 in


# ------------------------------------------------------------------
# 7. collections — the 3 you'll see constantly
# ------------------------------------------------------------------
def count_words(text: str) -> dict[str, int]:
    return dict(Counter(text.split()))


def group_by_parity(nums: list[int]) -> dict[str, list[int]]:
    groups: dict[str, list[int]] = defaultdict(list)
    for n in nums:
        groups["even" if n % 2 == 0 else "odd"].append(n)
    return dict(groups)


def rolling_window(nums: list[int], k: int) -> list[list[int]]:
    """deque with maxlen auto-drops old items — classic pattern."""
    q: deque[int] = deque(maxlen=k)
    out = []
    for n in nums:
        q.append(n)
        if len(q) == k:
            out.append(list(q))
    return out


if __name__ == "__main__":
    print("iterator:", list(Countdown(3)))
    m = Money(10)
    print("repr:", repr(m), "len:", len(m), "eq:", m == Money(10), "hash ok:", hash(m))
    with Timer() as t:
        sum(range(100_000))
    print("timer elapsed:", round(t.elapsed, 4))
    print("add:", add(1, 2, c=3))
    print("fib(30):", fibonacci(30))
    print("partial add3(5, 6, 7=7):", add_five(6, 7))
    print("words:", count_words("a b a c a"))
    print("parity:", group_by_parity([1, 2, 3, 4]))
    print("window:", rolling_window([1, 2, 3, 4, 5], 3))


# ------------------------------------------------------------------
# Interview questions (Skill 01e)
#
# 1. What's the difference between an iterable and an iterator?
#    - Iterable: has __iter__, returns an iterator. (list, dict, your
#      custom class with __iter__.)
#    - Iterator: has __iter__ AND __next__. Knows how to produce the
#      next item or raise StopIteration. Every iterator is iterable;
#      not every iterable is an iterator.
#    A for-loop calls iter(obj), then next() until StopIteration.
#
# 2. Why does defining __eq__ make your object unhashable unless you
#    also define __hash__?
#    - Equal objects MUST have equal hashes for dicts/sets to work.
#      If __eq__ is custom (e.g. by value), Python can't assume the
#      default id-based hash still matches — so it sets __hash__ to
#      None. You must define __hash__ consistently with __eq__.
#
# 3. How does `with` work under the hood?
#    - Evaluates the context expression -> calls __enter__ -> binds
#      result after `as` -> runs block -> calls __exit__(exc_type,
#      exc, tb) on exit, even on exception. If __exit__ returns
#      truthy, the exception is suppressed; otherwise it propagates.
#
# 4. `raise X from Y` — what does it do?
#    - Chains exceptions: X.__cause__ = Y. Preserves the original
#      error for debugging/logging while raising a more meaningful
#      one. Without `from`, Python still sets __context__, but
#      __cause__ distinguishes "I caused this" from "this happened
#      while I was handling that."
#
# 5. lru_cache — what's the catch?
#    - Caches by arguments. Only works when args are hashable. Grows
#      memory unless maxsize is set (None = unbounded). If a cached
#      function's return depends on mutable external state or time,
#      the cache returns stale results — cache invalidation is
#      manual via .cache_clear().
# ------------------------------------------------------------------
    