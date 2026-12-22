"""
Skill 01b - Tests + gotchas for typing / Pydantic / async.

Covers:
  - the try/except + "assert False" pattern for "expect this to raise"
  - asyncio.run(...) to execute a coroutine from sync code
  - ratio-based timing assertions (avoid flaky absolute timings)
  - Protocol is static-only; runtime tests only prove the duck-typed call
  - import_module("07b_...") when the filename starts with a digit

Run:  python 08b_tests_typing_pydantic.py
      (or `pytest 08b_tests_typing_pydantic.py -v`)
"""

from __future__ import annotations

import asyncio
import sys
import time
from importlib import import_module
from pathlib import Path

from pydantic import ValidationError

# Make sibling module importable regardless of working directory.
sys.path.insert(0, str(Path(__file__).parent))
# `import 07b_typing_pydantic` is a SYNTAX ERROR (name starts with a digit),
# so use import_module with a string name instead.
mod = import_module("07b_typing_pydantic")

EvalConfig = mod.EvalConfig
run_sequential = mod.run_sequential
run_concurrent = mod.run_concurrent
use_retriever = mod.use_retriever
DummyRetriever = mod.DummyRetriever


# ---------------------------------------------------------------------------
# TESTS
# ---------------------------------------------------------------------------


def test_type_hint_not_enforced_at_runtime():
    # int where str is annotated: runs fine, no runtime check.
    assert mod.greet(123, 2) == "hi 123 hi 123"


def test_pydantic_valid_config():
    c = EvalConfig(name="rag-v1", metric="recall", threshold=0.85)
    assert c.name == "rag-v1"
    assert c.tags == []  # fresh list per instance


def test_pydantic_rejects_bad_metric():
    # Pattern: if it DOESN'T raise, we hit assert False -> test fails.
    try:
        EvalConfig(name="rag-v1", metric="accuracy", threshold=0.85)
        assert False, "should have raised"
    except ValidationError:
        pass


def test_pydantic_rejects_out_of_range_threshold():
    try:
        EvalConfig(name="rag-v1", metric="recall", threshold=1.5)
        assert False, "should have raised"
    except ValidationError:
        pass


def test_pydantic_rejects_empty_name():
    try:
        EvalConfig(name="  ", metric="recall", threshold=0.5)
        assert False, "should have raised"
    except ValidationError:
        pass


def test_concurrent_is_faster_than_sequential():
    # asyncio.run(...) executes the coroutine (calling it alone does nothing).
    t0 = time.perf_counter()
    asyncio.run(run_sequential())
    t_seq = time.perf_counter() - t0

    t0 = time.perf_counter()
    asyncio.run(run_concurrent())
    t_conc = time.perf_counter() - t0

    # Ratio assertion, not absolute — robust to machine speed.
    # Expected ratio ~0.5 (100ms / 200ms); 0.75 leaves headroom for jitter.
    assert t_conc < t_seq * 0.75


def test_protocol_structural_typing():
    # Runtime only proves the duck-typed call works.
    # The Protocol claim itself is a STATIC check (mypy/pyright), not runtime.
    r = DummyRetriever()
    assert use_retriever(r, "hello") == ["doc0", "doc1", "doc2"]


# ---------------------------------------------------------------------------
# Manual runner
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print(f"PASS {t.__name__}")
    print(f"\n{len(tests)} passed")
