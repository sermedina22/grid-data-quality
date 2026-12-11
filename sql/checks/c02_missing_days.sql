-- dimension: completeness
-- description: A solar or wind plant has no data for a whole day between its first and last reported day
-- population: SELECT sum(datediff('day', d0, d1) + 1) FROM (SELECT g.code, min(g.date) d0, max(g.date) d1 FROM generation g JOIN plants_clean p USING (code) WHERE p.source IN ('SOLAR', 'EOLICA') GROUP BY g.code)
-- XM sends no row at all for a plant-day with zero generation. For gas, coal or hydro
-- plants that is normal (not dispatched), so only solar and wind are checked: they
-- produce something every day unless there is an outage or missing data.
-- Each plant is only expected inside its own active window (commissioning / retirement).
WITH span AS (
    SELECT g.code, min(g.date) AS d0, max(g.date) AS d1
    FROM generation g
    JOIN plants_clean p USING (code)
    WHERE p.source IN ('SOLAR', 'EOLICA')
    GROUP BY g.code
),
cal AS (
    SELECT s.code, CAST(d.d AS DATE) AS date
    FROM span s, generate_series(s.d0, s.d1, INTERVAL 1 DAY) AS d(d)
)
SELECT cal.code, cal.date, NULL::INTEGER AS hour, 'no rows for this plant-day' AS detail
FROM cal
LEFT JOIN (SELECT DISTINCT code, date FROM generation) g USING (code, date)
WHERE g.code IS NULL;
