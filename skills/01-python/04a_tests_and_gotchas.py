"""
Lesson 2: Reading the pytest-style test file — and the tricky bits.

Covers:
  - how pytest tests look (plain functions, assert)
  - contextlib.redirect_stdout + StringIO (capturing prints)
  - try / except / raise (deliberately triggering an error)
  - nested `with` blocks (order matters)
  - the mutable-default trap

Run:  python 02_tests_and_gotchas.py
      (or `pytest 02_tests_and_gotchas.py` — tests are pytest-compatible)
"""

from __future__ import annotations

import contextlib
import io
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Iterator

# ---------------------------------------------------------------------------
# Minimal impl so this file is self-contained
# ---------------------------------------------------------------------------


@contextmanager
def section(name: str) -> Iterator[None]:
    print(f"--- enter {name} ---")
    try:
        yield
    finally:
        print(f"--- exit {name} ---")


@dataclass
class EvalResult:
    name: str
    recall: float
    precision: float
    tags: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# TESTS (pytest discovers functions named test_* and runs them)
# ---------------------------------------------------------------------------


def test_section_cleanup_on_error():
    """
    The key claim: section's `finally` prints "exit" even when the body raises.

    Walkthrough of the two `with` blocks:
      - with redirect_stdout(buf):  temporarily sends print() into buf,
                                    restores stdout on exit
      - with section("boom"):       prints enter before, exit after — always

    Nested `with` order = brackets: outer enters first, exits last.
    That's why redirect wraps everything — both enter and exit get captured.
    """
    buf = io.StringIO()  # in-memory text file (empty notepad)

    with contextlib.redirect_stdout(buf):
        # Inside here, print() writes to buf instead of the terminal.
        try:
            with section("boom"):
                raise RuntimeError("fail")  # deliberate error on purpose
        except RuntimeError:
            pass  # swallow it so the test doesn't fail
    # redirect ended -> stdout restored to terminal

    out = buf.getvalue()  # read everything captured
    assert "enter boom" in out  # __enter__ ran
    assert "exit boom" in out  # __exit__ ran despite the raise


def test_eval_result_eq_and_repr():
    a = EvalResult(name="x", recall=0.9, precision=0.8)
    b = EvalResult(name="x", recall=0.9, precision=0.8)
    assert a == b  # free __eq__ from @dataclass
    assert "recall" in repr(a)  # free __repr__
    assert a.tags == []  # field(default_factory=list)


def test_mutable_default_is_per_instance():
    # The classic trap: `tags: list = []` would be SHARED by all instances,
    # so a.tags.append("t1") would also change b.tags.
    # field(default_factory=list) makes a fresh list per instance.
    a = EvalResult(name="a", recall=0.5, precision=0.5)
    b = EvalResult(name="b", recall=0.5, precision=0.5)
    a.tags.append("t1")
    assert b.tags == []  # b is untouched


# ---------------------------------------------------------------------------
# Manual runner (so `python 02_tests_and_gotchas.py` works without pytest)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print(f"PASS {t.__name__}")
    print(f"\n{len(tests)} passed")
