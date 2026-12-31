-- 03_price_gap.sql
-- Builds: measure_price_gap. THE definition of price gap:
--         price gap (Rs/kg) = our price per kg - Kolar APMC price per kg, same date.
-- Comparisons:
--   grade        purchases: grade 1 vs maximum, 2 vs modal, 3 vs minimum (design 1.3, 6.7)
--   modal        purchases: every grade vs modal (BRD R12; which view governs is open)
--   modern_trade Modern Trade sales vs maximum (design v1.4, 2.4)
-- Reads:  transactions_standard (02), public_price_daily (sql/public_prices.sql).
-- comparison_status says why a row has no gap. Rows whose AMOUNT disagrees with the
-- banded rate are held, not compared.

CREATE OR REPLACE TABLE measure_price_gap AS
WITH kolar AS (
    SELECT market_date, min_price_rs_kg, modal_price_rs_kg, max_price_rs_kg
    FROM public_price_daily
    WHERE market = 'Kolar APMC'
),
joined AS (
    SELECT t.*, k.* EXCLUDE (market_date), k.market_date IS NOT NULL AS has_market_day
    FROM transactions_standard t
    LEFT JOIN kolar k ON k.market_date = t.txn_date
),
compared AS (
    SELECT 'grade' AS comparison, *,
        CASE grade_no WHEN 1 THEN max_price_rs_kg
                      WHEN 2 THEN modal_price_rs_kg
                      WHEN 3 THEN min_price_rs_kg END AS benchmark_rs_kg
    FROM joined WHERE txn_type = 'purchase'
    UNION ALL
    SELECT 'modal', *, modal_price_rs_kg FROM joined WHERE txn_type = 'purchase'
    UNION ALL
    SELECT 'modern_trade', *, max_price_rs_kg FROM joined WHERE txn_type = 'sale' AND is_modern_trade
),
checked AS (
    SELECT *,
        CASE
            WHEN txn_date IS NULL THEN 'no transaction date'
            WHEN NOT has_market_day THEN 'no matching public market observation'
            WHEN comparison = 'grade' AND grade_no IS NULL THEN 'grade not mapped'
            WHEN rate_rs_kg IS NULL THEN 'rate held'
            WHEN NOT amount_matches THEN 'amount does not match rate'
            ELSE 'compared'
        END AS comparison_status
    FROM compared
)
SELECT
    comparison, source_table, row_in_file, txn_no, txn_date, farmer_code, grade, grade_no,
    qty_kg, rate_rs_kg, benchmark_rs_kg, comparison_status,
    CASE WHEN comparison_status = 'compared' THEN rate_rs_kg - benchmark_rs_kg END AS price_gap_rs_kg,
    CASE WHEN comparison_status = 'compared' AND benchmark_rs_kg > 0
         THEN 100 * (rate_rs_kg - benchmark_rs_kg) / benchmark_rs_kg END AS price_gap_pct
FROM checked;
