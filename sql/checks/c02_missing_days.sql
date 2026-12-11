-- dimension: completeness
-- description: A plant has no data for a day between its first and last reported day (gaps, not commissioning or retirement)
-- population: SELECT sum(datediff('day', d0, d1) + 1) FROM (SELECT code, min(date) d0, max(date) d1 FROM generation WHERE code IN (SELECT code FROM plants_clean) GROUP BY code)
-- Each plant is only expected inside its own active window, so a plant that started
-- or stopped reporting mid-period is not counted as missing data.
WITH span AS (
    SELECT code, min(date) AS d0, max(date) AS d1
    FROM generation
    WHERE code IN (SELECT code FROM plants_clean)
    GROUP BY code
),
cal AS (
    SELECT s.code, CAST(d.d AS DATE) AS date
    FROM span s, generate_series(s.d0, s.d1, INTERVAL 1 DAY) AS d(d)
)
SELECT cal.code, cal.date, NULL::INTEGER AS hour, 'no rows for this plant-day' AS detail
FROM cal
LEFT JOIN (SELECT DISTINCT code, date FROM generation) g USING (code, date)
WHERE g.code IS NULL;
