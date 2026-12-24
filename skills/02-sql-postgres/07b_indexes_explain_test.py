import sys, os
from pathlib import Path
from importlib import import_module

sys.path.insert(0, str(Path(__file__).parent))
from importlib import import_module

# reuse connection helper from 02a
mod02a = import_module("02a_sql_from_python")


def _explain(conn, query: str) -> str:
    with conn.cursor() as cur:
        cur.execute("EXPLAIN " + query)
        return "\n".join(row[0] for row in cur.fetchall())


def test_metric_query_uses_index_after_create():
    with mod02a.connect() as conn:
        # index from the .sql file should already exist (run 06b first)
        plan = _explain(conn, "SELECT * FROM big_runs WHERE metric = 'recall'")
        assert "Index" in plan or "Bitmap" in plan, f"expected index plan, got:\n{plan}"


def test_composite_index_used_for_model_order_query():
    with mod02a.connect() as conn:
        plan = _explain(
            conn,
            "SELECT * FROM big_runs WHERE model_id = 5 ORDER BY ran_at DESC LIMIT 1",
        )
        assert "Index" in plan, f"expected index plan, got:\n{plan}"


def test_lower_function_defeats_plain_index_but_uses_expression_index():
    with mod02a.connect() as conn:
        plan = _explain(conn, "SELECT * FROM big_runs WHERE lower(metric) = 'recall'")
        # because we created idx_big_runs_metric_lower in the .sql file,
        # this query should use an index — assertion is "index used"
        assert "Index" in plan, f"expected expression-index plan, got:\n{plan}"