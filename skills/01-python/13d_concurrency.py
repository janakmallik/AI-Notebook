"""
Skill 01d - Concurrency models: threads vs processes vs asyncio.

Interviewers ask this almost every time for AI/ML infra roles:
"Your agent makes 10 parallel LLM calls. Which concurrency model and why?"

Three models, three answers:
1. threads       -> I/O-bound, but blocked by the GIL for CPU work.
                    Preemptive (OS schedules). Shared memory (needs locks).
2. processes     -> CPU-bound. True parallelism. Separate memory (pickled).
                    Expensive to spawn (~ms).
3. asyncio       -> I/O-bound, single-thread, cooperative scheduling.
                    Cheapest. All code must be async-aware.
                    ONE slow CPU call blocks the whole loop.

Rule of thumb:
  I/O-bound  + many tasks -> asyncio (best) or threads (simpler)
  CPU-bound  + many tasks -> processes (or native code / GPU)
"""

from __future__ import annotations

import asyncio
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from typing import Any


# ------------------------------------------------------------------
# Workload A: I/O-bound — "wait for network" (simulated by sleep)
# ------------------------------------------------------------------
def io_task(i: int, delay: float = 0.1) -> int:
    time.sleep(delay)  # releases the GIL during sleep
    return i * i


async def io_task_async(i: int, delay: float = 0.1) -> int:
    await asyncio.sleep(delay)
    return i * i


# ------------------------------------------------------------------
# Workload B: CPU-bound — "do math" (holds the GIL)
# ------------------------------------------------------------------
def cpu_task(n: int) -> int:
    total = 0
    for i in range(n):
        total += i * i
    return total


# ------------------------------------------------------------------
# 1. Sequential (baseline — no concurrency)
# ------------------------------------------------------------------
def run_sequential_io(n: int = 5) -> list[int]:
    return [io_task(i) for i in range(n)]


def run_sequential_cpu(n: int = 5, work: int = 5_000_000) -> list[int]:
    return [cpu_task(work) for _ in range(n)]


# ------------------------------------------------------------------
# 2. Threads — good for I/O (GIL released during sleep/syscalls),
#    no speedup for CPU (GIL serializes Python bytecode).
# ------------------------------------------------------------------
def run_threads_io(n: int = 5) -> list[int]:
    with ThreadPoolExecutor(max_workers=n) as ex:
        return list(ex.map(io_task, range(n)))


def run_threads_cpu(n: int = 5, work: int = 5_000_000) -> list[int]:
    with ThreadPoolExecutor(max_workers=n) as ex:
        return list(ex.map(cpu_task, [work] * n))


# ------------------------------------------------------------------
# 3. Processes — true parallelism, but each process is heavy.
# ------------------------------------------------------------------
def run_processes_cpu(n: int = 5, work: int = 5_000_000) -> list[int]:
    with ProcessPoolExecutor(max_workers=n) as ex:
        return list(ex.map(cpu_task, [work] * n))


# ------------------------------------------------------------------
# 4. Asyncio — cheapest for I/O, single-threaded, cooperative.
# ------------------------------------------------------------------
async def _gather_io(n: int = 5) -> list[int]:
    return await asyncio.gather(*[io_task_async(i) for i in range(n)])


def run_asyncio_io(n: int = 5) -> list[int]:
    return asyncio.run(_gather_io(n))


# ------------------------------------------------------------------
# 5. The GIL trap — asyncio + a CPU call = loop freezes.
#    Demonstrates why you must not do CPU work inside async code.
# ------------------------------------------------------------------
async def blocking_cpu_inside_async() -> tuple[float, float]:
    """Run a 200ms CPU task inside the event loop. While it runs, NO
    other coroutine can proceed — the loop is single-threaded."""
    t0 = time.perf_counter()
    cpu_task(1_000_000)  # blocks the loop for ~30ms
    blocked = time.perf_counter() - t0
    return blocked, 0.0


if __name__ == "__main__":
    n = 5
    print("== I/O-bound (each task ~0.1s) ==")
    for name, fn in [
        ("sequential", lambda: run_sequential_io(n)),
        ("threads   ", lambda: run_threads_io(n)),
        ("asyncio   ", lambda: run_asyncio_io(n)),
    ]:
        t0 = time.perf_counter()
        fn()
        print(f"  {name}: {time.perf_counter() - t0:.3f}s")

    print("\n== CPU-bound (5 tasks x 5M ops) ==")
    for name, fn in [
        ("sequential", lambda: run_sequential_cpu(n)),
        ("threads   ", lambda: run_threads_cpu(n)),
        ("processes ", lambda: run_processes_cpu(n)),
    ]:
        t0 = time.perf_counter()
        fn()
        print(f"  {name}: {time.perf_counter() - t0:.3f}s")


# ------------------------------------------------------------------
# Interview questions (Skill 01d)
#
# 1. Your agent makes 10 parallel LLM HTTP calls. Which concurrency
#    model and why?
#    - asyncio. The calls are I/O-bound (network waits, no CPU work).
#      asyncio has the lowest overhead and the cleanest API for
#      "fire N, await all". Threads also work but cost more memory
#      per thread; processes are overkill (and can't easily share
#      the async HTTP client).
#
# 2. Why do threads NOT speed up CPU-bound Python code?
#    - The GIL (Global Interpreter Lock). Only one thread executes
#      Python bytecode at a time. Threads release the GIL during I/O
#      (sleep, network, file) — which is why threads work for I/O —
#      but pure-Python loops hold it. For CPU work: processes, or
#      use libraries that release the GIL (numpy, PyTorch, most C
#      extensions).
#
# 3. What happens if you do CPU work inside an asyncio coroutine?
#    - The whole event loop freezes. asyncio is single-threaded and
#      cooperative: no preemption. A 100ms CPU call blocks every
#      other coroutine for 100ms. Fix: run_in_executor / to_thread
#      for small CPU work, or move to a process pool.
#
# 4. How do processes communicate? What's the trade-off?
#    - Separate memory spaces. Communication via pipes/queues/
#      pickling (slow-ish, but zero shared-state bugs). Startup
#      cost ~10-100ms per process. Best for coarse-grained CPU
#      parallelism, not millions of tiny tasks.
# ------------------------------------------------------------------