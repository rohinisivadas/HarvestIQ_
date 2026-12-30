"""Build clean_txn_qty and clean_farmers from the raw DuckDB tables.

Run after src/load_raw.py:
    python src/build_clean_quantities.py

Adds to each loaded row: qty_kg (one unit, kilogram) and farmer_code.
Does NOT carry PARTY_NAME, MOBILE or VILLAGE into any output, and prints
counts only (never row values) so logs stay free of personal data.
"""
from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

import duckdb

from farmers import SRC_CLIENT, SRC_MOBILE, SRC_NONE, assign_farmer_codes, classify_type
from units import CLEAN_UNIT, UnitError, normalise_unit, parse_qty, UNIT_TO_KG

RAW_PREFIX = "raw_kfa_trades_"


def read_raw_rows(con) -> list[dict]:
    tables = [
        r[0]
        for r in con.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_name LIKE 'raw\\_kfa\\_trades\\_%' ESCAPE '\\' ORDER BY table_name"
        ).fetchall()
    ]
    if len(tables) != 12:
        raise RuntimeError(f"Expected 12 raw tables, found {len(tables)}. Run src/load_raw.py first.")
    rows = []
    for t in tables:
        cur = con.execute(
            f'SELECT row_number() OVER () AS rn, TXN_NO, "TYPE", PARTY_CODE, MOBILE, QTY, UNIT FROM "{t}"'
        )
        for rn, txn_no, typ, pc, mob, qty, unit in cur.fetchall():
            rows.append(
                dict(source_table=t, row_in_file=rn, txn_no=txn_no, type=typ,
                     party_code=pc, mobile=mob, qty=qty, unit=unit)
            )
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db-path", type=Path, default=Path("data/kolar_fresh.duckdb"))
    ap.add_argument("--map-out", type=Path, default=Path("data/private/farmer_code_map.csv"))
    ap.add_argument("--summary-out", type=Path, default=Path("logs/units_and_farmer_codes_summary.txt"))
    args = ap.parse_args()

    con = duckdb.connect(str(args.db_path))
    rows = read_raw_rows(con)

    # 1. quantities -> kg (stops on the first unknown unit or bad quantity)
    unit_rows, unit_kg = Counter(), Counter()
    for r in rows:
        try:
            r["unit_clean"] = normalise_unit(r["unit"])
            r["qty_original"] = parse_qty(r["qty"])
        except UnitError as exc:
            sys.exit(f"STOP: {r['source_table']} row {r['row_in_file']}: {exc}")
        r["qty_kg"] = r["qty_original"] * UNIT_TO_KG[r["unit_clean"]]
        unit_rows[r["unit_clean"]] += 1
        unit_kg[r["unit_clean"]] += r["qty_kg"]

    # 2. farmer codes
    assigned, code_map = assign_farmer_codes(rows)
    src_counts = Counter()
    for r, (code, src) in zip(rows, assigned):
        r["farmer_code"], r["farmer_code_source"] = code, src
        r["txn_type_clean"] = classify_type(r["type"])
        src_counts[src] += 1

    # 3. write clean tables (no names, phones or villages)
    con.execute("DROP TABLE IF EXISTS clean_txn_qty")
    con.execute("""
        CREATE TABLE clean_txn_qty (
            source_table VARCHAR, row_in_file BIGINT, txn_no VARCHAR,
            txn_type_clean VARCHAR, qty_original DOUBLE, unit_original VARCHAR,
            unit_clean VARCHAR, qty_kg DOUBLE, qty_unit VARCHAR,
            farmer_code VARCHAR, farmer_code_source VARCHAR)""")
    con.executemany(
        "INSERT INTO clean_txn_qty VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        [(r["source_table"], r["row_in_file"], r["txn_no"], r["txn_type_clean"],
          r["qty_original"], r["unit"].strip(), r["unit_clean"], r["qty_kg"], CLEAN_UNIT,
          r["farmer_code"], r["farmer_code_source"]) for r in rows])

    con.execute("DROP TABLE IF EXISTS clean_farmers")
    con.execute("""
        CREATE TABLE clean_farmers AS
        SELECT farmer_code, COUNT(*) AS purchase_rows, SUM(qty_kg) AS total_kg
        FROM clean_txn_qty WHERE farmer_code IS NOT NULL GROUP BY farmer_code ORDER BY farmer_code""")

    units_in_table = [u[0] for u in con.execute("SELECT DISTINCT qty_unit FROM clean_txn_qty").fetchall()]
    assert units_in_table == [CLEAN_UNIT], units_in_table

    # 4. private mapping (client code -> F code). Never committed: data/ is ignored.
    args.map_out.parent.mkdir(parents=True, exist_ok=True)
    with args.map_out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["client_party_code", "farmer_code"])
        w.writerows(sorted(code_map.items(), key=lambda kv: kv[1]))

    # 5. counts-only summary
    lines = [f"rows converted: {len(rows)} -> unit '{CLEAN_UNIT}'"]
    for u in sorted(unit_rows):
        lines.append(f"  {u:<6} rows={unit_rows[u]:>5}  kg={unit_kg[u]:,.0f}  factor={UNIT_TO_KG[u]:g}")
    lines.append(f"farmer codes issued: {len(code_map)}")
    for s in (SRC_CLIENT, SRC_MOBILE, SRC_NONE, "not_a_purchase"):
        lines.append(f"  {s:<15} rows={src_counts[s]}")
    args.summary_out.parent.mkdir(parents=True, exist_ok=True)
    args.summary_out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    con.close()


if __name__ == "__main__":
    main()
