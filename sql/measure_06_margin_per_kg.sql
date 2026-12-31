WITH raw AS (
    SELECT
        TXN_NO,
        CAST(TXN_DATE AS DATE) AS txn_date,
        DATE_TRUNC('month', CAST(TXN_DATE AS DATE)) AS transaction_month,
        UPPER(TRIM(TYPE)) AS txn_type,
        TRIM(PARTY_NAME) AS party_name,
        TRIM(MARKET) AS market,
        TRIM(GRADE) AS grade,
        TRY_CAST(QTY AS DOUBLE) AS qty,
        LOWER(TRIM(UNIT)) AS unit_norm,
        TRY_CAST(RATE AS DOUBLE) AS rate,
        TRY_CAST(AMOUNT AS DOUBLE) AS amount,
        TRY_CAST(
            REPLACE(
                REPLACE(LOWER(TRIM(REJECT_PCT)), ' pct', ''),
                '%', ''
            ) AS DOUBLE
        ) AS rejection_pct
    FROM read_parquet('data/processed/clean_transactions.parquet')
    WHERE TXN_DATE IS NOT NULL
      AND PARTY_NAME IS NOT NULL
      AND NOT REGEXP_MATCHES(LOWER(TRIM(PARTY_NAME)), 'test|demo')
),
normalized AS (
    SELECT *,
        CASE
            WHEN unit_norm IN ('crate', 'crates') THEN 15.0
            WHEN unit_norm IN ('kg', 'kgs', 'kilogram', 'kilograms') THEN 1.0
            WHEN unit_norm IN ('qtl', 'quintal', 'quintals') THEN 100.0
            ELSE NULL
        END AS kg_per_unit,
        CASE
            WHEN amount IS NULL OR qty IS NULL OR rate IS NULL OR qty = 0 THEN NULL
            ELSE amount / (qty * rate)
        END AS amount_rate_ratio
    FROM raw
),
screened AS (
    SELECT *,
        CASE
            WHEN amount_rate_ratio IS NULL THEN 'MISSING_RATIO'
            WHEN ABS(amount_rate_ratio - 1.0) <= 0.05 THEN 'EXPECTED_FACTOR'
            WHEN ABS(amount_rate_ratio - 15.0) <= 0.75 THEN 'EXPECTED_FACTOR'
            WHEN ABS(amount_rate_ratio - 100.0) <= 5.0 THEN 'EXPECTED_FACTOR'
            WHEN ABS(amount_rate_ratio - 1000.0) <= 50.0 THEN 'EXPECTED_FACTOR'
            WHEN ABS(amount_rate_ratio - (100.0 / 15.0)) <= 0.35 THEN 'EXPECTED_FACTOR'
            WHEN ABS(amount_rate_ratio - (1.0 / 15.0)) <= 0.0035 THEN 'EXPECTED_FACTOR'
            ELSE 'UNRELIABLE_AMOUNT_RATIO'
        END AS amount_quality_flag
    FROM normalized
),
purchase_month AS (
    SELECT
        transaction_month,
        SUM(qty * kg_per_unit) AS purchase_quantity_kg,
        SUM(amount) AS purchase_amount_total,
        SUM(amount) / NULLIF(SUM(qty * kg_per_unit), 0) AS purchase_cost_per_kg_purchased,
        SUM(
            CASE
                WHEN rejection_pct BETWEEN 0 AND 100
                THEN (qty * kg_per_unit) * rejection_pct / 100.0
                ELSE 0
            END
        ) AS rejected_quantity_kg,
        SUM(
            CASE
                WHEN rejection_pct BETWEEN 0 AND 100
                THEN qty * kg_per_unit
                ELSE 0
            END
        ) AS valid_rejection_quantity_kg,
        SUM(
            CASE
                WHEN rejection_pct BETWEEN 0 AND 100
                THEN (qty * kg_per_unit) * (1.0 - rejection_pct / 100.0)
                ELSE qty * kg_per_unit
            END
        ) AS good_quantity_kg,
        SUM(
            CASE
                WHEN rejection_pct BETWEEN 0 AND 100
                THEN (qty * kg_per_unit) * rejection_pct / 100.0
                ELSE 0
            END
        ) / NULLIF(SUM(
            CASE
                WHEN rejection_pct BETWEEN 0 AND 100
                THEN qty * kg_per_unit
                ELSE 0
            END
        ), 0) * 100.0 AS average_rejection_percentage,
        SUM(amount) / NULLIF(SUM(
            CASE
                WHEN rejection_pct BETWEEN 0 AND 100
                THEN (qty * kg_per_unit) * (1.0 - rejection_pct / 100.0)
                ELSE qty * kg_per_unit
            END
        ), 0) AS purchase_cost_per_kg_good_tomatoes,
        COUNT(*) AS purchase_transaction_count,
        COUNT(*) FILTER (WHERE amount_quality_flag = 'UNRELIABLE_AMOUNT_RATIO')
            AS unreliable_purchase_amount_count
    FROM screened
    WHERE txn_type IN ('PUR', 'BUY', 'PURCHASE')
      AND kg_per_unit IS NOT NULL
      AND qty > 0
      AND amount IS NOT NULL
    GROUP BY transaction_month
),
sale_month_buyer AS (
    SELECT
        transaction_month,
        party_name AS buyer,
        COALESCE(market, 'Not recorded') AS sale_market,
        SUM(qty * kg_per_unit) AS sale_quantity_kg,
        SUM(amount) AS sale_amount_total,
        SUM(amount) / NULLIF(SUM(qty * kg_per_unit), 0) AS sale_price_per_kg,
        COUNT(*) AS sale_transaction_count,
        COUNT(*) FILTER (WHERE amount_quality_flag = 'UNRELIABLE_AMOUNT_RATIO')
            AS unreliable_sale_amount_count,
        COUNT(*) FILTER (WHERE amount_quality_flag = 'MISSING_RATIO')
            AS missing_sale_ratio_count,
        CASE
            WHEN REGEXP_MATCHES(LOWER(COALESCE(party_name, '') || ' ' || COALESCE(market, '')), 'delhi')
                THEN 1.20
            WHEN REGEXP_MATCHES(LOWER(COALESCE(party_name, '') || ' ' || COALESCE(market, '')), 'hyderabad|chennai')
                THEN 0.70
            WHEN REGEXP_MATCHES(LOWER(COALESCE(party_name, '') || ' ' || COALESCE(market, '')), 'local|kolar|hosur')
                THEN 0.15
            ELSE NULL
        END AS freight_per_kg,
        CASE
            WHEN REGEXP_MATCHES(LOWER(COALESCE(party_name, '') || ' ' || COALESCE(market, '')), 'sauce factory')
                THEN TRUE
            ELSE FALSE
        END AS is_sauce_factory
    FROM screened
    WHERE txn_type IN ('SALE', 'DISPATCH')
      AND kg_per_unit IS NOT NULL
      AND qty > 0
      AND amount IS NOT NULL
    GROUP BY transaction_month, party_name, market
),
sauce_recovery_month AS (
    SELECT
        transaction_month,
        SUM(sale_amount_total) AS sauce_factory_recovery_amount,
        SUM(sale_quantity_kg) AS sauce_factory_recovered_quantity_kg,
        SUM(sale_amount_total) / NULLIF(SUM(sale_quantity_kg), 0)
            AS sauce_factory_recovery_per_kg_rejected
    FROM sale_month_buyer
    WHERE is_sauce_factory
    GROUP BY transaction_month
),
non_sauce_month_quantity AS (
    SELECT
        transaction_month,
        SUM(sale_quantity_kg) AS non_sauce_factory_sale_quantity_kg
    FROM sale_month_buyer
    WHERE NOT is_sauce_factory
    GROUP BY transaction_month
)
SELECT
    s.transaction_month,
    s.buyer,
    s.sale_market,
    s.sale_quantity_kg,
    s.sale_transaction_count,
    s.sale_amount_total,
    s.sale_price_per_kg,
    p.purchase_cost_per_kg_purchased,
    p.average_rejection_percentage,
    p.purchase_cost_per_kg_good_tomatoes,
    s.freight_per_kg,
    COALESCE(sr.sauce_factory_recovery_amount, 0.0)
        * s.sale_quantity_kg
        / NULLIF(nq.non_sauce_factory_sale_quantity_kg, 0)
        / NULLIF(s.sale_quantity_kg, 0)
        AS allocated_sauce_factory_recovery_per_kg,
    s.sale_price_per_kg
      - p.purchase_cost_per_kg_good_tomatoes
      - s.freight_per_kg
      + (
          COALESCE(sr.sauce_factory_recovery_amount, 0.0)
          / NULLIF(nq.non_sauce_factory_sale_quantity_kg, 0)
        ) AS margin_per_kg_sold,
    s.unreliable_sale_amount_count,
    p.unreliable_purchase_amount_count,
    s.missing_sale_ratio_count,
    CASE
        WHEN s.freight_per_kg IS NULL THEN 'CHECK_FREIGHT_DESTINATION'
        WHEN s.unreliable_sale_amount_count > 0
          OR p.unreliable_purchase_amount_count > 0 THEN 'FLAG_UNRELIABLE_AMOUNT'
        WHEN p.average_rejection_percentage IS NULL
          OR p.valid_rejection_quantity_kg < p.purchase_quantity_kg
            THEN 'MISSING_OR_PARTIAL_REJECTION_DATA'
        WHEN p.average_rejection_percentage >= 100 THEN 'INVALID_REJECTION_PERCENTAGE'
        ELSE 'OK'
    END AS data_quality_flag
FROM sale_month_buyer s
LEFT JOIN purchase_month p
    ON s.transaction_month = p.transaction_month
LEFT JOIN sauce_recovery_month sr
    ON s.transaction_month = sr.transaction_month
LEFT JOIN non_sauce_month_quantity nq
    ON s.transaction_month = nq.transaction_month
WHERE NOT s.is_sauce_factory
ORDER BY s.transaction_month, s.buyer;
