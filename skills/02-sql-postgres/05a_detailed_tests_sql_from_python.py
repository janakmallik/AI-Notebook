"""
Skill 02a - Tests for the psycopg module.

Covers:
  - parameterized insert returns a new id
  - the inserted row is visible (commit worked)
  - unknown model raises ValueError
  - top_score returns the max (name, score) or None for unknown metric
  - parameterization: a malicious-looking string is treated as a value,
    not SQL (proves we're not f-string interpolating)

Requires:
  - Postgres running (Docker container from setup)
  - schema from 01a_sql_basics.sql loaded
  - env AINOTEBOOK_DB or the default local DSN

Run:  python 04a_detailed_tests_sql_from_python.py
      or  pytest 04a_detailed_tests_sql_from_python.py -v
"""

from __future__ import annotations

import sys
import uuid
from importlib import import_module
from pathlib import Path

import psycopg

# Filename starts with a digit -> import_module with a string name.
sys.path.insert(0, str(Path(__file__).parent))
mod = import_module("04a_detailed_sql_from_python")

connect = mod.connect
insert_run = mod.insert_run
top_score = mod.top_score


# ---------------------------------------------------------------------------
# Tests share a connection-per-test via a tiny helper (no pytest fixture so
# the file also runs with the manual runner at the bottom).
# ---------------------------------------------------------------------------

def _cleanup(conn: psycopg.Connection, ids: list[int]) -> None:
    """Delete test-created eval_runs rows so re-runs stay idempotent."""
    if not ids:
        return
    with conn.cursor() as cur:
        cur.execute("DELETE FROM eval_runs WHERE id = ANY(%s)", (ids,))
    conn.commit()


def test_insert_returns_new_id_and_commits():
    with connect() as conn:
        # unique score so we can find the row unambiguously later
        marker = 0.1234
        rid = insert_run(conn, "rag-v1", "recall", marker)
        assert isinstance(rid, int) and rid > 0

        # separate connection sees the row -> insert_run committed
        with connect() as conn2:
            with conn2.cursor() as cur:
                cur.execute(
                    "SELECT score FROM eval_runs WHERE id = %s", (rid,)
                )
                row = cur.fetchone()
        assert row is not None and abs(row[0] - marker) < 1e-9

        _cleanup(conn, [rid])


def test_insert_unknown_model_raises():
    with connect() as conn:
        try:
            insert_run(conn, "does-not-exist-xyz", "recall", 0.5)
            assert False, "expected ValueError"
        except ValueError as e:
            assert "not found" in str(e)


def test_top_score_returns_max():
    with connect() as conn:
        # rag-v2 has recall 0.958 in the seed data; that's the current top.
        result = top_score(conn, "recall")
        assert result is not None
        name, score = result
        assert name == "rag-v2"
        assert abs(score - 0.958) < 1e-9


def test_top_score_unknown_metric_returns_none():
    with connect() as conn:
        assert top_score(conn, "no_such_metric_xyz") is None


def test_parameterization_blocks_injection():
    """A malicious model_name must be treated as a value, not SQL."""
    with connect() as conn:
        evil = "'; DROP TABLE eval_runs; --"
        try:
            insert_run(conn, evil, "recall", 0.5)
            assert False, "expected ValueError (unknown model)"
        except ValueError:
            pass
        # Table still exists -> injection did NOT execute.
        with conn.cursor() as cur:
            cur.execute("SELECT to_regclass('public.eval_runs')")
            assert cur.fetchone()[0] is not None


# ---------------------------------------------------------------------------
# Manual runner (so `python 04a_...py` works without pytest)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print(f"PASS {t.__name__}")
    print(f"\n{len(tests)} passed")