"""Download REAL Colombian grid data from XM's public API (via the pydataxm library).

Run this on your own machine (internet access needed):
  pip install -r requirements.txt
  python src/fetch_xm.py --start 2025-01-01 --end 2025-03-31
  python src/run_checks.py --gen data/raw/generation_xm.csv --plants data/raw/plants_xm.csv

Metrics used (XM public API, https://www.xm.com.co):
  Gene       / Recurso  -> hourly generation per plant (kWh, wide: Values_Hour01..24)
  ListadoRecursos / Sistema -> plant master list
  CapEfecNeta / Recurso -> net effective capacity per plant (MW, daily)

ASSUMPTIONS TO VERIFY ON FIRST RUN (marked TODO):
  - XM reports Gene in kWh; we convert to MWh so it matches capacity in MW.
  - Column names of ListadoRecursos (Values_Code, Values_Name, Values_EnerSource) - script prints
    the real columns so you can fix the RENAME map if XM changed them.
"""
import argparse
import datetime as dt
from pathlib import Path

import pandas as pd
from pydataxm.pydataxm import ReadDB

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

# TODO verify against the printed columns on first run
PLANT_RENAME = {"Values_Code": "code", "Values_Name": "name", "Values_EnerSource": "source"}


def main(start: dt.date, end: dt.date) -> None:
    api = ReadDB()
    RAW.mkdir(parents=True, exist_ok=True)

    gen = api.request_data("Gene", "Recurso", start, end)
    print("Gene columns:", list(gen.columns))
    hour_cols = [c for c in gen.columns if c.startswith("Values_Hour")]
    gen[hour_cols] = gen[hour_cols].apply(pd.to_numeric, errors="coerce") / 1000  # kWh -> MWh (TODO verify unit)
    gen["Date"] = pd.to_datetime(gen["Date"]).dt.date
    gen[["Values_code", "Date", *hour_cols]].to_csv(RAW / "generation_xm.csv", index=False)

    plants = api.request_data("ListadoRecursos", "Sistema", start, end)
    print("ListadoRecursos columns:", list(plants.columns))
    plants = plants.rename(columns=PLANT_RENAME)

    cap = api.request_data("CapEfecNeta", "Recurso", end - dt.timedelta(days=6), end)
    print("CapEfecNeta columns:", list(cap.columns))
    cap = (cap.sort_values("Date").groupby("Values_code", as_index=False).last()
              .rename(columns={"Values_code": "code", "Value": "capacity_mw"}))
    plants = plants.merge(cap[["code", "capacity_mw"]], on="code", how="left")
    plants[["code", "name", "source", "capacity_mw"]].to_csv(RAW / "plants_xm.csv", index=False)
    print(f"saved {len(gen)} plant-days and {len(plants)} plants to {RAW}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=dt.date.fromisoformat, required=True)
    ap.add_argument("--end", type=dt.date.fromisoformat, required=True)
    a = ap.parse_args()
    main(a.start, a.end)
