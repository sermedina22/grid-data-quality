-- dimension: validity
-- description: Solar plant reports output at night (hours 1-5 and 20-24) - timestamp shift or wrong plant
-- population: SELECT count(*) FROM generation g JOIN plants_clean p USING (code) WHERE p.source = 'SOLAR' AND (g.hour <= 5 OR g.hour >= 20)
SELECT g.code, g.date, g.hour, 'night output ' || g.mwh || ' MWh' AS detail
FROM generation g
JOIN plants_clean p USING (code)
WHERE p.source = 'SOLAR'
  AND (g.hour <= 5 OR g.hour >= 20)
  AND g.mwh > 0.5;
