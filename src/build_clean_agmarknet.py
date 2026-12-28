import argparse
from pathlib import Path

import duckdb


SOURCE_TABLES = {
    "raw_agmarknet_kolar": "clean_agmarknet_kolar",
    "raw_agmarknet_chintamani": "clean_agmarknet_chintamani",
}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build clean Agmarknet analytics tables."
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=Path("data/kolar_fresh.duckdb"),
    )
    args = parser.parse_args()

    con = duckdb.connect(str(args.db_path))

    try:
        for raw_table, clean_table in SOURCE_TABLES.items():

            con.execute(f"""
                CREATE OR REPLACE TABLE "{clean_table}" AS
                SELECT
                    *,

                    TRY_CAST(
                        REPLACE("Min Price", ',', '') AS DOUBLE
                    ) / 100.0 AS min_price_rs_per_kg,

                    TRY_CAST(
                        REPLACE("Max Price", ',', '') AS DOUBLE
                    ) / 100.0 AS max_price_rs_per_kg,

                    TRY_CAST(
                        REPLACE("Modal Price", ',', '') AS DOUBLE
                    ) / 100.0 AS modal_price_rs_per_kg,

                    TRY_CAST(
                        REPLACE("Arrival Quantity", ',', '') AS DOUBLE
                    ) * 1000.0 AS arrival_quantity_kg,

                    TRY_STRPTIME(
                        "Arrival Date",
                        '%d-%m-%Y'
                    )::DATE AS arrival_date

                FROM "{raw_table}"
            """)

            row_count = con.execute(
                f'SELECT COUNT(*) FROM "{clean_table}"'
            ).fetchone()[0]

            invalid_count = con.execute(f"""
                SELECT COUNT(*)
                FROM "{clean_table}"
                WHERE min_price_rs_per_kg IS NULL
                   OR max_price_rs_per_kg IS NULL
                   OR modal_price_rs_per_kg IS NULL
                   OR arrival_quantity_kg IS NULL
                   OR arrival_date IS NULL
            """).fetchone()[0]

            print(f"[OK] {clean_table}: {row_count} rows")
            print(f"[CHECK] Invalid converted rows: {invalid_count}")

            if invalid_count > 0:
                raise ValueError(
                    f"{clean_table} contains invalid converted values."
                )

    finally:
        con.close()


if __name__ == "__main__":
    main()