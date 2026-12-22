import argparse
import csv
import hashlib
import io
import sys
from pathlib import Path

import duckdb

BRD_EXPECTED_TOTAL_ROWS = 6173

# Expected uncompressed byte sizes from KFA_tomato_trades_Dec25_Nov26.zip
EXPECTED_SIZES = {
    "KFA_trades_2025_12.csv": 50939,
    "KFA_trades_2026_01.csv": 49881,
    "KFA_trades_2026_02.csv": 49959,
    "KFA_trades_2026_03.csv": 48091,
    "KFA_trades_2026_04.csv": 53365,
    "KFA_trades_2026_05.csv": 68440,
    "KFA_trades_2026_06.csv": 79014,
    "KFA_trades_2026_07.csv": 87026,
    "KFA_trades_2026_08.csv": 79696,
    "KFA_trades_2026_09.csv": 86532,
    "KFA_trades_2026_10.csv": 73982,
    "KFA_trades_2026_11.csv": 64866,
}


def inspect_csv_raw(path: Path) -> dict:
    raw_bytes = path.read_bytes()
    has_bom = raw_bytes.startswith(b"\xef\xbb\xbf")

    crlf = raw_bytes.count(b"\r\n")
    no_crlf = raw_bytes.replace(b"\r\n", b"")
    lf = no_crlf.count(b"\n")
    cr = no_crlf.count(b"\r")
    endings = "+".join(
        name for name, count in (("CRLF", crlf), ("LF", lf), ("CR", cr)) if count > 0
    ) or "NONE"
    trailing_nl = raw_bytes.endswith((b"\n", b"\r"))

    norm = raw_bytes.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    if norm.endswith(b"\n"):
        physical_lines = norm.count(b"\n")
    else:
        physical_lines = norm.count(b"\n") + (1 if norm else 0)

    try:
        text = raw_bytes.decode("utf-8-sig" if has_bom else "utf-8", errors="strict")
        encoding = "utf-8"
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1")
        encoding = "latin-1"

    rows = list(csv.reader(io.StringIO(text, newline="")))
    header = rows[0] if rows else []
    data_rows = rows[1:]
    blank_rows = sum(1 for r in data_rows if len(r) == 0)
    non_blank_rows = len(data_rows) - blank_rows
    ragged_rows = [
        line_idx
        for line_idx, r in enumerate(data_rows, start=2)
        if len(r) != 0 and len(r) != len(header)
    ]

    return {
        "size_bytes": len(raw_bytes),
        "sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "has_bom": has_bom,
        "encoding": encoding,
        "line_endings": endings,
        "trailing_newline": trailing_nl,
        "physical_lines": physical_lines,
        "header": header,
        "csv_records_excl_header": len(data_rows),
        "blank_rows": blank_rows,
        "non_blank_rows": non_blank_rows,
        "ragged_rows": ragged_rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Strict raw load of KFA monthly CSVs into DuckDB.")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--db-path", type=Path, default=Path("data/kolar_fresh.duckdb"))
    args = parser.parse_args()

    if not args.raw_dir.exists():
        raise FileNotFoundError(f"Raw directory not found: {args.raw_dir}")

    csv_files = sorted(
        p for p in args.raw_dir.iterdir() if p.is_file() and p.suffix.lower() == ".csv"
    )
    if len(csv_files) != 12:
        raise ValueError(f"Expected 12 CSV files in {args.raw_dir}, found {len(csv_files)}")

    args.db_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(args.db_path))

    recon_rows = []
    headers_by_file = {}
    has_failure = False

    print(f"DuckDB version: {duckdb.__version__}")
    print(f"Raw directory : {args.raw_dir.resolve()}")
    print(f"Database path : {args.db_path.resolve()}\n")

    for csv_path in csv_files:
        info = inspect_csv_raw(csv_path)
        headers_by_file[csv_path.name] = info["header"]
        sql_path = csv_path.resolve().as_posix().replace("'", "''")
        table_name = f"raw_{csv_path.stem.lower()}"

        flags = []
        expected_size = EXPECTED_SIZES.get(csv_path.name)
        if expected_size is None:
            flags.append("UNEXPECTED_NAME")
        elif info["size_bytes"] != expected_size:
            flags.append(f"SIZE_DIFF({info['size_bytes'] - expected_size:+d})")
            has_failure = True

        loaded_count = None
        diff = None

        try:
            con.execute(f"""
                CREATE TABLE IF NOT EXISTS "{table_name}" AS
                SELECT *, CAST('' AS VARCHAR) AS load_status FROM read_csv(
                    '{sql_path}',
                    all_varchar = true,
                    header = true,
                    sample_size = -1,
                    strict_mode = true,
                    ignore_errors = false,
                    allow_quoted_nulls = false,
                    comment = '',
                    encoding = '{info["encoding"]}'
                )
            """)
            loaded_count = con.execute(f'SELECT COUNT(*) FROM "{table_name}"').fetchone()[0]
            diff = loaded_count - info["non_blank_rows"]

            if diff != 0:
                flags.append(f"ROW_DIFF({diff:+d})")
                has_failure = True
            if info["ragged_rows"]:
                flags.append(f"RAGGED({len(info['ragged_rows'])})")
                has_failure = True
            if info["has_bom"]:
                flags.append("HAS_BOM")

        except duckdb.Error as exc:
            flags.append(f"LOAD_ERROR({type(exc).__name__})")
            has_failure = True
            print(f"[FAIL] {csv_path.name}: {exc}")

            # Diagnostic only — never populates the raw table and omits csv_line to protect PII.
            try:
                con.execute("DROP TABLE IF EXISTS reject_errors")
                con.execute("DROP TABLE IF EXISTS reject_scans")
                con.execute(f"""
                    SELECT COUNT(*) FROM read_csv(
                        '{sql_path}',
                        all_varchar = true,
                        header = true,
                        sample_size = -1,
                        ignore_errors = true,
                        store_rejects = true,
                        comment = '',
                        encoding = '{info["encoding"]}'
                    )
                """)
                errs = con.execute("""
                    SELECT line, column_name, error_type, error_message
                    FROM reject_errors
                    ORDER BY line
                    LIMIT 25
                """).fetchall()
                for line_no, col_name, err_type, err_msg in errs:
                    print(
                        f"  reject_error -> line={line_no}, col={col_name}, "
                        f"type={err_type}, msg={err_msg}"
                    )
            except duckdb.Error as diag_exc:
                print(f"  diagnostic reject scan failed: {diag_exc}")

        if info["physical_lines"] - 1 != info["csv_records_excl_header"]:
            print(
                f"[NOTE] {csv_path.name}: physical_lines-1={info['physical_lines'] - 1} "
                f"vs csv_records_excl_header={info['csv_records_excl_header']} "
                "(likely embedded newlines inside quoted fields)"
            )
        if info["blank_rows"] > 0:
            print(f"[NOTE] {csv_path.name}: {info['blank_rows']} blank CSV row(s) detected")

        status = ";".join(flags) if flags else "OK"
        recon_rows.append(
            (
                csv_path.name,
                info["size_bytes"],
                info["sha256"],
                info["encoding"],
                info["has_bom"],
                info["line_endings"],
                info["trailing_newline"],
                info["physical_lines"],
                info["csv_records_excl_header"],
                info["blank_rows"],
                info["non_blank_rows"],
                len(info["ragged_rows"]),
                loaded_count,
                diff,
                status,
            )
        )

    con.execute("""
        CREATE OR REPLACE TABLE raw_load_reconciliation (
            file_name VARCHAR,
            size_bytes BIGINT,
            sha256 VARCHAR,
            encoding VARCHAR,
            has_bom BOOLEAN,
            line_endings VARCHAR,
            trailing_newline BOOLEAN,
            physical_lines BIGINT,
            csv_records_excl_header BIGINT,
            blank_rows BIGINT,
            non_blank_csv_rows BIGINT,
            ragged_row_count BIGINT,
            duckdb_rows_loaded BIGINT,
            diff_vs_non_blank BIGINT,
            status VARCHAR
        )
    """)
    con.executemany(
        "INSERT INTO raw_load_reconciliation VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        recon_rows,
    )

    print("\n--- Reconciliation Table ---")
    print(
        f"{'File':<25} {'Phys-1':>7} {'CSV_All':>7} {'Blank':>6} "
        f"{'CSV_Data':>8} {'DuckDB':>7} {'Diff':>6} {'Enc/EOL':<12} Status"
    )
    for r in recon_rows:
        print(
            f"{r[0]:<25} {r[7]-1:>7} {r[8]:>7} {r[9]:>6} "
            f"{r[10]:>8} {str(r[12]):>7} {str(r[13]):>6} "
            f"{r[3]+'/'+r[5]:<12} {r[14]}"
        )

    ref_file = csv_files[0].name
    ref_header = headers_by_file[ref_file]
    print(f"\nHeader in {ref_file} ({len(ref_header)} columns): {ref_header}")
    header_mismatches = [
        (name, hdr) for name, hdr in headers_by_file.items() if hdr != ref_header
    ]
    if header_mismatches:
        has_failure = True
        print("[WARN] Header mismatch(es) found:")
        for name, hdr in header_mismatches:
            print(f"  {name} ({len(hdr)} columns): {hdr}")

    total_csv = sum(r[10] for r in recon_rows)
    total_loaded = sum(r[12] for r in recon_rows if r[12] is not None)
    print(f"\nTotal non-blank CSV rows : {total_csv}")
    print(f"Total DuckDB rows loaded : {total_loaded}")
    print(f"BRD Section 8 total      : {BRD_EXPECTED_TOTAL_ROWS}")
    if total_loaded != BRD_EXPECTED_TOTAL_ROWS:
        print(
            f"[CHECK] Difference vs BRD total: {total_loaded - BRD_EXPECTED_TOTAL_ROWS:+d} row(s)."
        )

    con.close()
    if has_failure:
        print("\nRun stopped with failures. Investigate before cleaning.")
        sys.exit(1)
    print("\nAll 12 files loaded and reconciled cleanly.")


if __name__ == "__main__":
    main()