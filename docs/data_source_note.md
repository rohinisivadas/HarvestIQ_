# Data source note: public market data (Agmarknet)

BRD requirements: R6 (prices and arrivals), R7 (source, download date, missing days), R8 (convert units), A.2 (no hand edits, gaps reported).

## 1. What was downloaded

| | Kolar APMC | Chintamani APMC |
|---|---|---|
| Commodity | Tomato (group Vegetables) | Tomato (group Vegetables) |
| State / district | Karnataka / Kolar | Karnataka / Chikkaballapur |
| Period | 1 Dec 2025 to 30 Nov 2026 | 1 Dec 2025 to 30 Nov 2026 |
| Source | Agmarknet portal, "Daily Price Arrival Report" (agmarknet.gov.in) | same |
| Downloaded on | 20 Dec 2026 | 20 Dec 2026 |
| File in repo | `data/public/agmarknet/agmarknet_kolar_apmc_tomato_2025-12-01_to_2026-11-30_downloaded_2026-12-20.csv` | `data/public/agmarknet/agmarknet_chintamani_apmc_tomato_2025-12-01_to_2026-11-30_downloaded_2026-12-20.csv` |
| SHA-256 (first 16) | `4bba9f083a57e4db` | `516596a44de3f6fb` |
| Rows / days present | 365 / 365 | 357 / 357 |
| Days missing | **0** | **8** |

Full checksums are in `data/public/agmarknet/CHECKSUMS.sha256`. The files are exactly as downloaded: only the file name was changed, to carry the market and download date. Nothing was opened and re-saved. The loader refuses a file whose checksum no longer matches.

Only this one source was used. The CEDA and data.gov.in copies were not needed, so **every day in the tables comes from the Agmarknet portal download**.

## 2. Missing days (listed, not filled)

Kolar APMC: none.

Chintamani APMC (8 days with no row): 6 Apr, 24 Apr, 12 May, 7 Jul, 18 Aug, 29 Aug, 16 Oct and 29 Oct 2026. The list is in the table `public_missing_days`. If a later comparison uses the previous trading day for these dates, the number of times it does so will be stated in the findings.

## 3. Units and conversion

| Field | As downloaded | Converted to | Rule |
|---|---|---|---|
| Min, max, modal price | Rs per quintal | Rs per kg | divide by 100 (BRD R8) |
| Arrival quantity | Metric Tonnes | kg | multiply by 1,000 |

Both factors come from `src/units.py`. The original quintal prices and tonnes stay in the table next to the converted values. Example: Kolar modal Rs 1,060 per quintal on 30 Nov 2026 is Rs 10.60 per kg, and 1,125 tonnes is 1,125,000 kg.

## 4. Market names

The files use "Kolar APMC" and "Chintamani APMC", the same names as the BRD, so no renaming was needed. The mapping is stored in `public_market_map` (Kolar APMC: district Kolar; Chintamani APMC: district Chikkaballapur).

## 5. Variety and grade

All Chintamani rows and 363 Kolar rows are Tomato, grade Local. Kolar reports **Hybrid** (grade Local) on 15 and 16 April 2026, and no Tomato row on those days. Each day has exactly one row per market, so those two days use the Hybrid row. The client buys mostly Hybrid, but Agmarknet gives a single price series, not one per grade. Ms. Gowda asked for comparison with the Kolar maximum price; the variety question is open (decision log A-06).

## 6. Checks run on every load (a failure stops the run)

C01 expected columns and file name with download date; C02 checksum matches; C03 market is Kolar or Chintamani; C04 commodity is Tomato; C05 price unit is Rs./Quintal; C06 arrival unit is Metric Tonnes; C07 valid DD-MM-YYYY date; C08 date inside the twelve months; C09 prices are numbers; C10 prices above zero; C11 min not above modal and modal not above max; C12 arrivals a number, zero or more; C13 one market per file; C14 one row per market, variety and day.

## 7. How to rebuild

    python src/load_agmarknet.py          # reads data/public/agmarknet, builds the tables
    python -m pytest tests/test_load_agmarknet.py

Tables created in DuckDB: `public_price_daily`, `public_missing_days`, `public_source_log`, `public_market_map`. The SQL is in `sql/public_prices.sql`. The run summary is written to `logs/agmarknet_load_summary.txt`.

To download again: Agmarknet portal, Price and Arrivals report, commodity Tomato, state Karnataka, markets Kolar and Chintamani, 01-12-2025 to 30-11-2026. Save the CSV as downloaded, name it `agmarknet_<market>_tomato_<period>_downloaded_<YYYY-MM-DD>.csv`, and add its checksum to `CHECKSUMS.sha256`.

## 8. Paragraph for the data quality note

Public prices and arrivals for tomato at Kolar APMC and Chintamani APMC were taken from the Agmarknet portal (Daily Price Arrival Report), downloaded on 20 December 2026 for 1 December 2025 to 30 November 2026. Files are kept as downloaded and protected by checksums; no value was edited. Kolar has all 365 days. Chintamani has no data for 8 days, which are listed and not filled. Prices were converted from Rs per quintal to Rs per kg and arrivals from tonnes to kg. On 15 and 16 April 2026 Kolar reports the Hybrid variety instead of Tomato.
