import duckdb
import os

# R18: Glut Days and Company Purchase Prices

SQL_FILE = "sql/r18_glut_days_company_purchase_price.sql"
OUTPUT_FILE = "data/outputs/r18_glut_days_company_purchase_price.csv"

# Create output directory if it does not exist
os.makedirs("data/outputs", exist_ok=True)

# Connect to DuckDB
con = duckdb.connect()

# Read SQL query
with open(SQL_FILE, "r") as file:
    sql_query = file.read()

# Execute query
result = con.execute(sql_query).df()

# Save result
result.to_csv(OUTPUT_FILE, index=False)

# Display summary
print("R18 Glut Days and Company Purchase Prices Completed")
print("\nTotal result rows:", len(result))

print("\nColumn names:")
print(result.columns.tolist())

print("\nMissing values:")
print(result.isnull().sum().to_string())

print("\nSample results:")
print(result.head(10).to_string(index=False))

print("\nOutput saved to:", OUTPUT_FILE)

con.close()