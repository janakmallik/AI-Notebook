"""
Skill 01d - Concurrency models: threads vs processes vs asyncio (lesson module).

Interview question:
  "Your agent makes 10 parallel LLM calls. Which concurrency model and why?"

Three models, three answers:
  1. threads   -> I/O-bound. Preemptive (OS schedules). Shared memory.
                  GIL blocks CPU speedup (GIL released during I/O/sleep).
  2. processes -> CPU-bound. True parallelism. Separate memory (pickled).
                  Expensive to spawn (~ms each).
  3. asyncio   -> I/O-bound, single-thread, cooperative scheduling.
                  Cheapest. Everything must be async-aware.
                  One blocking CPU call freezes the whole loop.

Rule of thumb:
  I/O-bound + many tasks -> asyncio (best) or threads (simpler)
  CPU-bound + many tasks -> processes (or native / GPU)

Run:  python 15d_detailed_concurrency.py
"""

from __future__ import annotations

import asyncio
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor


# ---------------------------------------------------------------------------
# Workload A: I/O-bound — "wait for network" (simulated by sleep)
# time.sleep RELEASES the GIL while waiting -> threads DO help here.
# asyncio.sleep yields to the event loop -> same overlap, cheaper.
# ---------------------------------------------------------------------------

def io_task(i: int, delay: float = 0.1) -> int:
    time.sleep(delay)
    return i * i


async def io_task_async(i: int, delay: float = 0.1) -> int:
    await asyncio.sleep(delay)
    return i * i


# ---------------------------------------------------------------------------
# Workload B: CPU-bound — pure Python math in a loop.
# Holds the GIL the entire time -> threads CANNOT speed this up.
# ---------------------------------------------------------------------------

def cpu_task(n: int) -> int:
    total = 0
    for i in range(n):
        total += i * i
    return total


# ---------------------------------------------------------------------------
# 1. Sequential baseline
# ---------------------------------------------------------------------------

def run_sequential_io(n: int = 5) -> list[int]:
    return [io_task(i) for i in range(n)]


def run_sequential_cpu(n: int = 5, work: int = 5_000_000) -> list[int]:
    return [cpu_task(work) for _ in range(n)]


# ---------------------------------------------------------------------------
# 2. Threads — ThreadPoolExecutor + ex.map
#    .map(fn, iterable) runs fn on each item across the pool, results in order.
#    `with` shuts down the pool on exit (same context-manager protocol).
# ---------------------------------------------------------------------------

def run_threads_io(n: int = 5) -> list[int]:
    with ThreadPoolExecutor(max_workers=n) as ex:
        return list(ex.map(io_task, range(n)))


def run_threads_cpu(n: int = 5, work: int = 5_000_000) -> list[int]:
    with ThreadPoolExecutor(max_workers=n) as ex:
        return list(ex.map(cpu_task, [work] * n))


# ---------------------------------------------------------------------------
# 3. Processes — same API, one word changed.
#    Each process has its OWN GIL -> true CPU parallelism.
#    Arguments/results are pickled; cpu_task is top-level so it pickles fine.
# ---------------------------------------------------------------------------

def run_processes_cpu(n: int = 5, work: int = 5_000_000) -> list[int]:
    with ProcessPoolExecutor(max_workers=n) as ex:
        return list(ex.map(cpu_task, [work] * n))


# ---------------------------------------------------------------------------
# 4. Asyncio — cheapest I/O concurrency.
#    *[...] unpacks a list of coroutine objects into gather(...) positionals.
# ---------------------------------------------------------------------------

async def _gather_io(n: int = 5) -> list[int]:
    return await asyncio.gather(*[io_task_async(i) for i in range(n)])


def run_asyncio_io(n: int = 5) -> list[int]:
    return asyncio.run(_gather_io(n))


# ---------------------------------------------------------------------------
# 5. The GIL trap — a blocking CPU call inside async freezes the whole loop.
#    Fix in real code: await asyncio.to_thread(cpu_task, ...) or run_in_executor.
# ---------------------------------------------------------------------------

async def blocking_cpu_inside_async() -> tuple[float, float]:
    t0 = time.perf_counter()
    cpu_task(1_000_000)            # no await -> loop is frozen this whole time
    return time.perf_counter() - t0, 0.0


# ---------------------------------------------------------------------------
# DEMO (timings will vary by machine; the RATIOS are what matter)
# ---------------------------------------------------------------------------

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