-- dimension: accuracy
-- description: Frozen sensor - same non-zero value for 6+ consecutive hours (hydro, solar, wind only; thermal baseload is legitimately flat)
-- population: SELECT count(DISTINCT (g.code, g.date)) FROM generation g JOIN plants_clean p USING (code) WHERE p.source IN ('HIDRAULICA','SOLAR','EOLICA')
-- Gaps-and-islands: consecutive hours with the same value share the same (row_number - value-group row_number).
WITH g AS (
    SELECT DISTINCT g.code, g.date, g.hour, g.mwh
    FROM generation g
    JOIN plants_clean p USING (code)
    WHERE p.source IN ('HIDRAULICA', 'SOLAR', 'EOLICA') AND g.mwh > 0
),
islands AS (
    SELECT *,
           hour - row_number() OVER (PARTITION BY code, date, mwh ORDER BY hour) AS grp
    FROM g
)
SELECT code, date, min(hour) AS hour,
       'value ' || mwh || ' repeated hours ' || min(hour) || '-' || max(hour) AS detail
FROM islands
GROUP BY code, date, mwh, grp
HAVING count(*) >= 6;
