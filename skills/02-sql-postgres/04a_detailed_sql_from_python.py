"""
Skill 02a - Running SQL from Python with psycopg (not SQLAlchemy yet).

Key concepts:
  - One connection, one cursor, one result.
  - Parameterized queries: ALWAYS pass values via `%s`, never f-string.
    f-strings = SQL injection.
  - Committing: a connection is a transaction by default — you must commit.
  - `RETURNING id` gets the auto-generated PK back from INSERT.
  - `with conn:` is a transaction boundary: commit on success, rollback on error.

Assumes the schema from 01a_sql_basics.sql is loaded in the `ainotebook` DB.

Run:  python 04a_detailed_sql_from_python.py
"""

from __future__ import annotations

import os
import psycopg

# DSN via env var (12-factor): override with AINOTEBOOK_DB if needed.
# Never hard-code credentials in code you ship — this default is local-dev only.
CONN = os.environ.get(
    "AINOTEBOOK_DB",
    "postgresql://postgres:postgres@localhost:5432/ainotebook",
)


def connect() -> psycopg.Connection:
    # autocommit=False = explicit transactions; you must conn.commit().
    return psycopg.connect(CONN, autocommit=False)


def insert_run(
    conn: psycopg.Connection,
    model_name: str,
    metric: str,
    score: float,
) -> int:
    """Parameterized insert. Returns the new eval_runs row id."""
    with conn.cursor() as cur:                 # cursor auto-closes on exit
        # Look up the model id by name. %s + tuple = parameterized (safe).
        cur.execute("SELECT id FROM models WHERE name = %s", (model_name,))
        row = cur.fetchone()                   # (id,) or None
        if row is None:
            raise ValueError(f"model {model_name!r} not found")
        model_id = row[0]

        # RETURNING id gives us the SERIAL-generated PK back in one round-trip.
        cur.execute(
            "INSERT INTO eval_runs (model_id, metric, score) "
            "VALUES (%s, %s, %s) RETURNING id",
            (model_id, metric, score),         # parameter tuple, never f-string
        )
        new_id = cur.fetchone()[0]

    conn.commit()                              # must commit, else rollback on close
    return new_id


def top_score(
    conn: psycopg.Connection,
    metric: str,
) -> tuple[str, float] | None:
    """Return (model_name, score) for the highest score of a metric, or None."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT m.name, e.score
            FROM eval_runs e JOIN models m ON m.id = e.model_id
            WHERE e.metric = %s
            ORDER BY e.score DESC
            LIMIT 1
            """,
            (metric,),
        )
        return cur.fetchone()                  # (name, score) or None


if __name__ == "__main__":
    # `with conn:` is a transaction boundary: commit on success, rollback on error.
    with connect() as conn:
        rid = insert_run(conn, "rag-v1", "recall", 0.760)
        print("inserted run id:", rid)
        print("top recall:", top_score(conn, "recall"))