-- dimension: completeness
-- description: Plant master record has no capacity, so capacity checks cannot run for it
-- population: SELECT count(*) FROM plants_clean
SELECT code, NULL::DATE AS date, NULL::INTEGER AS hour, 'capacity_mw is NULL' AS detail
FROM plants_clean
WHERE capacity_mw IS NULL;
