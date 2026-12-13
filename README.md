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

## Findings on real data (Sep–Nov 2026, latest run)

630 generating plants, 91 days, 1.2 million plant-hours from XM. Overall pass rate **99.4%**: still no duplicates
and no negative values. As in the first run, the problems are in the **plant master data** and the **small plants**,
and Colombia's fast growth in small solar has made the master-data gap bigger.

| Check | Failed | What it means |
|---|---:|---|
| Over capacity | 8,338 h, 85 plants | Rio Grande (0.3 MW) still reports ~0.38 MWh in 2,144 of 2,184 hours: its listed capacity was **never corrected** since the 2025 run. Sugar-mill cogenerators (Ingenio Carmelita, Mayagüez 1) show the same pattern. |
| Generating plant with no capacity | 140 of 630 | Up from 65 in 2025; 133 are small solar farms. The master is not keeping up with new connections. |
| Solar blank in daylight | 8,112 h, 352 plants | 4.2% of daylight hours (3.1% in 2025). Spread across many small self-generators (AUTOG) and distributed solar (GD). |
| **Solar output at night (new)** | 397 h, 7 plants | La Martina reports output at 20:00–21:00 and 05:00 on 86 of 91 days: a **one-hour timestamp shift**. Chenche Purificación (9.9 MW) produces until midnight, so it is probably **not solar** at all: a wrong source label in the master. |
| Solar/wind missing whole day | 1,370 days, 164 plants | Outages or missing files at day level. |
| Frozen values | 214 plant-days | Remedios (0.6 MW) again reports one identical value for all 24 hours of all 91 days: an estimate, not a meter reading. |
| Generation from unknown plant | 0 | Fixed since 2025 (6 codes then). |

### What changed since the first run (Jan–Mar 2025)

| | Jan–Mar 2025 | Sep–Nov 2026 |
|---|---:|---:|
| Plants generating | 372 | 630 |
| Over-capacity hours | 10,611 | 8,338 |
| Generating plants without capacity | 65 | 140 |
| Solar blank in daylight | 3.1% | 4.2% |
| Solar output at night | 0 | 397 h |
| Unknown plant codes | 6 | 0 |

**What I learned about the source data** (and had to design around):
- XM never sends a zero. An hour with no generation is **blank**, and a day with no generation has **no row at all**.
  So a blank is only an error where the plant should be producing: solar in daylight, or a solar/wind plant
  missing a whole day.
- XM's resource list has 2,526 entries, but only a few hundred generate in any period. Master-data checks are
  scoped to plants that actually generate.

**Recommendation to the data owner:** refresh nameplate capacity for the small plants that exceed it, add capacity
for the 140 plants without one, fix La Martina's timestamps and Chenche Purificación's source label. These are
master-data fixes, not metering fixes, and they would clear most of the flagged issues.

**Re-run it on any period:** `python src/fetch_xm.py --start YYYY-MM-DD --end YYYY-MM-DD`, then `run_checks.py`
and Refresh in Power BI.

## Data source

Hourly generation, plant list and capacity from XM S.A. E.S.P. public API
(`servapibi.xm.com.co`) via [pydataxm](https://pypi.org/project/pydataxm/).
The sample data in `data/raw/*_sample.csv` is **synthetic** (fake plant codes).
