-- ============================================================
-- Prototype 4 — Declarative Programming
-- Voyamesh Travel Activity Database (SQL / SQLite)
-- ============================================================
-- The queries state WHAT result is wanted (city, category, cost,
-- rating, order). How rows are scanned, compared and sorted is
-- left to the database engine.
--
-- Advantage: structured data requests are short and clear.
-- Limitation: SQL suits storage and retrieval, not the whole
-- application workflow or user interface.
-- ============================================================

CREATE TABLE activities (
    activity_id INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    city        TEXT NOT NULL,
    category    TEXT NOT NULL,
    cost        REAL NOT NULL CHECK (cost >= 0),
    rating      REAL NOT NULL CHECK (rating BETWEEN 0 AND 5)
);

INSERT INTO activities (name, city, category, cost, rating) VALUES
    ('Vatican Museums',  'Rome',  'history', 60,  4.9),
    ('Colosseum Tour',   'Rome',  'history', 80,  4.8),
    ('Roman Forum Walk', 'Rome',  'history', 25,  4.4),
    ('Catacombs Tour',   'Rome',  'history', 110, 4.7),
    ('Cooking Class',    'Rome',  'food',    90,  4.6),
    ('Food Tour',        'Rome',  'food',    120, 4.8),
    ('Gelato Tasting',   'Rome',  'food',    15,  4.3),
    ('Borghese Gallery', 'Rome',  'art',     35,  4.8),
    ('Louvre Museum',    'Paris', 'history', 22,  4.8);

-- Query 1: Rome history activities up to $100 rated 4.5+, best first
SELECT name, category, cost, rating
FROM activities
WHERE city = 'Rome'
  AND category = 'history'
  AND cost <= 100
  AND rating >= 4.5
ORDER BY rating DESC;

-- Query 2: the same request for food
SELECT name, category, cost, rating
FROM activities
WHERE city = 'Rome'
  AND category = 'food'
  AND cost <= 100
  AND rating >= 4.5
ORDER BY rating DESC;

-- Query 3: aggregation — how many activities and the average cost per category in Rome
SELECT category, COUNT(*) AS activities, ROUND(AVG(cost), 2) AS average_cost
FROM activities
WHERE city = 'Rome'
GROUP BY category
ORDER BY category;
