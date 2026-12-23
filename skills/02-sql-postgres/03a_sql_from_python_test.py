import sys
from pathlib import Path
from importlib import import_module

sys.path.insert(0, str(Path(__file__).parent))
mod = import_module("02a_sql_from_python")


def test_insert_and_read_top():
    with mod.connect() as conn:
        before = mod.top_score(conn, "recall")
        rid = mod.insert_run(conn, "rag-v2", "recall", 0.999)
        after = mod.top_score(conn, "recall")
        assert after == ("rag-v2", 0.999)
        assert rid > 0
    # (Clean up: delete the row so repeated runs don't pollute)
    with mod.connect() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM eval_runs WHERE score = 0.999")
        conn.commit()


def test_injection_via_parameter_is_safe():
    """Passing a malicious string via %s should be treated as data, not SQL."""
    with mod.connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT name FROM models WHERE name = %s",
                ("'; DROP TABLE models; --",),
            )
            assert cur.fetchone() is None
        # Table still exists
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM models")
            assert cur.fetchone()[0] >= 1