WITH sales AS (
    SELECT
        TXN_NO,
        TXN_DATE,
        COALESCE(NULLIF(TRIM(PARTY_CODE), ''), 'UNKNOWN') AS PARTY_CODE,
        PARTY_NAME,
        VARIETY,
        GRADE,
        QTY,
        UNIT,
        RATE,
        AMOUNT,

        CASE
            WHEN LOWER(UNIT) = 'crates'
                THEN QTY * 15

            WHEN LOWER(UNIT) = 'kg'
                THEN QTY

            WHEN LOWER(UNIT) = 'qtl'
                THEN QTY * 100

            ELSE NULL
        END AS quantity_kg

    FROM read_parquet(
        'data/processed/clean_transactions.parquet'
    )

    WHERE TYPE = 'SALE'
      AND LOWER(TRIM(PARTY_NAME)) <> 'test entry'
),

valid_sales AS (
    SELECT
        *,
        AMOUNT / NULLIF(quantity_kg, 0)
            AS sale_price_per_kg

    FROM sales

    WHERE quantity_kg > 0
      AND AMOUNT >= 0
)

SELECT
    PARTY_CODE,
    PARTY_NAME,
    VARIETY,
    GRADE,

    COUNT(*) AS transaction_count,

    SUM(quantity_kg) AS total_quantity_kg,

    SUM(AMOUNT) AS total_amount,

    MEDIAN(sale_price_per_kg)
        AS median_sale_price_per_kg,

    AVG(sale_price_per_kg)
        AS average_sale_price_per_kg,

    MIN(sale_price_per_kg)
        AS minimum_sale_price_per_kg,

    MAX(sale_price_per_kg)
        AS maximum_sale_price_per_kg

FROM valid_sales

GROUP BY
    PARTY_CODE,
    PARTY_NAME,
    VARIETY,
    GRADE

ORDER BY
    PARTY_NAME,
    VARIETY,
    GRADE;