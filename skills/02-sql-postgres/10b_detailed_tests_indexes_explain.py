"""
Skill 02b - Tests for query plans (indexes + EXPLAIN).

Covers:
  - plain index on metric is used for `metric = 'recall'`
  - composite (model_id, ran_at DESC) serves "latest per model"
  - expression index lower(metric) is used when query wraps the column
  - `EXPLAIN` (not ANALYZE) is the right tool: cheap + read-only

Run:  pytest 10b_detailed_tests_indexes_explain.py -v
      or  python 10b_detailed_tests_indexes_explain.py
"""

from __future__ import annotations

import sys
from importlib import import_module
from pathlib import Path

# Filename starts with a digit -> import_module with a string name.
sys.path.insert(0, str(Path(__file__).parent))
mod = import_module("09b_detailed_sql_helpers")

connect = mod.connect
explain = mod.explain
plan_uses_index = mod.plan_uses_index


# ---------------------------------------------------------------------------
# Plain index on metric (created by 08b_...sql)
# ---------------------------------------------------------------------------

def test_metric_query_uses_index():
    with connect() as conn:
        plan = explain(conn, "SELECT * FROM big_runs WHERE metric = 'recall'")
        assert plan_uses_index(plan), f"expected an index plan, got:\n{plan}"


# ---------------------------------------------------------------------------
# Composite index (model_id, ran_at DESC) for "latest per model".
# Extra check: no explicit Sort node — the index's order satisfies ORDER BY.
# ---------------------------------------------------------------------------

def test_composite_index_serves_latest_per_model():
    with connect() as conn:
        plan = explain(
            conn,
            "SELECT * FROM big_runs WHERE model_id = 5 ORDER BY ran_at DESC LIMIT 1",
        )
        assert plan_uses_index(plan), f"expected index plan, got:\n{plan}"
        assert "Sort" not in plan, f"expected no Sort node, got:\n{plan}"


# ---------------------------------------------------------------------------
# Expression index: WHERE lower(metric) = ... -> uses idx_big_runs_metric_lower
# (plain index on metric CANNOT serve this query — function on the column)
# ---------------------------------------------------------------------------

def test_expression_index_used_for_lower_metric():
    with connect() as conn:
        plan = explain(conn, "SELECT * FROM big_runs WHERE lower(metric) = 'recall'")
        assert plan_uses_index(plan), f"expected expression-index plan, got:\n{plan}"


# ---------------------------------------------------------------------------
# Negative test: WHERE score > 0.0 matches ~all rows -> planner picks Seq Scan.
# This is the "high selectivity => index not worth it" case.
# ---------------------------------------------------------------------------

def test_low_selectivity_query_uses_seq_scan():
    with connect() as conn:
        plan = explain(conn, "SELECT * FROM big_runs WHERE score > 0.0")
        assert "Seq Scan" in plan, f"expected Seq Scan, got:\n{plan}"


# ---------------------------------------------------------------------------
# Manual runner
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print(f"PASS {t.__name__}")
    print(f"\n{len(tests)} passed")


# run: docker exec -i ai-notebook-pg psql -U postgres -d ainotebook < skills/02-sql-postgres/08b_detailed_indexes_explain.sql
# run: python skills/02-sql-postgres/09b_detailed_sql_helpers.py
# run: python skills/02-sql-postgres/10b_detailed_tests_indexes_explain.py
# or with pytest, run: pytest skills/02-sql-postgres/10b_detailed_tests_indexes_explain.py -v