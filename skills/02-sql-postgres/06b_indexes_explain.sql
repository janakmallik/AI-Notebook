-- Skill 02b - Indexes and EXPLAIN.
-- Run via: docker exec -i ai-notebook-pg psql -U postgres -d ainotebook < this_file
-- Or paste chunks into `psql`.

-- Setup: a bigger table so plans are visible (50k rows).
DROP TABLE IF EXISTS big_runs;
CREATE TABLE big_runs (
    id        SERIAL PRIMARY KEY,
    model_id  INTEGER NOT NULL,
    metric    TEXT NOT NULL,
    score     DOUBLE PRECISION NOT NULL,
    ran_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO big_runs (model_id, metric, score)
SELECT
    (random() * 10)::int,
    (ARRAY['recall','precision','faithfulness'])[1 + (random() * 2)::int],
    random()
FROM generate_series(1, 50000);

-- ================================================================
-- Q1. Look at a seq scan — 50k rows, no index yet.
-- ================================================================
EXPLAIN ANALYZE
SELECT * FROM big_runs WHERE metric = 'recall';

-- ================================================================
-- Q2. Add an index on `metric`. Now re-run the same query.
--     Expect: plan flips to "Index Scan" (or "Bitmap Index Scan").
--     ANALYZE updates planner statistics so it chooses the index.
-- ================================================================
CREATE INDEX idx_big_runs_metric ON big_runs (metric);
ANALYZE big_runs;

EXPLAIN ANALYZE
SELECT * FROM big_runs WHERE metric = 'recall';

-- ================================================================
-- Q3. Composite index — index on (model_id, ran_at DESC).
--     Useful for "latest run for a given model".
--     Rule: leftmost column first. Query must filter by model_id
--     to use this index usefully.
-- ================================================================
CREATE INDEX idx_big_runs_model_ran_at ON big_runs (model_id, ran_at DESC);
ANALYZE big_runs;

EXPLAIN ANALYZE
SELECT * FROM big_runs
WHERE model_id = 5
ORDER BY ran_at DESC
LIMIT 1;

-- ================================================================
-- Q4. When an index is NOT used.
--     - Query returns a large fraction of the table (planner picks
--       seq scan — cheaper than random index lookups).
--     - Function on the column: WHERE lower(metric) = 'recall'
--       defeats a plain index on `metric` (need expression index).
--     - Leading wildcard: WHERE metric LIKE '%call%' defeats B-tree.
-- ================================================================
EXPLAIN ANALYZE
SELECT * FROM big_runs WHERE score > 0.0;      -- ~all rows -> seq scan expected

EXPLAIN ANALYZE
SELECT * FROM big_runs WHERE lower(metric) = 'recall';  -- index NOT used

-- Expression index fixes it:
CREATE INDEX idx_big_runs_metric_lower ON big_runs (lower(metric));
ANALYZE big_runs;
EXPLAIN ANALYZE
SELECT * FROM big_runs WHERE lower(metric) = 'recall';  -- now uses index


-- ------------------------------------------------------------------
-- Interview questions (Skill 02b)
--
-- 1. What does EXPLAIN show? EXPLAIN ANALYZE?
--    - EXPLAIN: planned execution plan (Seq Scan, Index Scan, costs
--      in planner units). Does NOT run the query.
--    - EXPLAIN ANALYZE: actually runs it, adds actual time/rows/loops
--      per node. Real profiling. Careful with INSERT/UPDATE/DELETE —
--      ANALYZE really executes.
--
-- 2. Seq scan vs Index scan — when does the planner pick which?
--    - Seq scan: reads whole table sequentially, cheap per page,
--      reads everything.
--    - Index scan: walks B-tree, fetches heap rows by pointer
--      (random I/O). Good when filter is selective.
--    - Rough rule: if the query returns a large fraction of the
--      table (>10-20%), planner prefers seq scan.
--
-- 3. Why does composite index (a, b) NOT help a query filtering
--    only on b?
--    - B-tree orders by leftmost column first. Filtering only b
--      means no usable prefix -> planner picks seq scan.
--      "Leftmost prefix rule": query must include `a` to use index.
--
-- 4. Why does `WHERE lower(metric) = 'recall'` skip a plain index
--    on `metric`?
--    - Index stores raw `metric` values. `lower(metric)` is derived
--      — planner can't use the plain index. Fix: expression index
--      on `lower(metric)`.
--
-- 5. When is an index NOT helpful (or harmful)?
--    - Low selectivity (returns most rows).
--    - Leading wildcard LIKE '%x%' with B-tree.
--    - Tiny tables (planner never picks).
--    - Every extra index slows writes (INSERT/UPDATE maintain it).
-- ------------------------------------------------------------------