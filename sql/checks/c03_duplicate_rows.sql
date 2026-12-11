-- dimension: uniqueness
-- description: The same plant-hour appears more than once (double load / re-sent file)
-- population: SELECT count(*) FROM generation
SELECT code, date, hour, 'appears ' || count(*) || ' times' AS detail
FROM generation
GROUP BY code, date, hour
HAVING count(*) > 1;
