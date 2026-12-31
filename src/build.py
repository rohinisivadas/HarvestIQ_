"""One command to build the clean and measure tables in DuckDB.

    python src/build.py

Needs the 12 client CSVs in data/raw. Runs the loaders, then sql/NN_*.sql in order.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import duckdb

from units import UNIT_TO_KG, normalise_unit

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = "data/kolar_fresh.duckdb"
STEPS = ["src/load_raw.py", "src/load_agmarknet.py", "src/build_clean_quantities.py"]


def run_sql(con) -> None:
    params = {
        "crate_kg": UNIT_TO_KG[normalise_unit("Crates")],
        "qtl_kg": UNIT_TO_KG[normalise_unit("Qtl")],
    }
    for path in sorted((ROOT / "sql").glob("[0-9]*.sql")):
        con.execute(path.read_text().format(**params))
        print(f"[OK] {path.name}")


def main() -> None:
    for step in STEPS:
        subprocess.run([sys.executable, step], cwd=ROOT, check=True)
    con = duckdb.connect(str(ROOT / DB_PATH))
    con.execute(f"SET file_search_path = '{ROOT.as_posix()}'")
    try:
        run_sql(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
