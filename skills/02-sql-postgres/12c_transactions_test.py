"""
Skill 02c - Testing transaction semantics from Python.

Run this file directly to see what a transaction does end-to-end.
The tests verify a few invariants your code should rely on.
"""

import os
import sys
from pathlib import Path
from importlib import import_module

sys.path.insert(0, str(Path(__file__).parent))
mod02a = import_module("02a_sql_from_python")
import psycopg

CONN_STR = os.environ.get(
    "AINOTEBOOK_DB",
    "postgresql://postgres:postgres@localhost:5432/ainotebook",
)


def _reset_accounts():
    with psycopg.connect(CONN_STR) as conn:
        with conn.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS accounts")
            cur.execute(
                """
                CREATE TABLE accounts (
                    id INTEGER PRIMARY KEY,
                    owner TEXT NOT NULL,
                    balance INTEGER NOT NULL CHECK (balance >= 0)
                )
                """
            )
            cur.execute(
                "INSERT INTO accounts (id, owner, balance) VALUES (1,'alice',100),(2,'bob',100)"
            )
        conn.commit()


def _balances(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT id, balance FROM accounts ORDER BY id")
        return dict(cur.fetchall())


def test_transfer_commits_atomically():
    _reset_accounts()
    with psycopg.connect(CONN_STR) as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE accounts SET balance = balance - 50 WHERE id = 1")
            cur.execute("UPDATE accounts SET balance = balance + 50 WHERE id = 2")
        conn.commit()
        assert _balances(conn) == {1: 50, 2: 150}


def test_rollback_discards_changes():
    _reset_accounts()
    with psycopg.connect(CONN_STR) as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE accounts SET balance = balance - 10 WHERE id = 1")
        conn.rollback()
        assert _balances(conn) == {1: 100, 2: 100}


def test_uncommitted_changes_are_invisible_to_other_connection():
    _reset_accounts()
    a = psycopg.connect(CONN_STR)
    b = psycopg.connect(CONN_STR)
    try:
        with a.cursor() as cur:
            cur.execute("UPDATE accounts SET balance = 999 WHERE id = 1")
        # not committed yet — b must see 100
        with b.cursor() as cur:
            cur.execute("SELECT balance FROM accounts WHERE id = 1")
            assert cur.fetchone()[0] == 100
        a.commit()
        with b.cursor() as cur:
            cur.execute("SELECT balance FROM accounts WHERE id = 1")
            assert cur.fetchone()[0] == 999
    finally:
        a.close()
        b.close()


def test_repeatable_read_holds_snapshot():
    _reset_accounts()
    b = psycopg.connect(CONN_STR)
    a = psycopg.connect(CONN_STR)
    try:
        with b.cursor() as cur:
            cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
            cur.execute("SELECT balance FROM accounts WHERE id = 1")
            first = cur.fetchone()[0]
        # a modifies and commits
        with a.cursor() as cur:
            cur.execute("UPDATE accounts SET balance = 777 WHERE id = 1")
        a.commit()
        # b still sees the snapshot
        with b.cursor() as cur:
            cur.execute("SELECT balance FROM accounts WHERE id = 1")
            assert cur.fetchone()[0] == first == 100
        b.commit()
    finally:
        a.close()
        b.close()


def test_check_constraint_blocks_negative_balance():
    _reset_accounts()
    with psycopg.connect(CONN_STR) as conn:
        try:
            with conn.cursor() as cur:
                cur.execute("UPDATE accounts SET balance = -5 WHERE id = 1")
            conn.commit()
            assert False, "should have raised CheckViolation"
        except psycopg.errors.CheckViolation:
            conn.rollback()

# run: docker exec -i ai-notebook-pg psql -U postgres -d ainotebook < ~/AI-Notebook/skills/02-sql-postgres/11c_transactions.sql
# run: cd ~/AI-Notebook/skills/02-sql-postgres
# pytest 12c_transactions_test.py -v