WITH purchases AS (
    SELECT
        DATE_TRUNC('month', TXN_DATE)::DATE AS transaction_month,

        TRIM(MARKET) AS collection_point,

        TXN_NO,
        QTY,
        LOWER(TRIM(UNIT)) AS unit,

        CASE
            WHEN LOWER(TRIM(UNIT)) = 'crates'
                THEN QTY * 15

            WHEN LOWER(TRIM(UNIT)) = 'kg'
                THEN QTY

            WHEN LOWER(TRIM(UNIT)) = 'qtl'
                THEN QTY * 100

            ELSE NULL
        END AS quantity_kg

    FROM read_parquet(
        'data/processed/clean_transactions.parquet'
    )

    WHERE
        UPPER(TRIM(TYPE)) IN ('PUR', 'BUY', 'PURCHASE')

        AND TXN_DATE IS NOT NULL
        AND MARKET IS NOT NULL
        AND TRIM(MARKET) <> ''

        AND NOT REGEXP_MATCHES(
            LOWER(COALESCE(PARTY_NAME, '')),
            'test|demo'
        )
)

SELECT
    transaction_month,
    collection_point,

    COUNT(*) AS transaction_count,

    COUNT(DISTINCT TXN_NO) AS unique_transaction_count,

    ROUND(
        SUM(quantity_kg),
        2
    ) AS total_purchase_volume_kg,

    ROUND(
        AVG(quantity_kg),
        2
    ) AS average_purchase_volume_kg,

    ROUND(
        SUM(quantity_kg) / 1000,
        2
    ) AS total_purchase_volume_tonnes

FROM purchases

WHERE quantity_kg IS NOT NULL
    AND quantity_kg > 0

GROUP BY
    transaction_month,
    collection_point

ORDER BY
    transaction_month,
    collection_point;