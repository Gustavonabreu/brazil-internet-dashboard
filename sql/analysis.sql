-- Internet access in Brazil: analysis queries (SQLite)
-- Run after `python src/etl.py`:  sqlite3 data/internet_brazil.db < sql/analysis.sql

.headers on
.mode column

-- 1. Share of households with internet by region (Census 2022)
SELECT place_name AS region,
       total AS households,
       without_internet,
       pct_with_internet
FROM households_internet_region
ORDER BY pct_with_internet DESC;

-- 2. State ranking, with the gap to the national average
SELECT s.state,
       s.place_name AS state_name,
       s.pct_with_internet,
       ROUND(s.pct_with_internet - b.pct_with_internet, 2) AS gap_to_brazil
FROM households_internet_state AS s
CROSS JOIN households_internet_brazil AS b
ORDER BY s.pct_with_internet DESC;

-- 3. The 10 least connected municipalities with at least 5,000 households
SELECT place_name, state, total AS households, pct_with_internet
FROM households_internet_municipality
WHERE total >= 5000
ORDER BY pct_with_internet ASC
LIMIT 10;

-- 4. Where most disconnected households are: top 10 municipalities by count
SELECT place_name, state, without_internet, pct_with_internet
FROM households_internet_municipality
ORDER BY without_internet DESC
LIMIT 10;

-- 5. How many municipalities are below 70% connected, per region
SELECT region,
       COUNT(*) AS municipalities,
       SUM(CASE WHEN pct_with_internet < 70 THEN 1 ELSE 0 END) AS below_70_pct,
       ROUND(100.0 * SUM(CASE WHEN pct_with_internet < 70 THEN 1 ELSE 0 END) / COUNT(*), 1)
           AS share_below_70_pct
FROM households_internet_municipality
GROUP BY region
ORDER BY share_below_70_pct DESC;

-- 6. Urban vs rural internet use over time (Brazil, both sexes)
SELECT year,
       MAX(CASE WHEN area = 'Urban' THEN pct_internet_users END) AS urban,
       MAX(CASE WHEN area = 'Rural' THEN pct_internet_users END) AS rural,
       ROUND(MAX(CASE WHEN area = 'Urban' THEN pct_internet_users END)
           - MAX(CASE WHEN area = 'Rural' THEN pct_internet_users END), 1) AS gap
FROM internet_users_trend
WHERE region = 'Brasil' AND sex = 'Total' AND area IN ('Urban', 'Rural')
GROUP BY year
ORDER BY year;

-- 7. Growth in internet use by region, first vs last year available
WITH bounds AS (
    SELECT region, MIN(year) AS first_year, MAX(year) AS last_year
    FROM internet_users_trend
    WHERE area = 'Total' AND sex = 'Total'
    GROUP BY region
)
SELECT b.region,
       b.first_year,
       f.pct_internet_users AS pct_first,
       b.last_year,
       l.pct_internet_users AS pct_last,
       ROUND(l.pct_internet_users - f.pct_internet_users, 1) AS growth_pp
FROM bounds AS b
JOIN internet_users_trend AS f
  ON f.region = b.region AND f.year = b.first_year AND f.area = 'Total' AND f.sex = 'Total'
JOIN internet_users_trend AS l
  ON l.region = b.region AND l.year = b.last_year AND l.area = 'Total' AND l.sex = 'Total'
ORDER BY growth_pp DESC;
