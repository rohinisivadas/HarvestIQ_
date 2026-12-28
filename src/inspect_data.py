from pathlib import Path
import pandas as pd

# Location of the monthly CSV files
data_folder = Path("data/raw")

# Find all CSV files
csv_files = list(data_folder.glob("*.csv"))

print(f"Total CSV files found: {len(csv_files)}")

# Inspect each file
for file in csv_files:
    print("\n" + "=" * 50)
    print(f"File: {file.name}")

    df = pd.read_csv(file, nrows=5)

    print("Columns:")
    for column in df.columns:
        print(f"- {column}")

    print(f"Total columns: {len(df.columns)}")