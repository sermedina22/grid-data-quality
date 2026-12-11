-- dimension: validity
-- description: Hourly energy above nameplate capacity (+5% tolerance) - usually a unit error (kWh vs MWh)
-- population: SELECT count(*) FROM generation g JOIN plants_clean p USING (code) WHERE g.mwh IS NOT NULL AND p.capacity_mw IS NOT NULL
SELECT g.code, g.date, g.hour,
       'mwh = ' || g.mwh || ' vs capacity ' || p.capacity_mw || ' MW' AS detail
FROM generation g
JOIN plants_clean p USING (code)
WHERE g.mwh > p.capacity_mw * 1.05;
