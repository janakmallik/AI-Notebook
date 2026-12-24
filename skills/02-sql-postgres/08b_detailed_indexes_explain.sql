-- Skill 02b - Indexes and EXPLAIN (detailed setup + queries).
-- Run via: docker exec -i ai-notebook-pg psql -U postgres -d ainotebook < 08b_detailed_indexes_explain.sql
-- Or paste chunks into `psql`.
--
-- What this builds:
--   big_runs: 50k rows so EXPLAIN plans are meaningful
--   idx_big_runs_metric            (plain index)
--   idx_big_runs_model_ran_at      (composite: model_id, ran_at DESC)
--   idx_big_runs_metric_lower      (expression index: lower(metric))
-- Then EXPLAIN ANALYZE demos show when each is (not) used.

-- ---------------------------------------------------------------------------
-- Setup: drop + recreate big_runs with 50k random rows.
-- ---------------------------------------------------------------------------
DROP TABLE IF EXISTS big_runs;

CREATE TABLE big_runs (
    id        SERIAL PRIMARY KEY,
    model_id  INTEGER NOT NULL,
    metric    TEXT NOT NULL,
    score     DOUBLE PRECISION NOT NULL,
    ran_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Insert 50k rows via generate_series (a set-returning function).
-- ARRAY[...] indexed with [1 + (random()*2)::int] picks one of 3 metrics
-- (Postgres arrays are 1-indexed).
INSERT INTO big_runs (model_id, metric, score)
SELECT
    (random() * 10)::int,
    (ARRAY['recall','precision','faithfulness'])[1 + (random() * 2)::int],
    random()
FROM generate_series(1, 50000);

-- ---------------------------------------------------------------------------
-- Q1. Baseline — no index on metric yet. Expect Seq Scan.
-- EXPLAIN ANALYZE = actually runs the query and shows estimates + real times.
-- ---------------------------------------------------------------------------
EXPLAIN ANALYZE
SELECT * FROM big_runs WHERE metric = 'recall';

-- ---------------------------------------------------------------------------
-- Q2. Add a plain index on metric, then ANALYZE to refresh planner stats.
-- Without ANALYZE the planner may still pick Seq Scan (it doesn't know
-- selectivity of the new index yet).
-- Expect: Index Scan / Bitmap Index Scan.
-- ---------------------------------------------------------------------------
CREATE INDEX idx_big_runs_metric ON big_runs (metric);
ANALYZE big_runs;

EXPLAIN ANALYZE
SELECT * FROM big_runs WHERE metric = 'recall';

-- ---------------------------------------------------------------------------
-- Q3. Composite index (model_id, ran_at DESC).
-- LEFT-MOST COLUMN RULE: query must constrain model_id to seek this index.
-- DESC in the index means `ORDER BY ran_at DESC` needs NO Sort node.
-- ---------------------------------------------------------------------------
CREATE INDEX idx_big_runs_model_ran_at ON big_runs (model_id, ran_at DESC);
ANALYZE big_runs;

EXPLAIN ANALYZE
SELECT * FROM big_runs
WHERE model_id = 5
ORDER BY ran_at DESC
LIMIT 1;

-- ---------------------------------------------------------------------------
-- Q4a. High selectivity -> planner picks Seq Scan even with an index.
-- WHERE score > 0.0 matches ~all rows; seq scan is cheaper than random I/O.
-- ---------------------------------------------------------------------------
EXPLAIN ANALYZE
SELECT * FROM big_runs WHERE score > 0.0;

-- ---------------------------------------------------------------------------
-- Q4b. Function on the column -> plain index on `metric` is NOT used.
-- The index stores metric values, not lower(metric) values.
-- ---------------------------------------------------------------------------
EXPLAIN ANALYZE
SELECT * FROM big_runs WHERE lower(metric) = 'recall';

-- ---------------------------------------------------------------------------
-- Q4c. Fix: expression index on lower(metric). Now the query uses it.
-- ---------------------------------------------------------------------------
CREATE INDEX idx_big_runs_metric_lower ON big_runs (lower(metric));
ANALYZE big_runs;

EXPLAIN ANALYZE
SELECT * FROM big_runs WHERE lower(metric) = 'recall';