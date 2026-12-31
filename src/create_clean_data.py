import pandas as pd
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

# Find all monthly CSV files
csv_files = sorted(RAW_DIR.glob("*.csv"))

print("Total files found:", len(csv_files))

all_data = []

# Load each monthly file
for file in csv_files:

    print("Loading:", file.name)

    df = pd.read_csv(file)

    # Normalize column names
    df.columns = df.columns.str.strip().str.upper()

    # Keep source filename for traceability
    df["SOURCE_FILE"] = file.name

    all_data.append(df)

# Combine all monthly files
clean_df = pd.concat(all_data, ignore_index=True)

# Normalize transaction types
clean_df["TYPE"] = (
    clean_df["TYPE"]
    .astype("string")
    .str.strip()
    .str.upper()
)

# Function to correctly parse mixed date formats
def parse_mixed_date(series):

    dates = series.astype("string").str.strip()

    # Identify ISO date format: YYYY-MM-DD
    iso_mask = dates.str.match(
        r"^\d{4}-\d{2}-\d{2}$",
        na=False
    )

    parsed_dates = pd.Series(
        pd.NaT,
        index=series.index,
        dtype="datetime64[ns]"
    )

    # Parse ISO dates separately
    parsed_dates.loc[iso_mask] = pd.to_datetime(
        dates.loc[iso_mask],
        format="%Y-%m-%d",
        errors="coerce"
    )

    # Parse remaining dates as day-first
    parsed_dates.loc[~iso_mask] = pd.to_datetime(
        dates.loc[~iso_mask],
        format="mixed",
        dayfirst=True,
        errors="coerce"
    )

    return parsed_dates


# Standardize transaction date
clean_df["TXN_DATE"] = parse_mixed_date(
    clean_df["TXN_DATE"]
)

# Standardize payment date
clean_df["PAY_DATE"] = parse_mixed_date(
    clean_df["PAY_DATE"]
)

# Normalize unit values
clean_df["UNIT"] = (
    clean_df["UNIT"]
    .astype("string")
    .str.strip()
    .str.lower()
)

# Save clean dataset
output_file = PROCESSED_DIR / "clean_transactions.parquet"

clean_df.to_parquet(
    output_file,
    index=False
)

print("\n========== CLEAN DATA SUMMARY ==========")

print("Total rows:", len(clean_df))
print("Total columns:", len(clean_df.columns))

print("\nOutput file:")
print(output_file)

print("\nTransaction types:")
print(clean_df["TYPE"].value_counts())

print("\nUnits:")
print(clean_df["UNIT"].value_counts())

print("\nMissing values:")
print(clean_df.isnull().sum())