import pandas as pd
from pathlib import Path

# -----------------------------------------
# 1. Define project paths
# -----------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_FOLDER = PROJECT_ROOT / "data" / "raw" / "market_data"
PROCESSED_FOLDER = PROJECT_ROOT / "data" / "processed"
REPORTS_FOLDER = PROJECT_ROOT / "reports"

PROCESSED_FOLDER.mkdir(parents=True, exist_ok=True)
REPORTS_FOLDER.mkdir(parents=True, exist_ok=True)


# -----------------------------------------
# 2. Define input files
# -----------------------------------------

market_files = {
    "Kolar": RAW_FOLDER / "kolar_tomato_market_data.csv",
    "Chintamani": RAW_FOLDER / "chintamani_tomato_market_data.csv"
}


# -----------------------------------------
# 3. Function to load and clean a CSV
# -----------------------------------------

def load_market_data(file_path, market_name):

    print(f"Reading file: {file_path}")

    # Skip the report title row.
    # The second row contains actual column names.
    df = pd.read_csv(file_path, header=1)

    # Remove fully empty rows
    df = df.dropna(how="all")

    # Standardize column names
    df.columns = [
        str(column).strip().lower().replace(" ", "_")
        for column in df.columns
    ]

    # Rename columns for consistent use
    df = df.rename(columns={
        "state/ut": "state",
        "district": "district",
        "market": "market",
        "commodity_group": "commodity_group",
        "commodity": "commodity",
        "variety": "variety",
        "grade": "grade",
        "min_price": "min_price",
        "max_price": "max_price",
        "modal_price": "modal_price",
        "price_unit": "price_unit",
        "arrival_quantity": "arrival_quantity",
        "arrival_unit": "arrival_unit",
        "arrival_date": "arrival_date"
    })

    # -----------------------------------------
    # Clean numeric fields
    # -----------------------------------------

    numeric_columns = [
        "min_price",
        "max_price",
        "modal_price",
        "arrival_quantity"
    ]

    for column in numeric_columns:

        if column in df.columns:

            df[column] = (
                df[column]
                .astype(str)
                .str.replace(",", "", regex=False)
                .str.strip()
            )

            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

    # -----------------------------------------
    # Convert arrival date
    # -----------------------------------------

    if "arrival_date" in df.columns:

        df["arrival_date"] = pd.to_datetime(
            df["arrival_date"],
            format="%d-%m-%Y",
            errors="coerce"
        )

    # -----------------------------------------
    # Clean text columns
    # -----------------------------------------

    text_columns = [
        "state",
        "district",
        "market",
        "commodity_group",
        "commodity",
        "variety",
        "grade",
        "price_unit",
        "arrival_unit"
    ]

    for column in text_columns:

        if column in df.columns:

            df[column] = (
                df[column]
                .astype("string")
                .str.strip()
            )

    # -----------------------------------------
    # Add source market label
    # -----------------------------------------

    df["source_market"] = market_name

    return df


# -----------------------------------------
# 4. Load both market datasets
# -----------------------------------------

market_data_list = []

for market_name, file_path in market_files.items():

    print(f"\nLoading {market_name} market data...")

    if not file_path.exists():

        raise FileNotFoundError(
            f"Input file not found: {file_path}"
        )

    df = load_market_data(
        file_path,
        market_name
    )

    print(f"{market_name} rows: {len(df)}")

    market_data_list.append(df)


# -----------------------------------------
# 5. Combine datasets
# -----------------------------------------

market_df = pd.concat(
    market_data_list,
    ignore_index=True
)

print("\nCombined rows:", len(market_df))


# -----------------------------------------
# 6. Check duplicate records
# -----------------------------------------

duplicate_columns = [
    "market",
    "commodity",
    "variety",
    "arrival_date"
]

duplicate_count = market_df.duplicated(
    subset=duplicate_columns
).sum()

print("Duplicate records:", duplicate_count)


# -----------------------------------------
# 7. Check price validation
# -----------------------------------------

market_df["price_valid"] = (
    (market_df["min_price"] > 0)
    & (market_df["max_price"] > 0)
    & (market_df["modal_price"] > 0)
    & (market_df["min_price"] <= market_df["modal_price"])
    & (market_df["modal_price"] <= market_df["max_price"])
)

invalid_price_count = (
    (~market_df["price_valid"]).sum()
)

print("Invalid price records:", invalid_price_count)


# -----------------------------------------
# 8. Identify missing market dates
# -----------------------------------------

expected_dates = pd.date_range(
    start="2025-12-01",
    end="2026-11-30",
    freq="D"
)

missing_dates_list = []

for market in market_df["market"].dropna().unique():

    actual_dates = market_df.loc[
        market_df["market"] == market,
        "arrival_date"
    ].dropna()

    actual_dates = pd.to_datetime(
        actual_dates.unique()
    )

    missing_dates = expected_dates.difference(
        actual_dates
    )

    for missing_date in missing_dates:

        missing_dates_list.append({
            "market": market,
            "missing_date": missing_date
        })


missing_dates_df = pd.DataFrame(
    missing_dates_list,
    columns=["market", "missing_date"]
)

print(
    "Missing market dates:",
    len(missing_dates_df)
)


# -----------------------------------------
# 9. Save cleaned market data
# -----------------------------------------

output_file = (
    PROCESSED_FOLDER / "clean_market_data.parquet"
)

market_df.to_parquet(
    output_file,
    index=False
)

print("\nCleaned market data saved:")
print(output_file)


# -----------------------------------------
# 10. Save missing dates report
# -----------------------------------------

missing_dates_file = (
    REPORTS_FOLDER / "market_missing_dates.csv"
)

missing_dates_df.to_csv(
    missing_dates_file,
    index=False
)

print("\nMissing dates report saved:")
print(missing_dates_file)


# -----------------------------------------
# 11. Save quality summary
# -----------------------------------------

quality_summary = pd.DataFrame({
    "metric": [
        "total_rows",
        "duplicate_records",
        "invalid_price_records",
        "missing_market_dates"
    ],
    "value": [
        len(market_df),
        int(duplicate_count),
        int(invalid_price_count),
        len(missing_dates_df)
    ]
})

quality_summary_file = (
    REPORTS_FOLDER / "market_data_quality_summary.csv"
)

quality_summary.to_csv(
    quality_summary_file,
    index=False
)

print("\nQuality summary saved:")
print(quality_summary_file)


# -----------------------------------------
# 12. Display quality summary
# -----------------------------------------

print("\n========== MARKET DATA QUALITY SUMMARY ==========")

print(quality_summary.to_string(index=False))

print("\n===============================================")

print("\nMARKET DATA CLEANING COMPLETED")