# Design note: quantity unit and farmer codes

**Quantity unit for the whole project: kilogram (kg).**
Source: BRD R5, "Kilogram, because tomato is traded in crates; Agmarknet quintal prices are divided by 100".

## Units found and how each becomes kg

| Unit in the data | Where found | Rule | Rows in the 12 client files |
|---|---|---|---|
| Kg | client files | x 1 | 1,248 |
| Crates | client files | x 15 (BRD business rule 1) | 4,308 |
| Qtl (quintal) | client files | x 100 | 617 |
| Metric Tonnes | Agmarknet arrivals (Kolar, Chintamani) | x 1,000 | 722 days |

These counts are before duplicates and test rows are set aside (6,173 rows in all).
Agmarknet *prices* are per quintal and are divided by 100 to give Rs per kg (BRD R8). That is a price rule, handled with the price tables, not here.
"MT" is not a unit alias: in the BRD it means modern trade.

The conversion lives in one place, `src/units.py` (`UNIT_TO_KG`), and every quantity in the clean data uses it. An unknown unit or a non-numeric quantity stops the run with the file, row and reason.

## Clean tables (DuckDB, built by `src/build_clean_quantities.py`)

- `clean_txn_qty`: one row per loaded row. Key: `source_table` + `row_in_file`. Columns: `qty_original`, `unit_original`, `unit_clean`, `qty_kg`, `qty_unit` (always `kg`), `farmer_code`, `farmer_code_source`. It has no name, phone or village.
- `clean_farmers`: `farmer_code`, `purchase_rows`, `total_kg`.

## Farmer codes

- Only purchase rows have farmers. Sale rows get no farmer code.
- The client's 420 distinct purchase PARTY_CODEs are sorted and numbered F001 to F420, so every rebuild gives the same codes.
- 188 purchase rows had no PARTY_CODE but a mobile number that belongs to exactly one code. They take that code (`mobile_match`).
- 33 purchase rows have neither. They get `F-UNKNOWN` and are flagged (`unidentified`), not dropped.
- The mapping client code -> F-code is written to `data/private/farmer_code_map.csv`. It is git-ignored and never committed.
- Names, mobile numbers and villages are not carried into any clean table, log or report.

## Personal data check

`python src/check_pii.py` builds the search terms from the raw files at run time (never saved or printed) and searches the working tree and the `clean_*` tables. `--git-refs` also searches every local and remote branch. It reports file paths only. Tests: `tests/test_no_personal_data.py`.

## Hand-off

Row key `source_table` + `row_in_file` is the row's position in the loaded table. Join Shruti's row labels and Rohini's validation results on it once the team agrees one shared key.
