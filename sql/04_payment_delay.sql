-- 04_payment_delay.sql
-- Builds: measure_payment_delay. THE definition of payment delay:
--         payment delay (days) = PAY_DATE - TXN_DATE.
-- payment_kind: farmer_payment (purchases), buyer_receipt (sales). Dispatch is not a sale.
-- Reads:  transactions_standard (02).
-- Missing, unreadable or earlier-than-trade payment dates get no delay, only a status.
-- Limit: the data has one PAY_DATE and no part-payment field, so buyer_receipt
--        assumes that date is the full payment.

CREATE OR REPLACE TABLE measure_payment_delay AS
WITH checked AS (
    SELECT *,
        CASE
            WHEN txn_date IS NULL THEN 'no transaction date'
            WHEN NOT has_pay_date_text THEN 'payment date missing'
            WHEN pay_date IS NULL THEN 'payment date unreadable'
            WHEN pay_date < txn_date THEN 'paid before transaction date'
            ELSE 'ok'
        END AS delay_status
    FROM transactions_standard
    WHERE txn_type IN ('purchase', 'sale')
)
SELECT
    CASE txn_type WHEN 'purchase' THEN 'farmer_payment' ELSE 'buyer_receipt' END AS payment_kind,
    source_table, row_in_file, txn_no, txn_date, pay_date, farmer_code, is_modern_trade,
    delay_status,
    CASE WHEN delay_status = 'ok' THEN date_diff('day', txn_date, pay_date) END AS payment_delay_days
FROM checked;
