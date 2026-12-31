import pandas as pd
import glob
import os

files = sorted(glob.glob("data/raw/*.csv"))

early_payment_records = []

for file in files:
    df = pd.read_csv(file, dtype=str)

    df["TXN_DATE_PARSED"] = pd.to_datetime(
        df["TXN_DATE"],
        format="mixed",
        dayfirst=True,
        errors="coerce"
    )

    df["PAY_DATE_PARSED"] = pd.to_datetime(
        df["PAY_DATE"],
        format="mixed",
        dayfirst=True,
        errors="coerce"
    )

    early = (
        df["PAY_DATE_PARSED"].notna()
        & df["TXN_DATE_PARSED"].notna()
        & (df["PAY_DATE_PARSED"] < df["TXN_DATE_PARSED"])
    )

    suspicious = df.loc[early].copy()

    suspicious["SOURCE_FILE"] = os.path.basename(file)

    suspicious["DATE_DIFFERENCE_DAYS"] = (
        suspicious["TXN_DATE_PARSED"]
        - suspicious["PAY_DATE_PARSED"]
    ).dt.days

    early_payment_records.append(suspicious)

result = pd.concat(early_payment_records, ignore_index=True)

os.makedirs("reports", exist_ok=True)

result.to_csv(
    "reports/payment_before_transaction.csv",
    index=False
)

print("Total suspicious records:", len(result))
print("Report saved: reports/payment_before_transaction.csv")