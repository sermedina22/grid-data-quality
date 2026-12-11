-- dimension: validity
-- description: Generation below zero (sign error or net auxiliary consumption mixed in)
-- population: SELECT count(*) FROM generation WHERE mwh IS NOT NULL
SELECT code, date, hour, 'mwh = ' || mwh AS detail
FROM generation
WHERE mwh < 0;
