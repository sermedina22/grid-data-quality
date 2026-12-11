-- Build the analysis model from the raw CSVs.
-- generation_raw arrives WIDE (one row per plant per day, 24 hour columns), the way XM publishes it.
-- We UNPIVOT it to LONG (one row per plant per hour), which is what SQL checks and Power BI want.

CREATE OR REPLACE TABLE generation AS
SELECT
    Values_code                                   AS code,
    CAST("Date" AS DATE)                          AS date,
    CAST(replace(hour_col, 'Values_Hour', '') AS INTEGER) AS hour,
    TRY_CAST(mwh AS DOUBLE)                       AS mwh
FROM generation_raw
UNPIVOT INCLUDE NULLS (mwh FOR hour_col IN (COLUMNS('Values_Hour\d\d')));

CREATE OR REPLACE TABLE plants AS
SELECT code, name, source, TRY_CAST(capacity_mw AS DOUBLE) AS capacity_mw
FROM plants_raw;

-- Cleaned master: one row per normalised code, first non-null attribute wins.
CREATE OR REPLACE VIEW plants_clean AS
SELECT upper(trim(code))          AS code,
       first(name)                AS name,
       -- normalise source labels; XM's real labels (e.g. AGUA, RAD SOLAR, VIENTO) are a guess to verify
       CASE
           WHEN upper(first(source)) SIMILAR TO '.*(HIDR|AGUA).*'   THEN 'HIDRAULICA'
           WHEN upper(first(source)) SIMILAR TO '.*SOLAR.*'         THEN 'SOLAR'
           WHEN upper(first(source)) SIMILAR TO '.*(EOL|VIENTO).*'  THEN 'EOLICA'
           ELSE upper(first(source))
       END                        AS source,
       max(capacity_mw)           AS capacity_mw
FROM plants
GROUP BY 1;
