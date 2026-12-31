import duckdb
import pandas as pd

# Connect to DuckDB
con = duckdb.connect()

# Execute R14 SQL query
query = open(
    "sql/measure_03_payment_delays.sql",
    "r"
).read()

result = con.execute(query).fetchdf()

# Output file
output_path = "data/outputs/r14_payment_delays.csv"

# Save results
result.to_csv(output_path, index=False)

# Validation summary
print("R14 Payment Delay Analysis Completed")
print("\nTotal result rows:", len(result))

print("\nColumn names:")
print(result.columns.tolist())

print("\nMissing values:")
print(result.isnull().sum().to_string())

print("\nSample results:")
print(result.head(10).to_string(index=False))

print("\nOutput saved to:")
print(output_path)

con.close()
