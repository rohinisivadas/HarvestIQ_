import duckdb
from pathlib import Path

# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# SQL file
SQL_FILE = PROJECT_ROOT / "sql" / "r13_sale_price_by_buyer_grade.sql"

# Output file
OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "outputs"
    / "r13_sale_price_by_buyer_grade.csv"
)

# Read SQL query
with open(SQL_FILE, "r") as file:
    sql_query = file.read()

# Execute query
con = duckdb.connect()

result = con.execute(sql_query).fetchdf()

# Export result
result.to_csv(OUTPUT_FILE, index=False)

# Validation
print("R13 Sale Price Analysis Completed")

print("\nTotal result rows:", len(result))

print("\nColumn names:")
print(result.columns.tolist())

print("\nMissing values:")
print(result.isna().sum().to_string())

print("\nSample results:")
print(result.head(10).to_string(index=False))

print("\nOutput saved to:")
print(OUTPUT_FILE)

con.close()