import duckdb
import pandas as pd
from pathlib import Path

# HarvestIQ R17: Margin per kg Sold
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SQL_FILE = PROJECT_ROOT / "sql" / "measure_06_margin_per_kg.sql"
OUTPUT_FILE = PROJECT_ROOT / "data" / "outputs" / "measure_06_margin_per_kg.csv"

# Ensure output folder exists
OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

# Load and execute SQL
with SQL_FILE.open("r", encoding="utf-8") as file:
    sql_query = file.read()

con = duckdb.connect()
try:
    result = con.execute(sql_query).fetchdf()

    # Save output
    result.to_csv(OUTPUT_FILE, index=False)

    print("R17 Margin per kg Sold Completed")
    print("\\nTotal result rows:", len(result))
    print("\\nColumn names:")
    print(result.columns.tolist())

    print("\\nMissing values:")
    print(result.isna().sum().to_string())

    print("\\nSample results:")
    print(result.head(15).to_string(index=False))

    # Validation checks
    print("\\nValidation:")

    if len(result) > 0:
        print("PASS: Result contains rows")
    else:
        print("FAIL: Result is empty")

    required_columns = [
        "transaction_month",
        "buyer",
        "sale_quantity_kg",
        "sale_price_per_kg",
        "margin_per_kg_sold",
        "data_quality_flag",
    ]
    missing_columns = [column for column in required_columns if column not in result.columns]
    if not missing_columns:
        print("PASS: Required columns are present")
    else:
        print("FAIL: Missing required columns:", missing_columns)

    if not result.empty and result[["transaction_month", "buyer"]].isna().sum().sum() == 0:
        print("PASS: Buyer and month grouping keys have no missing values")
    else:
        print("FAIL: Buyer/month grouping keys contain missing values")

    if not result.empty and result["sale_quantity_kg"].notna().all() and (result["sale_quantity_kg"] > 0).all():
        print("PASS: Sale quantity in kg is non-missing and positive")
    else:
        print("FAIL: Sale quantity in kg contains missing or non-positive values")

    if not result.empty and result["sale_price_per_kg"].notna().all():
        print("PASS: Sale price per kg has no missing values")
    else:
        print("FAIL: Sale price per kg contains missing values")

    if "data_quality_flag" in result.columns:
        print("\\nData-quality flag counts:")
        print(result["data_quality_flag"].value_counts(dropna=False).to_string())

    print("\\nOutput saved to:")
    print(OUTPUT_FILE)
finally:
    con.close()
