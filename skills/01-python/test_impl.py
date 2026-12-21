import sys
import io
import contextlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from impl import batches, section, slow_square, EvalResult


def test_slow_square_returns_value():
    assert slow_square(5) == 25


def test_batches_chunks_correctly():
    result = list(batches([1, 2, 3, 4, 5], size=2))
    assert result == [[1, 2], [3, 4], [5]]


def test_batches_is_lazy():
    gen = batches([1, 2, 3], size=2)
    assert next(gen) == [1, 2]
    assert next(gen) == [3]


def test_section_cleanup_on_error():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            with section("boom"):
                raise RuntimeError("fail")
        except RuntimeError:
            pass
    out = buf.getvalue()
    assert "enter boom" in out
    assert "exit boom" in out


def test_eval_result_eq_and_repr():
    a = EvalResult(name="x", recall=0.9, precision=0.8)
    b = EvalResult(name="x", recall=0.9, precision=0.8)
    assert a == b
    assert "recall" in repr(a)
    assert a.tags == []


def test_mutable_default_is_per_instance():
    a = EvalResult(name="a", recall=0.5, precision=0.5)
    b = EvalResult(name="b", recall=0.5, precision=0.5)
    a.tags.append("t1")
    assert b.tags == []
