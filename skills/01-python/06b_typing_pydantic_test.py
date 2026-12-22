import sys, time
import asyncio
from pathlib import Path
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).parent))
from importlib import import_module

mod = import_module("05b_typing_pydantic")

EvalConfig = mod.EvalConfig
run_sequential = mod.run_sequential
run_concurrent = mod.run_concurrent
use_retriever = mod.use_retriever
DummyRetriever = mod.DummyRetriever


def test_type_hint_not_enforced_at_runtime():
    # Runtime does NOT check type hints.
    assert mod.greet(123, 2) == "hi 123 hi 123"


def test_pydantic_valid_config():
    c = EvalConfig(name="rag-v1", metric="recall", threshold=0.85)
    assert c.name == "rag-v1"
    assert c.tags == []


def test_pydantic_rejects_bad_metric():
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
    t0 = time.perf_counter()
    asyncio.run(run_sequential())
    t_seq = time.perf_counter() - t0

    t0 = time.perf_counter()
    asyncio.run(run_concurrent())
    t_conc = time.perf_counter() - t0

    # sequential ~0.2s, concurrent ~0.1s -> concurrent must be clearly faster
    assert t_conc < t_seq * 0.75


def test_protocol_structural_typing():
    r = DummyRetriever()
    assert use_retriever(r, "hello") == ["doc0", "doc1", "doc2"]
