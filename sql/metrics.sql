-- Cross Cleanse product metrics (PostgreSQL)
-- Run these in your database's SQL editor (Neon: "SQL Editor"; Supabase: "SQL Editor").
-- Table: events(id, ts, event, session, value)
--   event   = quiz_start | quiz_step | quiz_complete | confidence_rating | product_click
--   session = random ID per visit (anonymous)
--   value   = quiz step number, rating (1-5) or product ID, depending on the event


-- 0. Sanity check: how many of each event have been recorded
SELECT event, COUNT(*) AS events, COUNT(DISTINCT session) AS sessions
FROM events
GROUP BY event
ORDER BY events DESC;


-- P1. Quiz completion rate: sessions that finished ÷ sessions that started
SELECT
  COUNT(DISTINCT session) FILTER (WHERE event = 'quiz_start')    AS started,
  COUNT(DISTINCT session) FILTER (WHERE event = 'quiz_complete') AS completed,
  ROUND(100.0 * COUNT(DISTINCT session) FILTER (WHERE event = 'quiz_complete')
        / NULLIF(COUNT(DISTINCT session) FILTER (WHERE event = 'quiz_start'), 0), 1) AS completion_pct
FROM events;


-- Drop-off funnel: how many sessions reached each quiz step
-- (step 1 = quiz_start; later steps come from quiz_step)
SELECT 1 AS step, COUNT(DISTINCT session) AS sessions
FROM events WHERE event = 'quiz_start'
UNION ALL
SELECT value::int AS step, COUNT(DISTINCT session)
FROM events WHERE event = 'quiz_step'
GROUP BY value
ORDER BY step;


-- P2. Average confidence rating (1-5)
SELECT ROUND(AVG(value::numeric), 2) AS avg_confidence,
       COUNT(*)                       AS ratings
FROM events
WHERE event = 'confidence_rating';


-- P3. Click-through: sessions that clicked a store link ÷ sessions that saw results
SELECT
  COUNT(DISTINCT session) FILTER (WHERE event = 'quiz_complete') AS saw_results,
  COUNT(DISTINCT session) FILTER (WHERE event = 'product_click') AS clicked,
  ROUND(100.0 * COUNT(DISTINCT session) FILTER (WHERE event = 'product_click')
        / NULLIF(COUNT(DISTINCT session) FILTER (WHERE event = 'quiz_complete'), 0), 1) AS click_through_pct
FROM events;


-- Most-clicked products (product IDs; look up names in data/products.json
-- and data/products_catalog.json)
SELECT value AS product_id, COUNT(*) AS clicks
FROM events
WHERE event = 'product_click'
GROUP BY value
ORDER BY clicks DESC
LIMIT 10;


-- Weekly trend: use for before/after comparisons when you ship a change (P5)
SELECT
  DATE_TRUNC('week', ts)::date                                   AS week,
  COUNT(DISTINCT session) FILTER (WHERE event = 'quiz_start')    AS started,
  COUNT(DISTINCT session) FILTER (WHERE event = 'quiz_complete') AS completed,
  ROUND(AVG(value::numeric) FILTER (WHERE event = 'confidence_rating'), 2) AS avg_confidence
FROM events
GROUP BY week
ORDER BY week;


-- ── A/B test: starter vs. full routine ─────────────────────────
-- Click-through by variant: of sessions that finished the quiz,
-- what share clicked at least one product?
WITH variant AS (
  SELECT session, MIN(value) AS variant FROM events WHERE event = 'variant' GROUP BY session
),
done AS (SELECT DISTINCT session FROM events WHERE event = 'quiz_complete'),
clicked AS (SELECT DISTINCT session FROM events WHERE event = 'product_click')
SELECT v.variant,
       COUNT(*)                                   AS completed_quizzes,
       COUNT(c.session)                           AS sessions_with_click,
       ROUND(100.0 * COUNT(c.session) / COUNT(*), 1) AS click_through_pct
FROM variant v
JOIN done d ON d.session = v.session
LEFT JOIN clicked c ON c.session = v.session
GROUP BY v.variant;
