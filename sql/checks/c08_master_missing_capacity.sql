-- dimension: completeness
-- description: A plant that reports generation has no capacity in the master, so capacity checks cannot run for it
-- population: SELECT count(*) FROM plants_clean WHERE code IN (SELECT code FROM generation)
-- Scoped to plants that actually generate: XM's resource list also holds retired and
-- non-generating resources, which have no capacity on purpose.
SELECT code, NULL::DATE AS date, NULL::INTEGER AS hour, 'capacity_mw is NULL' AS detail
FROM plants_clean
WHERE capacity_mw IS NULL
  AND code IN (SELECT code FROM generation);
