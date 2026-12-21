"""
Skill 01 - Python primitives used across all AI/ML code.

We cover four things that appear constantly in real codebases:
1. Decorators          (e.g. @pytest.fixture, @app.post)
2. Generators          (e.g. streaming data, DataLoader batches)
3. Context managers    (e.g. with open(...), with torch.no_grad())
4. Dataclasses         (e.g. config / result objects)
"""

from __future__ import annotations

import functools
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Iterator


# 1. Decorator
def timer(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - start
        print(f"[timer] {func.__name__} took {elapsed * 1000:.2f} ms")
        return result
    return wrapper


@timer
def slow_square(n: int) -> int:
    time.sleep(0.05)
    return n * n


# 2. Generator
def batches(items: list[int], size: int) -> Iterator[list[int]]:
    for i in range(0, len(items), size):
        yield items[i : i + size]


# 3. Context manager
@contextmanager
def section(name: str) -> Iterator[None]:
    print(f"--- enter {name} ---")
    try:
        yield
    finally:
        print(f"--- exit {name} ---")


# 4. Dataclass
@dataclass
class EvalResult:
    name: str
    recall: float
    precision: float
    tags: list[str] = field(default_factory=list)


if __name__ == "__main__":
    print("== decorator ==")
    print("slow_square(7) =", slow_square(7))

    print("\n== generator ==")
    for b in batches([1, 2, 3, 4, 5, 6, 7], size=3):
        print("batch:", b)

    print("\n== context manager ==")
    with section("training"):
        print("inside training block")

    print("\n== dataclass ==")
    r = EvalResult(name="rag-v1", recall=0.958, precision=0.84, tags=["hybrid"])
    print(r)
