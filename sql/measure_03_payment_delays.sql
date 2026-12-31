WITH transactions AS (
    SELECT
        TXN_NO,
        TXN_DATE,
        PAY_DATE,
        UPPER(TRIM(TYPE)) AS TRANSACTION_TYPE,
        PARTY_NAME,
        PARTY_CODE,

        DATE_DIFF(
            'day',
            CAST(TXN_DATE AS DATE),
            CAST(PAY_DATE AS DATE)
        ) AS PAYMENT_DELAY_DAYS

    FROM read_parquet(
        'data/processed/clean_transactions.parquet'
    )

    WHERE
        UPPER(TRIM(TYPE)) IN (
            'SALE',
            'PUR',
            'BUY',
            'PURCHASE'
        )

        AND TXN_DATE IS NOT NULL
        AND PAY_DATE IS NOT NULL

        AND NOT REGEXP_MATCHES(
            LOWER(COALESCE(PARTY_NAME, '')),
            'test|demo'
        )
),

categorized_transactions AS (
    SELECT
        *,
        CASE
            WHEN TRANSACTION_TYPE = 'SALE'
                THEN 'BUYER_PAYMENT_DELAY'

            WHEN TRANSACTION_TYPE IN (
                'PUR',
                'BUY',
                'PURCHASE'
            )
                THEN 'FARMER_PAYMENT_DELAY'
        END AS PAYMENT_CATEGORY

    FROM transactions
)

SELECT
    PAYMENT_CATEGORY,
    PARTY_NAME,

    COUNT(*) AS transaction_count,

    ROUND(
        AVG(PAYMENT_DELAY_DAYS),
        2
    ) AS average_payment_delay_days,

    MEDIAN(
        PAYMENT_DELAY_DAYS
    ) AS median_payment_delay_days,

    MIN(
        PAYMENT_DELAY_DAYS
    ) AS minimum_payment_delay_days,

    MAX(
        PAYMENT_DELAY_DAYS
    ) AS maximum_payment_delay_days,

    SUM(
        CASE
            WHEN PAYMENT_DELAY_DAYS < 0 THEN 1
            ELSE 0
        END
    ) AS advance_payment_count

FROM categorized_transactions

GROUP BY
    PAYMENT_CATEGORY,
    PARTY_NAME

ORDER BY
    PAYMENT_CATEGORY,
    PARTY_NAME;