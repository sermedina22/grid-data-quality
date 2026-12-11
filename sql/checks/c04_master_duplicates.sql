-- dimension: uniqueness
-- description: Plant master has near-duplicate codes (case / whitespace variants)
-- population: SELECT count(*) FROM plants
SELECT upper(trim(code)) AS code, NULL::DATE AS date, NULL::INTEGER AS hour,
       'variants: ' || string_agg('"' || code || '"', ', ') AS detail
FROM plants
GROUP BY 1
HAVING count(*) > 1;
