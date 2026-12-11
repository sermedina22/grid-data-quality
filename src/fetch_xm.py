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
  - Column names confirmed on 2026-12-11: Gene -> Values_code, ListadoRecursos -> Values_Code /
    Values_Name / Values_EnerSource, CapEfecNeta -> Code / Value.
"""
import argparse
import datetime as dt
from pathlib import Path

import pandas as pd
from pydataxm.pydataxm import ReadDB

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

# confirmed against XM's real columns on 2026-12-11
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
    cap = (cap.sort_values("Date").groupby("Code", as_index=False).last()   # CapEfecNeta uses "Code"
              .rename(columns={"Code": "code", "Value": "capacity_mw"}))
    cap["capacity_mw"] = pd.to_numeric(cap["capacity_mw"], errors="coerce")
    if cap["capacity_mw"].max() > 50_000:  # largest Colombian plant is ~2,400 MW, so this must be kW
        print("CapEfecNeta looks like kW -> converting to MW")
        cap["capacity_mw"] = cap["capacity_mw"] / 1000

    # the plant list can repeat per date: keep the latest record of each plant
    plants = plants.sort_values("Date").drop_duplicates("code", keep="last")
    plants = plants.merge(cap[["code", "capacity_mw"]], on="code", how="left")

    # sanity check on units: print the 5 biggest plants with max hourly MWh vs capacity MW
    top = (gen.melt(id_vars=["Values_code"], value_vars=hour_cols)
              .groupby("Values_code")["value"].max().rename("max_hourly_mwh").reset_index()
              .rename(columns={"Values_code": "code"})
              .merge(plants[["code", "name", "capacity_mw"]], on="code", how="left")
              .sort_values("max_hourly_mwh", ascending=False).head(5))
    print("Unit check (max hourly MWh should be close to, and below, capacity MW):")
    print(top.to_string(index=False))
    plants[["code", "name", "source", "capacity_mw"]].to_csv(RAW / "plants_xm.csv", index=False)
    print(f"saved {len(gen)} plant-days and {len(plants)} plants to {RAW}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=dt.date.fromisoformat, required=True)
    ap.add_argument("--end", type=dt.date.fromisoformat, required=True)
    a = ap.parse_args()
    main(a.start, a.end)
