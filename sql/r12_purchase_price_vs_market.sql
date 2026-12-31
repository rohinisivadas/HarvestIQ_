-- R12: Average purchase price per kg by day and grade
-- Compared against Kolar APMC modal price per kg

WITH purchase_transactions AS (
    SELECT
        CAST(TXN_DATE AS DATE) AS transaction_date,
        GRADE AS grade,
       COALESCE(MARKET, 'Not recorded') AS collection_point,
        QTY,
        UNIT,
        AMOUNT,

        CASE
            WHEN LOWER(UNIT) = 'crates' THEN QTY * 15
            WHEN LOWER(UNIT) = 'kg' THEN QTY
            WHEN LOWER(UNIT) = 'qtl' THEN QTY * 100
            ELSE NULL
        END AS quantity_kg

    FROM read_parquet('data/processed/clean_transactions.parquet')

    WHERE TYPE IN ('PUR', 'BUY', 'PURCHASE')
),

purchase_price AS (
    SELECT
        transaction_date,
        grade,
        collection_point,
        SUM(AMOUNT) / NULLIF(SUM(quantity_kg), 0) AS purchase_price_per_kg,
        SUM(quantity_kg) AS total_purchase_quantity_kg,
        COUNT(*) AS transaction_count

    FROM purchase_transactions

    WHERE quantity_kg > 0
      AND AMOUNT > 0

    GROUP BY
        transaction_date,
        grade,
        collection_point
),

market_price AS (
    SELECT
        CAST(arrival_date AS DATE) AS market_date,
        modal_price / 100.0 AS modal_price_per_kg

    FROM read_parquet('data/processed/clean_market_data.parquet')

    WHERE market = 'Kolar APMC'
      AND commodity = 'Tomato'
      AND price_valid = TRUE
)

SELECT
    p.transaction_date,
    p.grade,
    p.collection_point,
    p.purchase_price_per_kg,
    m.modal_price_per_kg,
    p.purchase_price_per_kg - m.modal_price_per_kg
        AS price_difference_per_kg,
    p.total_purchase_quantity_kg,
    p.transaction_count

FROM purchase_price p

LEFT JOIN market_price m
    ON p.transaction_date = m.market_date

ORDER BY
    p.transaction_date,
    p.grade,
    p.collection_point;