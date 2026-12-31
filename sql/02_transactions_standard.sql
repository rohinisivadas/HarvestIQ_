-- 02_transactions_standard.sql
-- Builds: transactions_standard, the trade rows with typed dates, quantity in kg,
--         rate in Rs per kg and a grade number. Set-aside rows are left out.
-- Reads:  clean_transactions (01), clean_txn_qty (src/build_clean_quantities.py),
--         docs/data/row_exclusion_register.csv.
-- Parameters from src/units.py: {crate_kg}, {qtl_kg}.
-- Run from the repository root by src/build.py.
-- Rate bands (design v1.4, 3.2): below 50 per kg, 50 to 1000 per crate, above 1000
--         per quintal; exactly 50 or 1000 is held.
-- amount_matches: AMOUNT is within 1% (or Rs 1) of qty_kg x rate_per_kg.

CREATE OR REPLACE MACRO parse_trade_date(d) AS
    CAST(try_strptime(trim(d), ['%Y-%m-%d', '%d-%m-%Y', '%d/%m/%y', '%d-%b-%y']) AS DATE);

CREATE OR REPLACE TABLE transactions_standard AS
WITH joined AS (
    SELECT
        t.source_table,
        t.row_in_file,
        t.txn_no,
        parse_trade_date(t.txn_date)            AS txn_date,
        parse_trade_date(t.pay_date)            AS pay_date,
        nullif(trim(t.pay_date), '') IS NOT NULL AS has_pay_date_text,
        q.txn_type_clean                        AS txn_type,
        q.farmer_code,
        t.is_modern_trade,
        t.variety,
        t.grade,
        CASE lower(trim(t.grade))
            WHEN '1st' THEN 1 WHEN 'first' THEN 1
            WHEN '2nd' THEN 2 WHEN 'second' THEN 2
            WHEN '3rd' THEN 3
        END                                     AS grade_no,
        q.qty_kg,
        TRY_CAST(t.rate AS DOUBLE)              AS rate_original,
        TRY_CAST(t.amount AS DOUBLE)            AS amount
    FROM clean_transactions t
    JOIN clean_txn_qty q USING (source_table, row_in_file)
    ANTI JOIN read_csv('docs/data/row_exclusion_register.csv', header = true) x
        ON x.source_table = t.source_table AND x.row_in_file = t.row_in_file
),
rated AS (
    SELECT *,
        CASE
            WHEN rate_original <= 0 THEN NULL
            WHEN rate_original < 50 THEN rate_original
            WHEN rate_original > 50 AND rate_original < 1000 THEN rate_original / {crate_kg}
            WHEN rate_original > 1000 THEN rate_original / {qtl_kg}
        END AS rate_rs_kg
    FROM joined
)
SELECT *,
    coalesce(abs(amount - qty_kg * rate_rs_kg) <= greatest(0.01 * amount, 1), false) AS amount_matches
FROM rated;
