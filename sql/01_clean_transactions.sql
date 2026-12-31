-- 01_clean_transactions.sql
-- Builds: clean_transactions, one row per loaded client trade row (Dec 2025 to Nov 2026).
-- Reads:  the 12 raw_kfa_trades_YYYY_MM tables created by src/load_raw.py.
-- Key:    source_table + row_in_file (same key as clean_txn_qty).
-- Privacy: PARTY_NAME, MOBILE, VILLAGE, PARTY_CODE, REMARKS and TRUCK_NO are left out.
--         PARTY_NAME is read only to set is_modern_trade; the name is not kept.
-- Status: values are still text, as loaded. Rows are set aside in 02.

CREATE OR REPLACE TABLE clean_transactions AS
WITH raw_trades AS (
    SELECT 'raw_kfa_trades_2025_12' AS source_table, row_number() OVER () AS row_in_file, * FROM raw_kfa_trades_2025_12
    UNION ALL BY NAME
    SELECT 'raw_kfa_trades_2026_01' AS source_table, row_number() OVER () AS row_in_file, * FROM raw_kfa_trades_2026_01
    UNION ALL BY NAME
    SELECT 'raw_kfa_trades_2026_02' AS source_table, row_number() OVER () AS row_in_file, * FROM raw_kfa_trades_2026_02
    UNION ALL BY NAME
    SELECT 'raw_kfa_trades_2026_03' AS source_table, row_number() OVER () AS row_in_file, * FROM raw_kfa_trades_2026_03
    UNION ALL BY NAME
    SELECT 'raw_kfa_trades_2026_04' AS source_table, row_number() OVER () AS row_in_file, * FROM raw_kfa_trades_2026_04
    UNION ALL BY NAME
    SELECT 'raw_kfa_trades_2026_05' AS source_table, row_number() OVER () AS row_in_file, * FROM raw_kfa_trades_2026_05
    UNION ALL BY NAME
    SELECT 'raw_kfa_trades_2026_06' AS source_table, row_number() OVER () AS row_in_file, * FROM raw_kfa_trades_2026_06
    UNION ALL BY NAME
    SELECT 'raw_kfa_trades_2026_07' AS source_table, row_number() OVER () AS row_in_file, * FROM raw_kfa_trades_2026_07
    UNION ALL BY NAME
    SELECT 'raw_kfa_trades_2026_08' AS source_table, row_number() OVER () AS row_in_file, * FROM raw_kfa_trades_2026_08
    UNION ALL BY NAME
    SELECT 'raw_kfa_trades_2026_09' AS source_table, row_number() OVER () AS row_in_file, * FROM raw_kfa_trades_2026_09
    UNION ALL BY NAME
    SELECT 'raw_kfa_trades_2026_10' AS source_table, row_number() OVER () AS row_in_file, * FROM raw_kfa_trades_2026_10
    UNION ALL BY NAME
    SELECT 'raw_kfa_trades_2026_11' AS source_table, row_number() OVER () AS row_in_file, * FROM raw_kfa_trades_2026_11
)
SELECT
    source_table,
    row_in_file,
    TXN_NO      AS txn_no,
    TXN_DATE    AS txn_date,
    "TYPE"      AS txn_type,
    VARIETY     AS variety,
    GRADE       AS grade,
    QTY         AS qty,
    UNIT        AS unit,
    RATE        AS rate,
    AMOUNT      AS amount,
    MARKET      AS market,
    PAY_DATE    AS pay_date,
    REJECT_PCT  AS reject_pct,
    contains(lower(coalesce(PARTY_NAME, '')), '(modern trade)') AS is_modern_trade
FROM raw_trades;
