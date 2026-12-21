import pandas as pd
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "raw"
RULES_FILE = BASE_DIR / "src" / "validation_rules.csv"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

# Load validation rules
rules = pd.read_csv(RULES_FILE)

# Allowed units observed in the dataset
ALLOWED_UNITS = {"crates", "kg", "qtl"}

# Store validation issues
issues = []

# Helper function to record issues
def add_issue(file_name, row_number, column, value, rule, severity, description):

    issues.append({
        "file": file_name,
        "row_number": row_number,
        "column": column,
        "invalid_value": str(value),
        "validation_rule": rule,
        "severity": severity,
        "description": description
    })


# Find all monthly CSV files
csv_files = sorted(DATA_DIR.glob("*.csv"))

print(f"Total CSV files found: {len(csv_files)}")


# Process each file
for file in csv_files:

    print(f"\nValidating file: {file.name}")

    df = pd.read_csv(file)

    # Normalize column names
    df.columns = df.columns.str.strip().str.upper()

    # Check each validation rule
    for _, rule_row in rules.iterrows():

        column = rule_row["COLUMN_NAME"]
        validation_rule = rule_row["VALIDATION_RULE"]
        severity = rule_row["SEVERITY"]
        description = rule_row["DESCRIPTION"]

        if column not in df.columns:
            add_issue(
                file.name,
                "N/A",
                column,
                "Column missing",
                validation_rule,
                "ERROR",
                f"Required column {column} is missing"
            )
            continue

        # Check each row
        for index, value in df[column].items():

            row_number = index + 2

            # Rule 1: not_empty
            if validation_rule == "not_empty":

                if pd.isna(value) or str(value).strip() == "":
                    add_issue(
                        file.name, row_number, column, value,
                        validation_rule, severity, description
                    )

            # Rule 2: valid_date
            elif validation_rule == "valid_date":

                if pd.isna(value) or pd.to_datetime(value, errors="coerce") is pd.NaT:
                    add_issue(
                        file.name, row_number, column, value,
                        validation_rule, severity, description
                    )

            # Rule 3: valid_mobile_format
            elif validation_rule == "valid_mobile_format":

                if pd.isna(value) or str(value).strip() == "":
                    continue

                mobile = str(value).strip()

                if mobile.endswith(".0"):
                    mobile = mobile[:-2]

                mobile = mobile.replace(" ", "").replace("-", "")

                if not mobile.isdigit() or len(mobile) != 10:
                    add_issue(
                        file.name, row_number, column, value,
                        validation_rule, severity, description
                    )

            # Rule 4: positive_numeric
            elif validation_rule == "positive_numeric":

                numeric_value = pd.to_numeric(value, errors="coerce")

                if pd.isna(numeric_value) or numeric_value <= 0:
                    add_issue(
                        file.name, row_number, column, value,
                        validation_rule, severity, description
                    )

            # Rule 5: allowed_unit
            elif validation_rule == "allowed_unit":

                if pd.isna(value) or str(value).strip().lower() not in ALLOWED_UNITS:
                    add_issue(
                        file.name, row_number, column, value,
                        validation_rule, severity, description
                    )

            # Rule 6: non_negative_numeric
            elif validation_rule == "non_negative_numeric":

                numeric_value = pd.to_numeric(value, errors="coerce")

                if pd.isna(numeric_value) or numeric_value < 0:
                    add_issue(
                        file.name, row_number, column, value,
                        validation_rule, severity, description
                    )

            # Rule 7: nullable_valid_date
            elif validation_rule == "nullable_valid_date":

                if pd.isna(value) or str(value).strip() == "":
                    continue

                if pd.to_datetime(value, errors="coerce", dayfirst=True) is pd.NaT:
                    add_issue(
                        file.name, row_number, column, value,
                        validation_rule, severity, description
                    )

            # Rule 8: nullable_text
            elif validation_rule == "nullable_text":

                continue

                       # Rule: nullable_rejection_value
            elif validation_rule == "nullable_rejection_value":

                if pd.isna(value) or str(value).strip() == "":
                    continue

                rejection_value = str(value).strip().lower()

                # Normalize percentage formats
                rejection_value = (
                    rejection_value
                    .replace("%", "")
                    .replace("pct", "")
                    .replace("percent", "")
                    .strip()
                )

                numeric_value = pd.to_numeric(
                    rejection_value,
                    errors="coerce"
                )

                if pd.isna(numeric_value):
                    add_issue(
                        file.name,
                        row_number,
                        column,
                        value,
                        validation_rule,
                        severity,
                        description
                    )

    # Duplicate row detection
    duplicate_rows = df[df.duplicated(keep=False)]

    for index in duplicate_rows.index:

        add_issue(
            file.name,
            index + 2,
            "ALL",
            "Duplicate row",
            "duplicate_check",
            "WARNING",
            "Duplicate transaction record detected"
        )


    # Possible test row detection
        # Possible test row detection
    test_keywords = ["test", "dummy", "sample"]

    for index, row in df.iterrows():

        row_text = " ".join(
            str(value).lower() for value in row.tolist()
        )

        if any(keyword in row_text for keyword in test_keywords):

            add_issue(
                file.name,
                index + 2,
                "ALL",
                row_text,
                "test_row_check",
                "WARNING",
                "Possible test or dummy transaction row detected"
            )


# Create detailed validation report
issues_df = pd.DataFrame(issues)

if issues_df.empty:

    issues_df = pd.DataFrame(columns=[
        "file",
        "row_number",
        "column",
        "invalid_value",
        "validation_rule",
        "severity",
        "description"
    ])

# Save detailed report
issues_df.to_csv(
    REPORT_DIR / "validation_issues.csv",
    index=False
)

# Generate summary
summary = (
    issues_df.groupby(["file", "severity"])
    .size()
    .reset_index(name="issue_count")
)

summary.to_csv(
    REPORT_DIR / "validation_summary.csv",
    index=False
)

print("\nValidation completed!")

print(f"Total issues detected: {len(issues_df)}")

print(f"ERROR issues: {(issues_df['severity'] == 'ERROR').sum()}")

print(f"WARNING issues: {(issues_df['severity'] == 'WARNING').sum()}")

print("\nDetailed report saved:")
print(REPORT_DIR / "validation_issues.csv")

print("\nSummary report saved:")
print(REPORT_DIR / "validation_summary.csv")