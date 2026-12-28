import duckdb
from pathlib import Path

DB_PATH = Path("data/kolar_fresh.duckdb")

TABLES = [
    "clean_agmarknet_kolar",
    "clean_agmarknet_chintamani",
]


def main():
    con = duckdb.connect(str(DB_PATH), read_only=True)

    try:
        for table in TABLES:
            result = con.execute(f"""
                SELECT
                    COUNT(*) AS total,
                    COUNT(*) FILTER (
                        WHERE min_price_rs_per_kg IS NULL
                           OR modal_price_rs_per_kg IS NULL
                           OR max_price_rs_per_kg IS NULL
                           OR arrival_quantity_kg IS NULL
                           OR arrival_date IS NULL
                    ) AS null_values,
                    COUNT(*) FILTER (
                        WHERE min_price_rs_per_kg > modal_price_rs_per_kg
                           OR modal_price_rs_per_kg > max_price_rs_per_kg
                    ) AS price_order_errors,
                    COUNT(*) FILTER (
                        WHERE arrival_quantity_kg < 0
                    ) AS negative_arrivals
                FROM "{table}"
            """).fetchone()

            print(f"\n{table}")
            print(f"Total rows: {result[0]}")
            print(f"Null converted values: {result[1]}")
            print(f"Price order errors: {result[2]}")
            print(f"Negative arrivals: {result[3]}")

    finally:
        con.close()


if __name__ == "__main__":
    main()