# Agmarknet Data Validation Report

**Project:** HarvestIQ - Kolar Fresh Agro Aggregators  
**Reporting period:** 01 December 2025 to 30 November 2026  
**Validation date:** 28 December 2026

## 1. Source files

| Market | Source file | Records |
|---|---|---:|
| Kolar APMC | Kolar_Agmarknet.csv | 365 |
| Chintamani APMC | Chintamani_Agmarknet.csv | 357 |

Both original downloads are preserved unchanged in `data/raw/agmarknet_downloads/`.

## 2. Source data validation results

| Validation check | Kolar | Chintamani |
|---|---|---|
| Date range | Passed | Passed |
| Total records | 365 | 357 |
| Unique dates | 365 | 357 |
| Duplicate dates | 0 | 0 |
| Missing calendar dates | 0 | 8 |
| Blank required fields | 0 | 0 |
| Price unit | Rs./Quintal | Rs./Quintal |
| Arrival unit | Metric Tonnes | Metric Tonnes |
| Minimum ≤ Modal ≤ Maximum | Passed | Passed |
| Zero/negative prices | 0 | 0 |
| Negative arrival quantities | 0 | 0 |
| Market name | Kolar APMC | Chintamani APMC |

## 3. Missing Chintamani dates

The following dates have no records in the downloaded Chintamani dataset:

- 06 April 2026
- 24 April 2026
- 12 May 2026
- 07 July 2026
- 18 August 2026
- 29 August 2026
- 16 October 2026
- 29 October 2026

These dates are recorded as missing observations. No prices or arrival quantities are estimated or filled with zero.

## 4. Unit conversion rules

- Price per kg = Price per quintal / 100
- Arrival quantity in kg = Arrival quantity in Metric Tonnes × 1,000

Original source values are preserved alongside converted analytical values in the clean tables.

## 5. Database loading

The source files are loaded using:

`src/load_agmarknet.py`

Raw database tables:

- `raw_agmarknet_kolar`
- `raw_agmarknet_chintamani`

The loader skips the first report-title row and validates the expected source columns.

## 6. Clean analytical tables

The clean tables are built using:

`src/build_clean_agmarknet.py`

Clean database tables:

- `clean_agmarknet_kolar`
- `clean_agmarknet_chintamani`

The clean tables retain the original source columns and add:

- `min_price_rs_per_kg`
- `max_price_rs_per_kg`
- `modal_price_rs_per_kg`
- `arrival_quantity_kg`
- `arrival_date`

## 7. Clean-table validation results

**Kolar APMC:**

- Total rows: 365
- Null converted values: 0
- Price order errors: 0
- Negative arrivals: 0

**Chintamani APMC:**

- Total rows: 357
- Null converted values: 0
- Price order errors: 0
- Negative arrivals: 0

Both clean tables passed the conversion and validation checks.

## 8. Current status

- Original source files preserved unchanged.
- 722 source records loaded into raw database tables.
- 722 records processed into clean analytical tables.
- Unit conversions completed and verified.
- Date conversion completed and verified.
- Eight missing Chintamani dates documented.
- No invalid converted values, price-order errors, or negative arrivals found.

Agmarknet source loading, clean-table creation, and initial validation are complete.