-- R18: Glut Days and Company Purchase Prices
-- Identify Kolar top-decile arrival days and company purchase prices.

WITH market_data AS (
    SELECT
        STRPTIME("Arrival Date", '%d-%m-%Y')::DATE AS market_date,

        TRY_CAST(
            REPLACE("Arrival Quantity", ',', '')
            AS DOUBLE
        ) AS arrival_quantity

    FROM read_csv(
        'data/raw/market_data/kolar_tomato_market_data.csv',
        skip=1,
        all_varchar=true
    )
    WHERE "Market" = 'Kolar APMC'
      AND "Commodity" = 'Tomato'
),

arrival_threshold AS (
    SELECT
        QUANTILE_CONT(arrival_quantity, 0.90) AS threshold
    FROM market_data
    WHERE arrival_quantity IS NOT NULL
),

glut_days AS (
    SELECT
        m.market_date,
        m.arrival_quantity,
        a.threshold
    FROM market_data m
    CROSS JOIN arrival_threshold a
    WHERE m.arrival_quantity >= a.threshold
),

purchase_transactions AS (
    SELECT
        CAST(TXN_DATE AS DATE) AS transaction_date,
        COALESCE(MARKET, 'Not recorded') AS collection_point,
        GRADE AS grade,
        TYPE AS transaction_type,
        QTY AS quantity,
        UNIT AS unit,
        RATE AS original_rate,
        AMOUNT AS amount,

        CASE
            WHEN LOWER(TRIM(UNIT)) = 'crates'
                THEN QTY * 15
            WHEN LOWER(TRIM(UNIT)) = 'qtl'
                THEN QTY * 100
            WHEN LOWER(TRIM(UNIT)) = 'kg'
                THEN QTY
            ELSE NULL
        END AS quantity_kg,

        CASE
            WHEN RATE BETWEEN 50 AND 1000
                THEN RATE / 15
            WHEN RATE < 50
                THEN RATE
            WHEN RATE > 1000
                THEN RATE / 100
            ELSE NULL
        END AS purchase_rate_per_kg

    FROM read_parquet(
        'data/processed/clean_transactions.parquet'
    )

    WHERE UPPER(TRIM(TYPE)) IN ('PUR', 'BUY', 'PURCHASE')
)

SELECT
    g.market_date AS glut_date,
    g.arrival_quantity,
    g.threshold AS glut_threshold,
    p.collection_point,
    p.grade,
    p.transaction_type,
    p.quantity,
    p.unit,
    p.quantity_kg,
    p.original_rate,
    p.purchase_rate_per_kg,
    p.amount

FROM glut_days g

LEFT JOIN purchase_transactions p
    ON g.market_date = p.transaction_date

ORDER BY
    g.market_date,
    p.collection_point,
    p.grade;