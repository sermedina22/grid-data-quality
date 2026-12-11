"""Load raw data into DuckDB, run every SQL check, write Power BI-ready outputs.

Usage:
  python src/run_checks.py                       # synthetic sample (default)
  python src/run_checks.py --gen data/raw/generation_xm.csv --plants data/raw/plants_xm.csv

Outputs (outputs/):
  dq_scorecard.csv  one row per check: dimension, population, failed, pass_rate
  dq_issues.csv     one row per failing record: check, code, date, hour, detail
  generation_long.csv  the clean long table, for the Power BI trend views
  plants_clean.csv     cleaned plant master (dimension table)
"""
import argparse
import re
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def header(sql: str, key: str) -> str:
    m = re.search(rf"^-- {key}: (.+)$", sql, re.M)
    return m.group(1).strip() if m else ""


def run(gen_csv: Path, plants_csv: Path, out_dir: Path) -> pd.DataFrame:
    con = duckdb.connect()
    con.execute("CREATE TABLE generation_raw AS SELECT * FROM read_csv(?, all_varchar=true)", [str(gen_csv)])
    con.execute("CREATE TABLE plants_raw AS SELECT * FROM read_csv(?, all_varchar=true)", [str(plants_csv)])
    con.execute((ROOT / "sql" / "00_model.sql").read_text())

    scorecard, issues = [], []
    for f in sorted((ROOT / "sql" / "checks").glob("c*.sql")):
        sql = f.read_text()
        failed = con.execute(sql).df()
        population = con.execute(header(sql, "population")).fetchone()[0]
        scorecard.append({
            "check": f.stem,
            "dimension": header(sql, "dimension"),
            "description": header(sql, "description"),
            "population": population,
            "failed": len(failed),
            "pass_rate": round(1 - len(failed) / population, 6) if population else None,
        })
        failed.insert(0, "check", f.stem)
        issues.append(failed)

    out_dir.mkdir(parents=True, exist_ok=True)
    sc = pd.DataFrame(scorecard)
    sc.to_csv(out_dir / "dq_scorecard.csv", index=False)
    pd.concat(issues, ignore_index=True).sort_values(["check", "code", "date", "hour"]).to_csv(out_dir / "dq_issues.csv", index=False)
    con.execute("COPY (SELECT * FROM generation ORDER BY code, date, hour) TO ? (HEADER)",
                [str(out_dir / "generation_long.csv")])
    con.execute("COPY (SELECT * FROM plants_clean ORDER BY code) TO ? (HEADER)",
                [str(out_dir / "plants_clean.csv")])
    return sc


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen", type=Path, default=ROOT / "data/raw/generation_sample.csv")
    ap.add_argument("--plants", type=Path, default=ROOT / "data/raw/plants_sample.csv")
    ap.add_argument("--out", type=Path, default=ROOT / "outputs")
    a = ap.parse_args()
    print(run(a.gen, a.plants, a.out).to_string(index=False))
