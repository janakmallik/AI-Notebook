"""
Skill 02b - Small Python helpers for inspecting Postgres query plans.

The point of this module: give the tests one place to get a connection and
one `_explain(conn, sql) -> str` helper. `EXPLAIN` (no ANALYZE) returns the
plan text without running the query — cheap, read-only, safe for tests.

Assumes:
  - Postgres is running (Docker container)
  - 08b_detailed_indexes_explain.sql has been applied (big_runs + indexes exist)

Run:  python 09b_detailed_sql_helpers.py
"""

from __future__ import annotations

import os
import psycopg

CONN = os.environ.get(
    "AINOTEBOOK_DB",
    "postgresql://postgres:postgres@localhost:5432/ainotebook",
)


def connect() -> psycopg.Connection:
    return psycopg.connect(CONN, autocommit=False)


def explain(conn: psycopg.Connection, query: str) -> str:
    """Run EXPLAIN <query> and return the plan as one newline-joined string."""
    with conn.cursor() as cur:
        # EXPLAIN (not ANALYZE): estimated plan, no execution, read-only.
        cur.execute("EXPLAIN " + query)
        # EXPLAIN returns one row per plan line -> join into one string.
        return "\n".join(row[0] for row in cur.fetchall())


def plan_uses_index(plan: str) -> bool:
    """True if the plan mentions any index-based access path."""
    # Index Scan, Index Only Scan, Bitmap Index Scan all contain "Index".
    return "Index" in plan or "Bitmap" in plan


if __name__ == "__main__":
    with connect() as conn:
        for label, q in [
            ("metric = 'recall'", "SELECT * FROM big_runs WHERE metric = 'recall'"),
            ("model+order", "SELECT * FROM big_runs WHERE model_id = 5 ORDER BY ran_at DESC LIMIT 1"),
            ("lower(metric)", "SELECT * FROM big_runs WHERE lower(metric) = 'recall'"),
        ]:
            plan = explain(conn, q)
            first_line = plan.splitlines()[0] if plan else ""
            print(f"[{label}] {first_line}")