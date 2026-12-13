# Power BI dashboard: step-by-step guide

Time: about 2–3 hours. You end with `dashboard/grid_data_quality.pbix` and 3 screenshots in the repo.
The design reference (model, measures, pages) is [`powerbi_spec.md`](powerbi_spec.md); this guide is the clicks.

---

## Step 0 — Install Power BI Desktop (5 min)

In PowerShell:
```
winget install --id Microsoft.PowerBI -e
```
(or install "Power BI Desktop" from the Microsoft Store). Open it, close the sign-in window; you don't need an account.

---

## Step 1 — Load the 4 CSV files (10 min)

1. **Home → Get data → Text/CSV.**
2. Go to `C:\Users\medin\grid-data-quality\outputs\` and pick `dq_scorecard.csv`.
3. In the preview window click **Transform Data** (not Load). This opens Power Query.
4. Repeat for `dq_issues.csv`, `generation_long.csv` and `plants_clean.csv`: in Power Query use
   **Home → New Source → Text/CSV**.
5. Rename the queries (double-click the name on the left): `Scorecard`, `Issues`, `Generation`, `Plants`.

### ⚠️ The decimal trap (do this BEFORE loading, on a Spanish-language Windows)

Colombian Windows uses a **comma** for decimals, but the CSVs use a **dot** (`1240.0`).
Without this fix Power BI reads `1240.0` as `12400` and every number is wrong.

1. **File → Options and settings → Options → CURRENT FILE → Regional Settings.**
2. **Locale for import: English (United States)** → OK.
3. If you already loaded the files: Power Query → **Home → Refresh Preview → Refresh All**.

**Check:** in `Plants`, click the ▾ on `code` → **Text Filters → Equals → SNCR** (San Carlos).
`capacity_mw` must show **1240**, not 12400. Then delete that "Filtered Rows" step (Applied Steps, right side).

---

## Step 2 — Clean the columns in Power Query (10 min)

| Table | Column | Set type to |
|---|---|---|
| Scorecard | population, failed | Whole Number |
| Scorecard | pass_rate | Decimal Number |
| Issues | date | Date |
| Issues | hour | Whole Number |
| Generation | date | Date |
| Generation | hour | Whole Number |
| Generation | mwh | Decimal Number |
| Plants | capacity_mw | Decimal Number |

⚠️ Power Query adds an automatic **"Changed Type"** step that may set `capacity_mw` / `mwh` to **Whole Number**
(it looks only at the first rows). That silently rounds every small plant to 0. Click that step in Applied Steps
and set those columns to Decimal Number there (**Replace current**). Check: BIOENERGY (2SXQ) must show 19.9, not 20.

If **Date** gives errors, use **Change Type → Using Locale… → Date, English (United States)**.

Add a friendly check name to `Scorecard` (you'll use it on every chart):
1. Select `Scorecard`, **Add Column → Custom Column**.
2. Name: `check_label`. Formula:
   ```
   Text.Proper(Text.Replace(Text.AfterDelimiter([check], "_"), "_", " "))
   ```
   `c06_over_capacity` becomes `Over Capacity`.

Click **Home → Close & Apply**. Loading `Generation` (673k rows) takes a minute.

---

## Step 3 — Add the Calendar table (3 min)

**Modeling → New table**, paste:
```DAX
Calendar =
ADDCOLUMNS (
    CALENDAR ( MIN ( Generation[date] ), MAX ( Generation[date] ) ),
    "Month", FORMAT ( [Date], "yyyy-mm" ),
    "Week", WEEKNUM ( [Date], 2 )
)
```
Then select the new table, **Table tools → Mark as date table** → column `Date`.

---

## Step 4 — Relationships (10 min)

Click the **Model view** icon (left bar, third icon). Delete any relationship Power BI guessed, then drag:

| From (one side) | To (many side) |
|---|---|
| `Plants[code]` | `Generation[code]` |
| `Plants[code]` | `Issues[code]` |
| `Calendar[Date]` | `Generation[date]` |
| `Calendar[Date]` | `Issues[date]` |
| `Scorecard[check]` | `Issues[check]` |

Double-click each line and confirm: Cardinality **One to many**, Cross filter **Single**.
It should look like a star: Plants, Calendar and Scorecard around the two fact tables.

---

## Step 5 — Measures (15 min)

Create an empty table to hold them: **Home → Enter data**, name it `_Measures`, Load.
Then select `_Measures` and use **New measure** for each line below (one at a time):

```DAX
Records Checked = SUM ( Scorecard[population] )
```
```DAX
Records Failed = SUM ( Scorecard[failed] )
```
```DAX
Overall Pass Rate = 1 - DIVIDE ( [Records Failed], [Records Checked] )
```
```DAX
Issues Count = COUNTROWS ( Issues )
```
```DAX
Plants Affected = DISTINCTCOUNT ( Issues[code] )
```
```DAX
Checks Failing = CALCULATE ( COUNTROWS ( Scorecard ), Scorecard[failed] > 0 )
```
```DAX
Total Generation GWh = DIVIDE ( SUM ( Generation[mwh] ), 1000 )
```
```DAX
Capacity MW = MAX ( Plants[capacity_mw] )
```

Formatting: select `Overall Pass Rate` → **Measure tools → %**, 1 decimal.
Do the same for `Scorecard[pass_rate]` (select the column → Column tools → %).
Delete the empty `Column1` of `_Measures` if it appears.

---

## Step 6 — Page 1 "Overview" (30 min)

Rename the page (double-click the tab at the bottom): **Overview**.

1. **Title:** Insert → Text box: *Colombian power grid — data quality, Jan–Mar 2025*.
2. **4 KPI cards** in a row (Visualizations → **Card**), one measure each:
   `Overall Pass Rate`, `Issues Count`, `Plants Affected`, `Checks Failing`.
3. **Bar chart** "Which checks fail most?": **Clustered bar chart**,
   Y-axis `Scorecard[check_label]`, X-axis `Scorecard[failed]`. Sort by failed (… → Sort axis → failed, descending).
4. **Bar chart** "Pass rate by dimension": Clustered bar, Y-axis `Scorecard[dimension]`,
   X-axis `Scorecard[pass_rate]` → change aggregation to **Average** (click the arrow on the field).
5. **Table** at the bottom: `check_label`, `dimension`, `description`, `population`, `failed`, `pass_rate`.
   Conditional formatting: right-click `pass_rate` in the field well → **Conditional formatting → Background color**
   → Rules: < 0.98 → light red, ≥ 0.98 → no color.

---

## Step 7 — Page 2 "Issues over time" (30 min)

New page (+ at the bottom) → **Issues over time**.

1. **Slicers** across the top (Visualizations → Slicer, style **Dropdown** in Format → Slicer settings):
   `Scorecard[check_label]`, `Scorecard[dimension]`, `Plants[source]`.
2. **Stacked column chart** "When do problems happen?": X-axis `Calendar[Date]`,
   Y-axis `Issues Count`, Legend `Scorecard[dimension]`.
   (Issues without a date, like missing capacity, simply don't show here — that's expected.)
3. **Bar chart** "Which plants have the most issues?": Y-axis `Plants[name]`, X-axis `Issues Count`,
   Filters pane → `Plants[name]` → Filter type **Top N** → 15 by `Issues Count`.
4. **Table**: `Issues[check]`, `Plants[name]`, `Issues[date]`, `Issues[hour]`, `Issues[detail]`.

**Check:** pick *Over Capacity* in the check slicer → Rio Grande should be at the top of the plant chart.

---

## Step 8 — Page 3 "Plant drill-down" (30 min)

New page → **Plant drill-down**.

1. **Slicer** `Plants[name]`, style **Dropdown**, Format → Selection → **Single select** on.
2. **Cards:** `Capacity MW`, `Total Generation GWh`, `Issues Count`.
3. **Line chart** "Hourly generation vs capacity": X-axis `Calendar[Date]`, Y-axis `Generation[mwh]`
   (aggregation **Maximum**), and add `Capacity MW` as a second Y value. When a plant is over capacity,
   the generation line goes above the capacity line — that's the visual proof for the finding.
4. **Table** of that plant's issues: `Issues[check]`, `Issues[date]`, `Issues[hour]`, `Issues[detail]`.

Pick these to try it: **RIO GRANDE** (over capacity), **REMEDIOS** (flat, frozen line), **SAN CARLOS** (healthy big plant).

---

## Step 9 — Make it look professional (15 min)

- **View → Themes → Browse for themes** → pick `dashboard\grid_dq_theme.json` from the repo (blue for data, red for problems, grey background, cards with rounded borders).
- One accent color for problems (red/orange), grey for everything else. Avoid rainbow legends.
- Chart titles as questions (Format → General → Title): "Which checks fail most?", "When did problems start?".
- Align visuals: select several → **Format → Align**.
- Add a small text box on page 1: *Source: XM S.A. E.S.P. public API. Code: github.com/sermedina22/grid-data-quality*.

---

## Step 10 — Save, screenshot, push (10 min)

1. **File → Save as** → `C:\Users\medin\grid-data-quality\dashboard\grid_data_quality.pbix`.
2. Screenshot each page (Win + Shift + S), save as `dashboard\overview.png`, `dashboard\issues.png`,
   `dashboard\plant.png` (Rio Grande selected on page 3).
3. In PowerShell, from the repo folder:
   ```
   git add dashboard
   git commit -m "Add Power BI dashboard and screenshots"
   git push
   ```
   The first push opens a browser window to sign in to GitHub — accept it.
4. Tell Claude when it's pushed: the screenshots get embedded in the README.

---

## If something goes wrong

| Problem | Fix |
|---|---|
| Numbers 10× or 1000× too big | Decimal trap, Step 1: Regional Settings → Locale for import **English (United States)**, then Refresh All |
| Date column shows errors | Change Type → Using Locale → Date, English (United States) |
| Charts show the same number for every bar | A relationship is missing or points the wrong way (Step 4) |
| `Calendar` formula error | Check `Generation[date]` is type Date (Step 2) |
| Line chart very slow | Fine for 673k rows; if needed set X-axis to `Calendar[Month]` |
