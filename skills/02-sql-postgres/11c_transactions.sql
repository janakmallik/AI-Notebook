-- Skill 02c - Transactions, ACID, isolation levels.
--
-- This file is partly interactive — open TWO psql sessions side by side
-- and run the paired queries. Reading about isolation is useless; you
-- need to watch one session not see the other's commit.
--
--   Terminal A: docker exec -it ai-notebook-pg psql -U postgres -d ainotebook
--   Terminal B: docker exec -it ai-notebook-pg psql -U postgres -d ainotebook
--
-- Then follow the scenarios below.

-- ================================================================
-- Setup: a tiny "accounts" table (money transfer is the classic
-- atomicity example — debit + credit must both happen, or neither).
-- ================================================================
DROP TABLE IF EXISTS accounts;
CREATE TABLE accounts (
    id      INTEGER PRIMARY KEY,
    owner   TEXT NOT NULL,
    balance INTEGER NOT NULL CHECK (balance >= 0)
);

INSERT INTO accounts (id, owner, balance) VALUES
    (1, 'alice', 100),
    (2, 'bob',   100);

-- ================================================================
-- SCENARIO 1 — ATOMICITY
-- A transfer must debit one account and credit another. If the
-- process dies between the two, the whole thing must roll back.
-- ================================================================
-- In Terminal A:
--   BEGIN;
--   UPDATE accounts SET balance = balance - 50 WHERE id = 1;
--   UPDATE accounts SET balance = balance + 50 WHERE id = 2;
--   COMMIT;
--   SELECT * FROM accounts;      -- alice=50, bob=150
--
-- Now try it with a ROLLBACK instead of COMMIT — both updates vanish.
--   BEGIN;
--   UPDATE accounts SET balance = balance - 10 WHERE id = 1;
--   ROLLBACK;
--   SELECT * FROM accounts;      -- unchanged

-- ================================================================
-- SCENARIO 2 — ISOLATION: read committed (Postgres default)
-- Terminal B will see Terminal A's committed changes, but not
-- A's uncommitted changes.
-- ================================================================
-- Terminal A: BEGIN;
--             UPDATE accounts SET balance = 999 WHERE id = 1;   (do not commit yet)
-- Terminal B: SELECT * FROM accounts WHERE id = 1;             -- still 50 -> uncommitted invisible
-- Terminal A: COMMIT;
-- Terminal B: SELECT * FROM accounts WHERE id = 1;             -- now 999 -> visible after commit

-- ================================================================
-- SCENARIO 3 — REPEATABLE READ
-- Terminal B starts REPEATABLE READ. After that, even if A commits
-- new data, B keeps seeing the same snapshot.
-- ================================================================
-- Terminal B:
--   BEGIN ISOLATION LEVEL REPEATABLE READ;
--   SELECT balance FROM accounts WHERE id = 1;    -- snapshot: 999
-- Terminal A: UPDATE accounts SET balance = 777 WHERE id = 1; COMMIT;
-- Terminal B: SELECT balance FROM accounts WHERE id = 1;    -- still 999
-- Terminal B: COMMIT;
--
-- Under READ COMMITTED, B would see 777 in that second SELECT.

-- ================================================================
-- SCENARIO 4 — SERIALIZABLE
-- Strongest isolation. Postgres uses SSI (serializable snapshot
-- isolation). Conflicting concurrent transactions may be aborted
-- with "could not serialize access" — retry is the caller's job.
-- ================================================================
-- Terminal A: BEGIN ISOLATION LEVEL SERIALIZABLE;
--             SELECT balance FROM accounts WHERE id = 1;   -- 777
-- Terminal B: BEGIN ISOLATION LEVEL SERIALIZABLE;
--             SELECT balance FROM accounts WHERE id = 1;   -- 777
-- Terminal A: UPDATE accounts SET balance = balance - 10 WHERE id = 1; COMMIT;
-- Terminal B: UPDATE accounts SET balance = balance - 20 WHERE id = 1;   -- error: could not serialize
-- Terminal B: ROLLBACK;

-- ================================================================
-- SCENARIO 5 — WHY THE CHECK CONSTRAINT MATTERS IN A TRANSFER
-- If your code forgets "balance >= 0" and races, you get negative
-- balances. The constraint makes the database refuse — that's why
-- you put invariants in the DB, not just in application code.
-- ================================================================
-- BEGIN;
-- UPDATE accounts SET balance = balance - 10000 WHERE id = 1;   -- CHECK fails -> abort
-- ROLLBACK;


-- ------------------------------------------------------------------
-- Interview questions (Skill 02c)
--
-- 1. What does ACID stand for and what's an example of each?
--    - Atomicity: a transaction either fully happens or doesn't.
--      (transfer: debit + credit both or neither)
--    - Consistency: DB invariants hold before & after — CHECK
--      constraints, foreign keys. NOT "consistency" in the CAP sense.
--    - Isolation: concurrent txns can't see each other's
--      intermediate states (see levels below).
--    - Durability: once committed, survives crashes (WAL —
--      write-ahead log).
--
-- 2. Postgres default isolation level, and what are the four
--    standard ones?
--    - Postgres default: READ COMMITTED.
--    - ANSI levels: READ UNCOMMITTED < READ COMMITTED <
--      REPEATABLE READ < SERIALIZABLE.
--    - Postgres skips READ UNCOMMITTED (it behaves like READ COMMITTED).
--    - Higher = safer but slower (more conflicts abort).
--
-- 3. What's a dirty read? Non-repeatable read? Phantom read?
--    - Dirty read: reading another txn's UNCOMMITTED data.
--      (READ UNCOMMITTED allows; Postgres doesn't permit it.)
--    - Non-repeatable read: re-reading the same row gives different
--      value because another txn committed in between. READ
--      COMMITTED allows; REPEATABLE READ prevents.
--    - Phantom read: re-running a range query gives different ROWS
--      because rows were inserted/deleted. REPEATABLE READ (Postgres)
--      prevents.
--
-- 4. Under SERIALIZABLE, why can transactions fail with
--    "could not serialize access"?
--    - Postgres implements SERIALIZABLE via SSI (serializable
--      snapshot isolation). When two concurrent txns would create
--      a serialization cycle, one is aborted at commit. The caller
--      must retry. SERIALIZABLE means "as if txns ran one at a
--      time" — not "they always succeed."
--
-- 5. Why keep invariants like "balance >= 0" in a DB CHECK
--    constraint, not just in Python?
--    - Concurrency: two Python processes racing on the same row can
--      both pass a Python-side check before either writes. The DB
--      constraint is checked at the row write inside the txn, so
--      whichever commits second fails. The DB is the only place
--      that sees all writers.
-- ------------------------------------------------------------------