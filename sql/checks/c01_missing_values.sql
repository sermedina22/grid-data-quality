-- dimension: completeness
-- description: Solar plant has no reading in full daylight (hours 10-15) - outage or lost telemetry
-- population: SELECT count(*) FROM generation g JOIN plants_clean p USING (code) WHERE p.source = 'SOLAR' AND g.hour BETWEEN 10 AND 15
-- Why only solar in daylight: XM leaves an hour BLANK when a plant generates nothing
-- (Jan-Mar 2025 had 0 explicit zeros in 490k readings, and solar blanks are 99.9% at night).
-- So a blank is normal for a hydro/thermal plant that was not dispatched. A solar farm,
-- though, always produces something between 10:00 and 15:00, so a blank there is a real gap.
SELECT g.code, g.date, g.hour, 'no reading in daylight' AS detail
FROM generation g
JOIN plants_clean p USING (code)
WHERE p.source = 'SOLAR'
  AND g.hour BETWEEN 10 AND 15
  AND g.mwh IS NULL;
