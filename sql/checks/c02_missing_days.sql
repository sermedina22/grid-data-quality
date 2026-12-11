-- dimension: completeness
-- description: A plant has no data at all for a day inside the reporting period
-- population: SELECT count(DISTINCT code) * count(DISTINCT date) FROM generation WHERE code IN (SELECT code FROM plants_clean)
WITH cal AS (
    SELECT p.code, d.date
    FROM (SELECT DISTINCT code FROM generation WHERE code IN (SELECT code FROM plants_clean)) p
    CROSS JOIN (SELECT DISTINCT date FROM generation) d
)
SELECT cal.code, cal.date, NULL::INTEGER AS hour, 'no rows for this plant-day' AS detail
FROM cal
LEFT JOIN (SELECT DISTINCT code, date FROM generation) g USING (code, date)
WHERE g.code IS NULL;
