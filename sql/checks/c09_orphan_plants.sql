-- dimension: consistency
-- description: Generation reported for a plant code that does not exist in the master list
-- population: SELECT count(DISTINCT code) FROM generation
SELECT code, min(date) AS date, NULL::INTEGER AS hour,
       count(*) || ' rows with no master record' AS detail
FROM generation
WHERE code NOT IN (SELECT code FROM plants_clean)
GROUP BY code;
