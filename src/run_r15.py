import duckdb

# Connect to DuckDB
con = duckdb.connect()

# Read and execute R15 SQL
with open("sql/r15_volume_by_collection_point_month.sql", "r") as file:
    query = file.read()

result = con.execute(query).fetchdf()

# Save output
output_path = "data/outputs/r15_volume_by_collection_point_month.csv"
result.to_csv(output_path, index=False)

# Display validation summary
print("R15 Volume by Collection Point and Month Completed")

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