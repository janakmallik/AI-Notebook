"""
Skill 02a - Running SQL from Python with psycopg (not SQLAlchemy yet).

Key concepts:
- One connection, one cursor, one result.
- Parameterized queries: ALWAYS pass values via `%s`, never f-string.
  f-strings = SQL injection.
- Committing: a connection is a transaction by default — you must commit.
"""

import os
import psycopg

CONN = os.environ.get(
    "AINOTEBOOK_DB",
    "postgresql://postgres:postgres@localhost:5432/ainotebook",
)


def connect() -> psycopg.Connection:
    return psycopg.connect(CONN, autocommit=False)


def insert_run(conn: psycopg.Connection, model_name: str, metric: str, score: float) -> int:
    """Parameterized insert. Returns the new row id."""
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM models WHERE name = %s", (model_name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"model {model_name!r} not found")
        model_id = row[0]
        cur.execute(
            "INSERT INTO eval_runs (model_id, metric, score) VALUES (%s, %s, %s) RETURNING id",
            (model_id, metric, score),
        )
        new_id = cur.fetchone()[0]
    conn.commit()          # you must commit — otherwise it rolls back on close
    return new_id


def top_score(conn: psycopg.Connection, metric: str) -> tuple[str, float] | None:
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
        return cur.fetchone()


if __name__ == "__main__":
    with connect() as conn:
        rid = insert_run(conn, "rag-v1", "recall", 0.760)
        print("inserted run id:", rid)
        print("top recall:", top_score(conn, "recall"))


# ------------------------------------------------------------------
# Interview questions (Skill 02a)
#
# 1. WHERE vs HAVING?
#    - WHERE filters rows before grouping.
#    - HAVING filters groups after aggregation.
#    - You can't put an aggregate in WHERE (AVG(score) > 0.8) — that
#      must be HAVING.
#
# 2. What's the difference between INNER JOIN, LEFT JOIN, and "anti-join"?
#    - INNER: only matching rows on both sides.
#    - LEFT: all left rows, NULLs where right doesn't match.
#    - Anti-join: LEFT JOIN + WHERE right.id IS NULL — "find rows in
#      A with no match in B".
#
# 3. Why is `%s` safer than f-string interpolation in SQL?
#    - %s sends the value separately from the query text (parameterized
#      query / prepared statement). The database treats it strictly as
#      data, never as SQL. f-string concatenation lets an attacker
#      inject `'; DROP TABLE ...` — SQL injection.
#
# 4. What does "commit" mean in psycopg?
#    - psycopg opens an implicit transaction on first statement in a
#      connection. Changes are not visible to other sessions and not
#      durable on disk until you call conn.commit(). Without commit,
#      closing the connection rolls back.
#
# 5. ROW_NUMBER vs DISTINCT ON — when use which?
#    - DISTINCT ON is Postgres-specific, terse, keeps "first row per
#      group" — great for "latest per key".
#    - ROW_NUMBER() is standard SQL, works everywhere, more flexible
#      (RANK vs DENSE_RANK vs ROW_NUMBER have different tie behaviors).
#      Interview-safe answer: window functions are the portable one.
# ------------------------------------------------------------------