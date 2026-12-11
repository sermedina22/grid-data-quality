# Colombian Power Grid – Data Quality Monitor

Automated data quality checks for hourly power-plant generation data, in the format published by
**XM**, the operator of Colombia's power grid. SQL (DuckDB) + Python, with a Power BI dashboard.

> **Why this project:** I spent 4+ years cleaning master data at EPM (Empresas Públicas de Medellín) and CIDET (25k–150k records) and
> 1.5 years on SCADA/RTU signals (Modbus → DNP3 migration of 50+ RTUs). This repo combines the two:
> the checks an OT data team would run on telemetry before anyone trusts a report built on it.

## What it checks

| # | Check | Dimension | Real-world cause |
|---|-------|-----------|------------------|
| c01 | Missing hourly values | Completeness | RTU offline, comms loss |
| c02 | Missing plant-days | Completeness | Failed file load |
| c03 | Duplicate plant-hours | Uniqueness | File re-sent / loaded twice |
| c04 | Near-duplicate plant codes in master | Uniqueness | Case / whitespace typos in catalogue |
| c05 | Negative generation | Validity | Sign error, auxiliary load netted in |
| c06 | Above nameplate capacity | Validity | Unit error (kWh vs MWh) |
| c07 | Solar output at night | Validity | Timestamp shift / wrong plant mapping |
| c08 | Plant master missing capacity | Completeness | Incomplete catalogue record |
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
```

## Dashboard

Built in Power BI Desktop from the CSVs in `outputs/` (spec: [`docs/powerbi_spec.md`](docs/powerbi_spec.md)).
The `.pbix` file and screenshots go in [`dashboard/`](dashboard).

_Screenshots coming._

## Findings on real data

_Coming after the first run on XM data: what was found, how much, and what I'd recommend to the data owner._

## Data source

Hourly generation, plant list and capacity from XM S.A. E.S.P. public API
(`servapibi.xm.com.co`) via [pydataxm](https://pypi.org/project/pydataxm/).
The sample data in `data/raw/*_sample.csv` is **synthetic** (fake plant codes).
