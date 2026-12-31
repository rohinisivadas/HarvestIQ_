import duckdb
import pandas as pd
from pathlib import Path

# Connect to DuckDB
con = duckdb.connect()

# Execute R12 SQL query
sql_file = Path("sql/r12_purchase_price_vs_market.sql")
query = sql_file.read_text()

result = con.execute(query).df()

# Save result table
output_path = Path("data/outputs/r12_purchase_price_vs_market.csv")
output_path.parent.mkdir(parents=True, exist_ok=True)

result.to_csv(output_path, index=False)

# Display results
print("R12 Measure Completed")
print("Total result rows:", len(result))
print("\nSample Results:")
print(result.head(10).to_string(index=False))

# Save row count report
report = pd.DataFrame({
    "measure_id": ["R12"],
    "measure_name": ["Purchase Price per kg vs Market Price"],
    "row_count": [len(result)],
    "empty_columns": [
        ", ".join(result.columns[result.isna().all()].tolist())
    ]
})

report.to_csv(
    "reports/r12_result_summary.csv",
    index=False
)

print("\nResult saved:", output_path)
print("Summary saved: reports/r12_result_summary.csv")

con.close()