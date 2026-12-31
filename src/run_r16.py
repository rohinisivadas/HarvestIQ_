import duckdb
import pandas as pd
from pathlib import Path

# File paths
sql_file = "sql/r16_rejection_by_collection_point_month_grade.sql"
output_file = "data/outputs/r16_rejection_by_collection_point_month_grade.csv"

# Create output directory
Path("data/outputs").mkdir(parents=True, exist_ok=True)

# Connect to DuckDB
con = duckdb.connect()

# Read SQL query
with open(sql_file, "r") as file:
    query = file.read()

# Execute query
result = con.execute(query).fetchdf()

# Display summary
print("R16 Rejection Percentage by Collection Point, Month, and Grade Completed")
print("\nTotal result rows:", len(result))

print("\nColumn names:")
print(result.columns.tolist())

print("\nMissing values:")
print(result.isnull().sum().to_string())

print("\nSample results:")
print(result.head(15).to_string(index=False))

# Save output
result.to_csv(output_file, index=False)

print("\nOutput saved to:")
print(output_file)

# Validation
print("\nValidation:")

if len(result) > 0:
    print("PASS: Result contains rows")
else:
    print("FAIL: Result is empty")

if result["average_rejection_percentage"].isnull().sum() == 0:
    print("PASS: Average rejection percentage has no missing values")
else:
    print("FAIL: Average rejection percentage contains missing values")