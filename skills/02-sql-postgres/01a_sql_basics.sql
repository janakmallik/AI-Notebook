-- Skill 02a - SQL basics that interviews probe
-- Run: psql -U postgres -d ainotebook -f 01a_sql_basics.sql

DROP TABLE IF EXISTS eval_runs;
DROP TABLE IF EXISTS models;

CREATE TABLE models (
    id          SERIAL PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE eval_runs (
    id          SERIAL PRIMARY KEY,
    model_id    INTEGER NOT NULL REFERENCES models(id) ON DELETE CASCADE,
    metric      TEXT NOT NULL,          -- 'recall' | 'precision' | 'faithfulness'
    score       DOUBLE PRECISION NOT NULL,
    ran_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Seed data
INSERT INTO models (name) VALUES ('rag-v1'), ('rag-v2'), ('agent-v1');

INSERT INTO eval_runs (model_id, metric, score) VALUES
    (1, 'recall',        0.750),
    (1, 'precision',     0.812),
    (1, 'faithfulness',  0.834),
    (2, 'recall',        0.958),
    (2, 'precision',     0.901),
    (2, 'faithfulness',  0.922),
    (3, 'recall',        0.810),
    (3, 'precision',     0.795),
    (3, 'faithfulness',  0.780),
    (3, 'recall',        0.845),   -- second run for agent-v1
    (3, 'recall',        0.871);   -- third run

-- ================================================================
-- Queries to run interactively — each one is an interview question
-- ================================================================

-- Q1. Best score per model (GROUP BY + aggregate)
SELECT m.name, MAX(e.score) AS best_score
FROM models m
JOIN eval_runs e ON e.model_id = m.id
GROUP BY m.name
ORDER BY best_score DESC;

-- Q2. Average recall per model, only models whose avg > 0.8
--     (GROUP BY + HAVING — HAVING filters groups, WHERE filters rows)
SELECT m.name, AVG(e.score) AS avg_recall
FROM models m
JOIN eval_runs e ON e.model_id = m.id
WHERE e.metric = 'recall'
GROUP BY m.name
HAVING AVG(e.score) > 0.8
ORDER BY avg_recall DESC;

-- Q3. Models with NO eval_runs (LEFT JOIN + IS NULL pattern)
SELECT m.name
FROM models m
LEFT JOIN eval_runs e ON e.model_id = m.id
WHERE e.id IS NULL;

-- Q4. Latest score per (model, metric) — window function
--     ROW_NUMBER() over a partition, keep the top row.
SELECT *
FROM (
    SELECT
        m.name,
        e.metric,
        e.score,
        e.ran_at,
        ROW_NUMBER() OVER (PARTITION BY m.id, e.metric ORDER BY e.ran_at DESC) AS rn
    FROM eval_runs e
    JOIN models m ON m.id = e.model_id
) t
WHERE rn = 1
ORDER BY name, metric;

-- Q5. Same, but using DISTINCT ON (Postgres-specific, cleaner)
SELECT DISTINCT ON (m.name, e.metric)
    m.name, e.metric, e.score, e.ran_at
FROM eval_runs e
JOIN models m ON m.id = e.model_id
ORDER BY m.name, e.metric, e.ran_at DESC;