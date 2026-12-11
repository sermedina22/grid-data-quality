# Power BI dashboard spec

Build in **Power BI Desktop** (free, Windows) from the CSVs that `python src/run_checks.py` writes to `outputs/`.

> Sharing note: "Publish to web" needs a work or school Microsoft account, not a personal one.
> So the portfolio shows the dashboard as **screenshots + a short GIF in the README**, and the
> `.pbix` file is committed to `dashboard/` so anyone can download and open it.

## 1. Load data (Get Data → Text/CSV)

| Table | File | Role |
|---|---|---|
| `Scorecard` | `dq_scorecard.csv` | one row per check |
| `Issues` | `dq_issues.csv` | one row per failing record |
| `Generation` | `generation_long.csv` | fact: plant × hour |
| `Plants` | `plants_clean.csv` | dimension |
| `Calendar` | DAX table, see below | dimension |

Power Query clean-up:
- `Issues[date]` and `Generation[date]` → type **Date**; `hour` → Whole number.
- `Scorecard[pass_rate]` → Percentage.
- Add `Issues[check_label]` = text after the first `_` with underscores replaced by spaces (e.g. "missing values").

Calendar (Modeling → New table):
```DAX
Calendar =
ADDCOLUMNS (
    CALENDAR ( MIN ( Generation[date] ), MAX ( Generation[date] ) ),
    "Month", FORMAT ( [Date], "yyyy-mm" ),
    "Weekday", FORMAT ( [Date], "ddd" )
)
```

## 2. Relationships (star schema)

- `Plants[code]` 1 → * `Generation[code]`
- `Plants[code]` 1 → * `Issues[code]`
- `Calendar[Date]` 1 → * `Generation[date]`
- `Calendar[Date]` 1 → * `Issues[date]`
- `Scorecard[check]` 1 → * `Issues[check]`

All single direction. Orphan plants (check c09) show as **(Blank)** under Plants, which is the point.

## 3. DAX measures

```DAX
Records Checked   = SUM ( Scorecard[population] )
Records Failed    = SUM ( Scorecard[failed] )
Overall Pass Rate = 1 - DIVIDE ( [Records Failed], [Records Checked] )

Issues Count      = COUNTROWS ( Issues )
Plants Affected   = DISTINCTCOUNT ( Issues[code] )
Checks Failing    = CALCULATE ( COUNTROWS ( Scorecard ), Scorecard[failed] > 0 )

Total Generation GWh = DIVIDE ( SUM ( Generation[mwh] ), 1000 )

Completeness % =
VAR expected = COUNTROWS ( Generation )
VAR present  = CALCULATE ( COUNTROWS ( Generation ), NOT ISBLANK ( Generation[mwh] ) )
RETURN DIVIDE ( present, expected )

Pass Rate Status =
SWITCH ( TRUE (),
    [Overall Pass Rate] >= 0.999, "Good",
    [Overall Pass Rate] >= 0.99,  "Watch",
    "Action needed" )
```

## 4. Pages

**Page 1 – Overview**
- KPI cards: Overall Pass Rate, Issues Count, Plants Affected, Checks Failing.
- Bar chart: pass rate by `Scorecard[dimension]` (completeness, uniqueness, validity, consistency, accuracy).
- Table: `Scorecard` (check, description, population, failed, pass_rate) with conditional formatting on pass_rate.

**Page 2 – Issues over time**
- Column chart: Issues Count by `Calendar[Date]`, legend = `Scorecard[dimension]`.
- Slicers: dimension, check, plant source.
- Table: `Issues` (check, code, date, hour, detail), sorted by date.

**Page 3 – Plant drill-down**
- Slicer: `Plants[name]`.
- Line chart: `Generation[mwh]` by date/hour for the selected plant, with issue days marked
  (use `Issues Count` on a secondary axis as markers).
- Cards: capacity, Total Generation GWh, Completeness %, Issues Count.

Style: one accent color for "failed", grey for everything else; titles as questions
("Which checks fail most?", "When did problems start?").

## 5. Deliverables for the repo

- `dashboard/grid_data_quality.pbix`
- `dashboard/overview.png`, `dashboard/issues.png`, `dashboard/plant.png`
- Optional `dashboard/demo.gif` (record with ScreenToGif, ~15 seconds)
- Embed the PNGs in the README's Dashboard section.
