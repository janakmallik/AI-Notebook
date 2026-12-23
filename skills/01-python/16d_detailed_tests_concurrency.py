"""
Skill 01d - Tests for concurrency models (timing-based assertions).

Covers:
  - ratio-based timing assertions (never absolute seconds -> no flakiness)
  - assert cond, f"..."           (failure message shows real timings)
  - negative test: threads do NOT speed up CPU work (GIL is real)
  - tiny _time helper (underscore prefix = not a pytest test)

Run:  pytest 16d_detailed_tests_concurrency.py -v
      or  python 16d_detailed_tests_concurrency.py   (manual runner below)
"""

from __future__ import annotations

import sys
import time
from importlib import import_module
from pathlib import Path

import pytest

# Filename starts with a digit -> `import 15d_...` is a syntax error.
sys.path.insert(0, str(Path(__file__).parent))
mod = import_module("15d_detailed_concurrency")

run_sequential_io = mod.run_sequential_io
run_threads_io = mod.run_threads_io
run_asyncio_io = mod.run_asyncio_io
run_sequential_cpu = mod.run_sequential_cpu
run_threads_cpu = mod.run_threads_cpu
run_processes_cpu = mod.run_processes_cpu


def _time(fn) -> float:
    """Time a zero-arg callable. Underscore prefix -> pytest won't collect it."""
    t0 = time.perf_counter()
    fn()
    return time.perf_counter() - t0


# ---------------------------------------------------------------------------
# I/O: threads and asyncio should be CLEARLY faster than sequential.
# Expected ratio ~0.2 (one batch of 0.1s waits). Threshold 0.5 is generous.
# ---------------------------------------------------------------------------

def test_io_threads_faster_than_sequential():
    t_seq = _time(lambda: run_sequential_io(5))   # ~0.5s
    t_thr = _time(lambda: run_threads_io(5))      # ~0.1s
    assert t_thr < t_seq * 0.5, f"seq={t_seq:.3f} thr={t_thr:.3f}"


def test_io_asyncio_faster_than_sequential():
    t_seq = _time(lambda: run_sequential_io(5))
    t_asy = _time(lambda: run_asyncio_io(5))
    assert t_asy < t_seq * 0.5, f"seq={t_seq:.3f} asy={t_asy:.3f}"


# ---------------------------------------------------------------------------
# CPU: NEGATIVE test — threads must NOT beat sequential by much (GIL!).
# Inequality is REVERSED on purpose. Expected ratio ~1.0; 0.7 = "fails if
# something is badly wrong", not a tight bound.
# ---------------------------------------------------------------------------

def test_cpu_threads_not_much_faster_than_sequential():
    t_seq = _time(lambda: run_sequential_cpu(3))
    t_thr = _time(lambda: run_threads_cpu(3))
    assert t_thr > t_seq * 0.7, f"threads unexpectedly fast: seq={t_seq:.3f} thr={t_thr:.3f}"


# ---------------------------------------------------------------------------
# CPU: processes DO achieve parallelism (own GIL per process).
# 0.8 is generous because process spawn + pickling add overhead.
# ---------------------------------------------------------------------------

def test_cpu_processes_faster_than_sequential():
    t_seq = _time(lambda: run_sequential_cpu(3))
    t_proc = _time(lambda: run_processes_cpu(3))
    assert t_proc < t_seq * 0.8, f"seq={t_seq:.3f} proc={t_proc:.3f}"


# ---------------------------------------------------------------------------
# Manual runner
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print(f"PASS {t.__name__}")
    print(f"\n{len(tests)} passed")