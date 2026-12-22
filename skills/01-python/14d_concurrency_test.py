import sys
from pathlib import Path
from importlib import import_module

sys.path.insert(0, str(Path(__file__).parent))
mod = import_module("13d_concurrency")

run_sequential_io = mod.run_sequential_io
run_threads_io = mod.run_threads_io
run_asyncio_io = mod.run_asyncio_io
run_sequential_cpu = mod.run_sequential_cpu
run_threads_cpu = mod.run_threads_cpu
run_processes_cpu = mod.run_processes_cpu


def _time(fn):
    import time

    t0 = time.perf_counter()
    fn()
    return time.perf_counter() - t0


def test_io_threads_faster_than_sequential():
    t_seq = _time(lambda: run_sequential_io(5))  # ~0.5s
    t_thr = _time(lambda: run_threads_io(5))  # ~0.1s
    assert t_thr < t_seq * 0.5, (
        f"threads should be clearly faster: seq={t_seq:.3f} thr={t_thr:.3f}"
    )


def test_io_asyncio_faster_than_sequential():
    t_seq = _time(lambda: run_sequential_io(5))
    t_asy = _time(lambda: run_asyncio_io(5))
    assert t_asy < t_seq * 0.5, (
        f"asyncio should be clearly faster: seq={t_seq:.3f} asy={t_asy:.3f}"
    )


def test_cpu_threads_not_much_faster_than_sequential():
    """GIL prevents true parallelism — threads won't beat sequential much."""
    t_seq = _time(lambda: run_sequential_cpu(3))
    t_thr = _time(lambda: run_threads_cpu(3))
    # threads should NOT beat sequential by 2x; generous bound to avoid flakiness
    assert t_thr > t_seq * 0.7, (
        f"threads unexpectedly fast for CPU: seq={t_seq:.3f} thr={t_thr:.3f}"
    )


def test_cpu_processes_faster_than_sequential():
    """Processes DO achieve parallelism — for CPU-bound work."""
    t_seq = _time(lambda: run_sequential_cpu(3))
    t_proc = _time(lambda: run_processes_cpu(3))
    assert t_proc < t_seq * 0.8, (
        f"processes should be faster for CPU: seq={t_seq:.3f} proc={t_proc:.3f}"
    )
