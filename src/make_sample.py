"""Generate a SYNTHETIC sample shaped like XM's public hourly generation data.

Why: lets anyone run the project offline, and lets us inject KNOWN defects so we
can prove each data quality check actually catches what it claims to catch.

Output (same layout XM returns, wide format = one row per plant per day):
  data/raw/generation_sample.csv  -> Values_code, Date, Values_Hour01..Values_Hour24
  data/raw/plants_sample.csv      -> plant master list (code, name, type, source, capacity)
  data/raw/injected_defects.csv   -> ground truth of every defect we planted
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
rng = np.random.default_rng(42)

# --- plant master (fake codes, realistic Colombian mix: mostly hydro) -------
plants = pd.DataFrame(
    [
        ("HID01", "Hydro Plant 01", "HIDRAULICA", 1200),
        ("HID02", "Hydro Plant 02", "HIDRAULICA", 660),
        ("HID03", "Hydro Plant 03", "HIDRAULICA", 405),
        ("HID04", "Hydro Plant 04", "HIDRAULICA", 20),
        ("TER01", "Thermal Plant 01", "TERMICA", 450),
        ("TER02", "Thermal Plant 02", "TERMICA", 300),
        ("SOL01", "Solar Plant 01", "SOLAR", 90),
        ("SOL02", "Solar Plant 02", "SOLAR", 26),
        ("EOL01", "Wind Plant 01", "EOLICA", 20),
        ("COG01", "Cogeneration 01", "COGENERADOR", 40),
    ],
    columns=["code", "name", "source", "capacity_mw"],
)
# master-data defects (Sergio's day job: catalogue cleanup)
plants.loc[len(plants)] = ("HID02 ", "HYDRO PLANT 02", "Hidraulica", 660)  # near-duplicate
plants.loc[plants.code == "COG01", "capacity_mw"] = np.nan                # missing attribute

dates = pd.date_range("2026-01-01", "2026-03-31", freq="D")
hours = np.arange(1, 25)


def profile(source, cap):
    """Rough hourly shape in MWh for one day."""
    if source == "SOLAR":
        shape = np.clip(np.sin((hours - 6) / 12 * np.pi), 0, None)
        return cap * 0.8 * shape * rng.uniform(0.6, 1.0, 24)
    if source == "EOLICA":
        return cap * rng.uniform(0.1, 0.7, 24)
    if source == "TERMICA":
        return cap * rng.choice([0.0, 0.6, 0.9]) * np.ones(24)
    base = 0.55 + 0.25 * np.sin((hours - 13) / 24 * 2 * np.pi)  # hydro follows demand
    return cap * base * rng.uniform(0.9, 1.05, 24)


rows = []
for _, p in plants.iloc[:10].iterrows():
    cap = p.capacity_mw if pd.notna(p.capacity_mw) else 40
    for d in dates:
        rows.append([p.code, d.date().isoformat(), *np.round(profile(p.source, cap), 2)])
gen = pd.DataFrame(rows, columns=["Values_code", "Date"] + [f"Values_Hour{h:02d}" for h in hours])

defects = []


def log(kind, code, date, hour=None, note=""):
    defects.append({"defect": kind, "code": code, "date": date, "hour": hour, "note": note})


def cell(code, date, hour):
    return (gen.Values_code == code) & (gen.Date == date), f"Values_Hour{hour:02d}"


# 1) missing values in daylight on a solar farm (comms loss)
for code, date, h in [("SOL01", "2026-01-15", 11), ("SOL01", "2026-01-15", 12), ("SOL02", "2026-02-10", 13)]:
    m, c = cell(code, date, h); gen.loc[m, c] = np.nan; log("missing_value", code, date, h)
# 2) a whole missing day for one plant
gen = gen[~((gen.Values_code == "EOL01") & (gen.Date == "2026-02-20"))]
log("missing_day", "EOL01", "2026-02-20")
# 3) duplicated plant-day row
dup = gen[(gen.Values_code == "HID03") & (gen.Date == "2026-03-05")]
gen = pd.concat([gen, dup]); log("duplicate_row", "HID03", "2026-03-05")
# 4) negative generation
m, c = cell("EOL01", "2026-01-22", 7); gen.loc[m, c] = -5.0; log("negative_value", "EOL01", "2026-01-22", 7)
# 5) above nameplate capacity (unit error: kWh typed as MWh)
m, c = cell("HID02", "2026-02-02", 19); gen.loc[m, c] = 660_000.0; log("over_capacity", "HID02", "2026-02-02", 19)
# 6) solar producing at night
m, c = cell("SOL02", "2026-03-12", 2); gen.loc[m, c] = 18.0; log("solar_at_night", "SOL02", "2026-03-12", 2)
# 7) frozen / stuck sensor: same non-zero value 10 hours in a row (classic SCADA issue)
m = (gen.Values_code == "HID04") & (gen.Date == "2026-01-28")
for h in range(8, 18):
    gen.loc[m, f"Values_Hour{h:02d}"] = 13.37
log("stuck_value", "HID04", "2026-01-28", 8, "hours 8-17 frozen at 13.37")
# 8) generation from a plant missing in the master list
orphan = gen[(gen.Values_code == "HID04") & (gen.Date == "2026-03-01")].copy()
orphan["Values_code"] = "HID99"
gen = pd.concat([gen, orphan]); log("orphan_plant", "HID99", "2026-03-01")
# master-data defects logged too
log("master_near_duplicate", "HID02 ", None, note="trailing space + different case")
log("master_missing_capacity", "COG01", None)

RAW.mkdir(parents=True, exist_ok=True)
gen.sort_values(["Values_code", "Date"]).to_csv(RAW / "generation_sample.csv", index=False)
plants.to_csv(RAW / "plants_sample.csv", index=False)
pd.DataFrame(defects).to_csv(RAW / "injected_defects.csv", index=False)
print(f"generation rows: {len(gen)}, plants: {len(plants)}, injected defects: {len(defects)}")
