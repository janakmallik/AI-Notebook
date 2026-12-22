"""
Lesson 1: The four Python primitives that show up everywhere in AI/ML code.

  1. Decorators
  2. Generators
  3. Context managers
  4. Dataclasses

Run:  python 01_primitives.py
"""

from __future__ import annotations

import functools
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Iterator

# ---------------------------------------------------------------------------
# 1. DECORATOR
# ---------------------------------------------------------------------------
# A decorator = a function that takes a function and returns a new function
# that wraps it. @timer is sugar for: slow_square = timer(slow_square).


def timer(func):
    # @functools.wraps keeps the wrapped function's identity
    # (__name__, __doc__). Without it, slow_square looks like "wrapper".
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        # *args collects positionals into a tuple
        # **kwargs collects keywords into a dict
        # Same stars unpack them back in the func(...) call below.
        start = time.perf_counter()  # monotonic high-res timer
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - start  # seconds
        print(f"[timer] {func.__name__} took {elapsed * 1000:.2f} ms")
        return result

    return wrapper


@timer
def slow_square(n: int) -> int:
    time.sleep(0.05)
    return n * n


# ---------------------------------------------------------------------------
# 2. GENERATOR
# ---------------------------------------------------------------------------
# A function with `yield` is lazy: calling it does NOT run the body.
# It pauses at each yield and resumes on next().
# Iterator[list[int]] is a TYPE ANNOTATION — a label, not an object.
# Ignored at runtime; read by mypy/IDE. Iterator comes from `typing`.


def batches(items: list[int], size: int) -> Iterator[list[int]]:
    for i in range(0, len(items), size):
        yield items[i : i + size]  # yields one chunk at a time


# ---------------------------------------------------------------------------
# 3. CONTEXT MANAGER
# ---------------------------------------------------------------------------
# `with X:` means: set up X, run the body, clean up X — ALWAYS (even on error).
# @contextmanager is a decorator that turns a generator into a context manager:
#   code before `yield`  -> __enter__
#   code after  `yield`  -> __exit__
# The try/finally guarantees cleanup on exceptions.


@contextmanager
def section(name: str) -> Iterator[None]:
    print(f"--- enter {name} ---")
    try:
        yield  # body runs here
    finally:
        print(f"--- exit {name} ---")  # runs even if body raises


# ---------------------------------------------------------------------------
# 4. DATACLASS
# ---------------------------------------------------------------------------
# @dataclass auto-generates __init__, __repr__, __eq__ from fields.
# TRAP: never write `tags: list = []` — a plain mutable default is shared
# by ALL instances. Use field(default_factory=list) for a fresh list each time.


@dataclass
class EvalResult:
    name: str
    recall: float
    precision: float
    tags: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# DEMO
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # __name__ is "__main__" when run directly, "01_primitives" when imported.
    # There is NO main function — this guard just prevents demo code from
    # running on import.

    print("== decorator ==")
    print("slow_square(7) =", slow_square(7))  # wrapper preserves return value

    print("\n== generator ==")
    gen = batches([1, 2, 3, 4, 5, 6, 7], size=3)
    print("nothing ran yet — generator is lazy")
    print("next:", next(gen))  # [1, 2, 3]
    print("next:", next(gen))  # [4, 5, 6]
    print("next:", next(gen))  # [7]
    # list(batches(...)) would exhaust it into a list

    print("\n== context manager ==")
    with section("training"):
        print("inside training block")

    print("\n== dataclass ==")
    a = EvalResult(name="rag-v1", recall=0.958, precision=0.84, tags=["hybrid"])
    b = EvalResult(name="rag-v1", recall=0.958, precision=0.84, tags=["hybrid"])
    print(a)
    print("a == b:", a == b)  # free __eq__, field-by-field

    c = EvalResult(name="x", recall=0.5, precision=0.5)
    d = EvalResult(name="y", recall=0.5, precision=0.5)
    c.tags.append("t1")
    print("c.tags:", c.tags, "| d.tags:", d.tags)  # d stays [] — no shared default
