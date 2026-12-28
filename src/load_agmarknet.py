import argparse
from pathlib import Path

import duckdb


SOURCE_FILES = {
    "raw_agmarknet_kolar": "Kolar_Agmarknet.csv",
    "raw_agmarknet_chintamani": "Chintamani_Agmarknet.csv",
}


EXPECTED_COLUMNS = [
    "State/UT",
    "District",
    "Market",
    "Commodity Group",
    "Commodity",
    "Variety",
    "Grade",
    "Min Price",
    "Max Price",
    "Modal Price",
    "Price Unit",
    "Arrival Quantity",
    "Arrival Unit",
    "Arrival Date",
]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Load Agmarknet source CSV files into DuckDB."
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=Path("data/kolar_fresh.duckdb"),
    )
    parser.add_argument(
        "--source-dir",
        type=Path,
        default=Path("data/raw/agmarknet_downloads"),
    )
    args = parser.parse_args()

    if not args.source_dir.exists():
        raise FileNotFoundError(
            f"Source directory not found: {args.source_dir}"
        )

    con = duckdb.connect(str(args.db_path))

    try:
        for table_name, file_name in SOURCE_FILES.items():
            csv_path = args.source_dir / file_name

            if not csv_path.exists():
                raise FileNotFoundError(
                    f"Source file not found: {csv_path}"
                )

            sql_path = csv_path.resolve().as_posix().replace("'", "''")

            con.execute(f"""
                CREATE TABLE IF NOT EXISTS "{table_name}" AS
                SELECT *
                FROM read_csv(
                    '{sql_path}',
                    all_varchar = true,
                    header = true,
                    skip = 1,
                    sample_size = -1,
                    strict_mode = true,
                    ignore_errors = false
                )
            """)

            actual_columns = [
                row[0]
                for row in con.execute(
                    f'DESCRIBE "{table_name}"'
                ).fetchall()
            ]

            if actual_columns != EXPECTED_COLUMNS:
                raise ValueError(
                    f"Unexpected columns in {table_name}: "
                    f"{actual_columns}"
                )

            row_count = con.execute(
                f'SELECT COUNT(*) FROM "{table_name}"'
            ).fetchone()[0]

            print(f"[OK] {table_name}: {row_count} rows loaded")

    finally:
        con.close()


if __name__ == "__main__":
    main()