# Colombian Power Grid – Data Quality Monitor

Automated data quality checks for hourly power-plant generation data, in the format published by
**XM**, the operator of Colombia's power grid. SQL (DuckDB) + Python, with a Power BI dashboard.

> **Why this project:** I spent 4+ years cleaning master data at EPM (Empresas Públicas de Medellín) and CIDET (25k–150k records) and
> 1.5 years on SCADA/RTU signals (Modbus → DNP3 migration of 50+ RTUs). This repo combines the two:
> the checks an OT data team would run on telemetry before anyone trusts a report built on it.

## What it checks

| # | Check | Dimension | Real-world cause |
|---|-------|-----------|------------------|
| c01 | Solar farm blank in full daylight (10:00-15:00) | Completeness | RTU offline, comms loss |
| c02 | Solar/wind plant missing a whole day | Completeness | Outage or failed file load |
| c03 | Duplicate plant-hours | Uniqueness | File re-sent / loaded twice |
| c04 | Near-duplicate plant codes in master | Uniqueness | Case / whitespace typos in catalogue |
| c05 | Negative generation | Validity | Sign error, auxiliary load netted in |
| c06 | Above nameplate capacity | Validity | Unit error (kWh vs MWh) |
| c07 | Solar output at night | Validity | Timestamp shift / wrong plant mapping |
| c08 | Generating plant missing capacity in master | Completeness | Incomplete catalogue record |
| c09 | Generation for unknown plant | Consistency | Master data not updated |
| c10 | Frozen sensor (6+ identical hours) | Accuracy | Stuck SCADA point / last-value hold |

Each check is a plain SQL file in [`sql/checks/`](sql/checks) that returns the failing rows.
The runner turns them into a **scorecard** (pass rate per check) and an **issues list**.

## How I know the checks work

`src/make_sample.py` builds a synthetic dataset with **12 known defects planted on purpose**.
`tests/test_checks.py` asserts that every planted defect is caught and that **nothing else is flagged**
(no false alarms). Result on the sample: 12 / 12 caught, 0 false positives.

## Run it

```bash
pip install -r requirements.txt
python src/make_sample.py          # synthetic sample with known defects
python src/run_checks.py           # -> outputs/dq_scorecard.csv, dq_issues.csv, generation_long.csv
pytest -q

# real XM data (needs internet)
python src/fetch_xm.py --start 2025-01-01 --end 2025-03-31
python src/run_checks.py --gen data/raw/generation_xm.csv --plants data/raw/plants_xm.csv
```

## Project layout

```
src/make_sample.py   synthetic data + defect ground truth
src/fetch_xm.py      real data from XM's public API (pydataxm)
src/run_checks.py    loads CSVs into DuckDB, runs checks, writes outputs
sql/00_model.sql     wide -> long unpivot, plant master clean-up
sql/checks/*.sql     one check per file, with dimension/description headers
tests/               proves each check catches its defect
outputs/             Power BI-ready CSVs
docs/powerbi_spec.md dashboard model, DAX measures and page layout
docs/powerbi_guide.md step-by-step build guide
```

## Dashboard

Power BI report built on the CSVs in `outputs/` ([`dashboard/grid_data_quality.pbix`](dashboard/grid_data_quality.pbix),
build guide in [`docs/powerbi_guide.md`](docs/powerbi_guide.md)).

**Overview:** pass rate, issues and failing checks at a glance
![Overview](dashboard/overview.png)

**Issues over time:** daily issues by quality dimension, worst plants, issue list
![Issues over time](dashboard/issues.png)

**Plant drill-down:** generation against nameplate capacity for one plant (here Rio Grande, 0.3 MW)
![Plant drill-down](dashboard/plant.png)

## Findings on real data (Jan–Mar 2025)

372 plants, 90 days, 673,560 plant-hours from XM. The core data is clean: **no duplicates, no negative
values, no solar output at night.** The problems sit in the plant master data and in small plants.

| Check | Failed | Pass rate | What it means |
|---|---:|---:|---|
| Over capacity | 10,611 hours, 40 plants | 97.5% | All small plants (< 20 MW). Rio Grande (0.3 MW) runs at 124% of its listed capacity in 2,056 of 2,160 hours, and Termoyopal 1 (8 MW) peaks at 18.5 MWh. The capacity in the master is out of date, not the meter. |
| Generating plant with no capacity | 65 of 366 | 82.2% | 59 are small solar farms, probably too new to be in the capacity dataset. Capacity checks cannot run for them. |
| Frozen values | 269 plant-days | 98.8% | Remedios (0.75 MW) reports the identical value for all 24 hours on all 90 days: an estimate, not a meter reading. |
| Solar blank in daylight | 2,069 hours | 96.9% | Concentrated in a handful of small solar farms. Likely outages or lost telemetry. |
| Solar/wind missing whole day | 267 days, 42 plants | 97.7% | Same pattern at day level. |
| Generation from unknown plant | 6 codes | 98.4% | Codes in the generation feed that are not in the plant list. |

**What I learned about the source data** (and had to design around):
- XM never sends a zero. An hour with no generation is **blank** (0 zeros in 490k readings; solar is blank
  99.9% of the time at night), and a day with no generation has **no row at all**. So a blank is only an
  error where the plant should be producing: solar in daylight, or a solar/wind plant missing a whole day.
- XM's resource list has 2,526 entries, but only 372 generated in the period. Master-data checks are
  scoped to plants that actually generate.

**Recommendation to the data owner:** refresh nameplate capacity for the 40 small plants and add the 65
missing ones. That single master-data fix clears the two biggest issue groups (over 10,000 flagged hours).

## Data source

Hourly generation, plant list and capacity from XM S.A. E.S.P. public API
(`servapibi.xm.com.co`) via [pydataxm](https://pypi.org/project/pydataxm/).
The sample data in `data/raw/*_sample.csv` is **synthetic** (fake plant codes).
