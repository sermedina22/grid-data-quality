-- dimension: completeness
-- description: Hourly reading is empty (comms loss, RTU offline, failed load)
-- population: SELECT count(*) FROM generation
SELECT code, date, hour, 'mwh is NULL' AS detail
FROM generation
WHERE mwh IS NULL;
