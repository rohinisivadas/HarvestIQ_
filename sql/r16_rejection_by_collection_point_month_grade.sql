SELECT
    DATE_TRUNC('month', CAST(TXN_DATE AS DATE)) AS transaction_month,
    MARKET AS collection_point,
    GRADE AS grade,

    COUNT(*) AS transaction_count,

    COUNT(REJECT_PCT) AS rejection_data_count,

    AVG(
        TRY_CAST(
            REPLACE(
                REPLACE(
                    LOWER(TRIM(REJECT_PCT)),
                    ' pct',
                    ''
                ),
                '%',
                ''
            ) AS DOUBLE
        )
    ) AS average_rejection_percentage,

    MIN(
        TRY_CAST(
            REPLACE(
                REPLACE(
                    LOWER(TRIM(REJECT_PCT)),
                    ' pct',
                    ''
                ),
                '%',
                ''
            ) AS DOUBLE
        )
    ) AS minimum_rejection_percentage,

    MAX(
        TRY_CAST(
            REPLACE(
                REPLACE(
                    LOWER(TRIM(REJECT_PCT)),
                    ' pct',
                    ''
                ),
                '%',
                ''
            ) AS DOUBLE
        )
    ) AS maximum_rejection_percentage

FROM read_parquet('data/processed/clean_transactions.parquet')

WHERE UPPER(TRIM(TYPE)) IN ('PUR', 'BUY', 'PURCHASE')
    AND MARKET IS NOT NULL
    AND GRADE IS NOT NULL
    AND REJECT_PCT IS NOT NULL

GROUP BY
    transaction_month,
    collection_point,
    grade

ORDER BY
    transaction_month,
    collection_point,
    grade;