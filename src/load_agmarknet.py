"""Load the public Agmarknet tomato prices and arrivals (BRD R6-R8, A.2).

    python src/load_agmarknet.py

Reads data/public/agmarknet/agmarknet_*.csv exactly as downloaded (never edited),
checks every file, and builds public_price_daily, public_missing_days and
public_source_log in DuckDB from sql/public_prices.sql. A failed check stops the
run with a clear message. Missing days are listed, never filled.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

import duckdb

from units import UNIT_TO_KG, normalise_unit

PERIOD_START, PERIOD_END = "2025-12-01", "2026-11-30"   # the client's twelve months
SOURCE_SYSTEM = "Agmarknet portal, Price and Arrivals report (agmarknet.gov.in)"

# Agmarknet market name -> (name used in the BRD, district)
MARKETS = {
    "Kolar APMC": ("Kolar APMC", "Kolar"),
    "Chintamani APMC": ("Chintamani APMC", "Chikkaballapur"),
}
EXPECTED_COLUMNS = ["State/UT", "District", "Market", "Commodity Group", "Commodity", "Variety",
                    "Grade", "Min Price", "Max Price", "Modal Price", "Price Unit",
                    "Arrival Quantity", "Arrival Unit", "Arrival Date"]
PRICE_UNIT = "Rs./Quintal"
FILE_RE = re.compile(r"^agmarknet_.+_downloaded_(\d{4}-\d{2}-\d{2})\.csv$")


class AgmarknetError(Exception):
    """A check failed. The run stops."""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def num(col: str) -> str:
    return f"TRY_CAST(REPLACE(\"{col}\", ',', '') AS DOUBLE)"


# Each check: (id, what must be true, SQL condition that is TRUE for a BAD row)
ROW_CHECKS = [
    ("C03", "market is Kolar APMC or Chintamani APMC", "\"Market\" NOT IN ({markets})"),
    ("C04", "commodity is Tomato", "\"Commodity\" <> 'Tomato'"),
    ("C05", f"price unit is {PRICE_UNIT}", f"\"Price Unit\" <> '{PRICE_UNIT}'"),
    ("C06", "arrival unit is Metric Tonnes", "lower(trim(\"Arrival Unit\")) NOT IN ('metric tonnes','metric tonne')"),
    ("C07", "date is a real DD-MM-YYYY date", "arrival_date IS NULL"),
    ("C08", f"date is inside {PERIOD_START} to {PERIOD_END}",
     f"arrival_date IS NOT NULL AND (arrival_date < DATE '{PERIOD_START}' OR arrival_date > DATE '{PERIOD_END}')"),
    ("C09", "min, max and modal price are numbers", "price_min IS NULL OR price_max IS NULL OR price_modal IS NULL"),
    ("C10", "prices are above zero", "least(price_min, price_max, price_modal) <= 0"),
    ("C11", "min price is not above modal, and modal is not above max", "price_min > price_modal OR price_modal > price_max"),
    ("C12", "arrival quantity is a number, zero or more", "arrival_qty IS NULL OR arrival_qty < 0"),
]


def check_files(files: list[Path], manifest: Path) -> dict[str, tuple[str, str]]:
    """File names carry the download date; checksums match the manifest. Returns {name: (sha, date)}."""
    expected = {}
    if manifest.exists():
        for line in manifest.read_text().splitlines():
            if line.strip():
                h, name = line.split(maxsplit=1)
                expected[name.strip().lstrip("*")] = h
    info = {}
    for f in files:
        m = FILE_RE.match(f.name)
        if not m:
            raise AgmarknetError(f"[C01] {f.name}: file name must look like agmarknet_<market>_..._downloaded_YYYY-MM-DD.csv "
                                 "(the download date goes in the name).")
        h = sha256(f)
        if expected and expected.get(f.name) != h:
            raise AgmarknetError(f"[C02] {f.name}: checksum does not match CHECKSUMS.sha256. "
                                 "Public data must not be edited; download the file again.")
        info[f.name] = (h, m.group(1))
    return info


def run(data_dir: Path, db_path: Path, sql_path: Path, summary_out: Path | None = None) -> dict:
    files = sorted(data_dir.glob("*.csv"))  # any misnamed file is caught by check C01
    if not files:
        raise AgmarknetError(f"No .csv files in {data_dir}")
    info = check_files(files, data_dir / "CHECKSUMS.sha256")

    con = duckdb.connect(str(db_path))
    con.execute("DROP TABLE IF EXISTS raw_agmarknet")
    first = True
    for f in files:
        # skip=1 drops the title line; everything is read as text, exactly as received
        rel = con.read_csv(str(f), skiprows=1, header=True, all_varchar=True)
        cols = list(rel.columns)
        if cols != EXPECTED_COLUMNS:
            raise AgmarknetError(f"[C01] {f.name}: columns are not the expected Agmarknet columns. Found: {cols}")
        con.register("one_file", rel)
        stmt = "CREATE TABLE raw_agmarknet AS" if first else "INSERT INTO raw_agmarknet"
        con.execute(f"{stmt} SELECT *, ? AS source_file, row_number() OVER () AS row_in_file FROM one_file", [f.name])
        con.unregister("one_file")
        first = False

    markets = ", ".join("'" + m + "'" for m in MARKETS)
    con.execute(f"""
        CREATE OR REPLACE VIEW stg_agmarknet AS
        SELECT "State/UT" AS state, "District" AS district, "Market" AS market, "Variety" AS variety, "Grade" AS grade,
               {num('Min Price')} AS price_min, {num('Max Price')} AS price_max, {num('Modal Price')} AS price_modal,
               {num('Arrival Quantity')} AS arrival_qty,
               TRY_CAST(TRY_STRPTIME("Arrival Date", '%d-%m-%Y') AS DATE) AS arrival_date,
               *
        FROM raw_agmarknet""")

    for cid, rule, bad in ROW_CHECKS:
        bad = bad.format(markets=markets)
        rows = con.execute(f"SELECT source_file, row_in_file FROM stg_agmarknet WHERE {bad} ORDER BY 1, 2").fetchall()
        if rows:
            sample = ", ".join(f"{s} row {r}" for s, r in rows[:5])
            raise AgmarknetError(f"[{cid}] {len(rows)} row(s) fail: {rule}. First: {sample}")

    # C13: one market per file, matching the file name; C14: one row per market, variety and day
    multi = con.execute("SELECT source_file, COUNT(DISTINCT market) FROM stg_agmarknet GROUP BY 1 HAVING COUNT(DISTINCT market) > 1").fetchall()
    if multi:
        raise AgmarknetError(f"[C13] {multi[0][0]}: more than one market in one file")
    dup = con.execute("""SELECT market, variety, arrival_date, COUNT(*) FROM stg_agmarknet
                         GROUP BY 1, 2, 3 HAVING COUNT(*) > 1 ORDER BY 1, 3""").fetchall()
    if dup:
        raise AgmarknetError(f"[C14] {len(dup)} market/variety/day combination(s) appear more than once. "
                             f"First: {dup[0][0]}, {dup[0][1]}, {dup[0][2]}")

    # units come from the one conversion table; the checks above already proved the labels
    qtl_kg = UNIT_TO_KG[normalise_unit("Qtl")]
    tonne_kg = UNIT_TO_KG[normalise_unit("Metric Tonnes")]

    con.execute("DROP TABLE IF EXISTS agmarknet_files")
    con.execute("CREATE TABLE agmarknet_files (source_file VARCHAR, sha256 VARCHAR, downloaded_on DATE, source_system VARCHAR)")
    con.executemany("INSERT INTO agmarknet_files VALUES (?, ?, ?, ?)",
                    [(n, h, d, SOURCE_SYSTEM) for n, (h, d) in info.items()])
    sql = sql_path.read_text().format(qtl_kg=qtl_kg, tonne_kg=tonne_kg, period_start=PERIOD_START, period_end=PERIOD_END)
    for stmt in [s for s in sql.split(";") if s.strip()]:
        con.execute(stmt)
    con.execute("DROP TABLE IF EXISTS public_market_map")
    con.execute("CREATE TABLE public_market_map (agmarknet_name VARCHAR, brd_name VARCHAR, district VARCHAR)")
    con.executemany("INSERT INTO public_market_map VALUES (?, ?, ?)", [(k, v[0], v[1]) for k, v in MARKETS.items()])

    log = con.execute("SELECT market, rows_loaded, days_present, days_missing, first_date, last_date, downloaded_on, source_file, sha256 FROM public_source_log").fetchall()
    missing = con.execute("SELECT market, missing_date, weekday FROM public_missing_days ORDER BY 1, 2").fetchall()
    varieties = con.execute("SELECT market, variety, grade, COUNT(*) FROM public_price_daily GROUP BY ALL ORDER BY 1, 2").fetchall()
    odd = con.execute("SELECT market, market_date, variety FROM public_price_daily WHERE variety <> 'Tomato' ORDER BY 1, 2").fetchall()
    con.close()

    lines = [f"Agmarknet load OK: {len(log)} files, period {PERIOD_START} to {PERIOD_END}"]
    for m, n, dp, dm, a, b, dl, sf, h in log:
        lines.append(f"  {m}: rows={n} days_present={dp} days_missing={dm} first={a} last={b} downloaded={dl}")
        lines.append(f"    file={sf}  sha256={h}")
    lines.append("missing days (not filled):")
    lines += [f"  {m}: {d} ({w})" for m, d, w in missing] or ["  none"]
    lines.append("variety / grade rows: " + "; ".join(f"{m} {v}/{g}={c}" for m, v, g, c in varieties))
    if odd:
        lines.append("days not reported as plain 'Tomato': " + "; ".join(f"{m} {d} {v}" for m, d, v in odd))
    text = "\n".join(lines) + "\n"
    if summary_out:
        summary_out.parent.mkdir(parents=True, exist_ok=True)
        summary_out.write_text(text)
    return {"log": log, "missing": missing, "text": text}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-dir", type=Path, default=Path("data/public/agmarknet"))
    ap.add_argument("--db-path", type=Path, default=Path("data/kolar_fresh.duckdb"))
    ap.add_argument("--sql", type=Path, default=Path("sql/public_prices.sql"))
    ap.add_argument("--summary-out", type=Path, default=Path("logs/agmarknet_load_summary.txt"))
    a = ap.parse_args()
    try:
        print(run(a.data_dir, a.db_path, a.sql, a.summary_out)["text"])
    except AgmarknetError as exc:
        sys.exit(f"STOP: {exc}")


if __name__ == "__main__":
    main()
