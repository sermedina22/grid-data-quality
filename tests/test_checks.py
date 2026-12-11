"""Proof the checks work: every defect planted in the synthetic sample must be
caught by the matching check, and nothing else may be flagged (no false alarms)."""
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from run_checks import run  # noqa: E402

DEFECT_TO_CHECK = {
    "missing_value": "c01_missing_values",
    "missing_day": "c02_missing_days",
    "duplicate_row": "c03_duplicate_rows",
    "master_near_duplicate": "c04_master_duplicates",
    "negative_value": "c05_negative_values",
    "over_capacity": "c06_over_capacity",
    "solar_at_night": "c07_solar_at_night",
    "master_missing_capacity": "c08_master_missing_capacity",
    "orphan_plant": "c09_orphan_plants",
    "stuck_value": "c10_stuck_values",
}


def test_every_injected_defect_is_caught_and_nothing_else(tmp_path):
    subprocess.run([sys.executable, str(ROOT / "src/make_sample.py")], check=True)
    run(ROOT / "data/raw/generation_sample.csv", ROOT / "data/raw/plants_sample.csv", tmp_path)

    issues = pd.read_csv(tmp_path / "dq_issues.csv", dtype=str)
    found = {(r.check, r.code.strip(), r.date if isinstance(r.date, str) else None) for r in issues.itertuples()}

    defects = pd.read_csv(ROOT / "data/raw/injected_defects.csv", dtype=str)
    expected = {(DEFECT_TO_CHECK[r.defect], r.code.strip(), r.date if isinstance(r.date, str) else None)
                for r in defects.itertuples()}

    assert expected <= found, f"missed: {expected - found}"
    assert found <= expected, f"false alarms: {found - expected}"
