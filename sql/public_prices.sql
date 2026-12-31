-- Public Agmarknet tables (BRD R6-R9). Run by src/load_agmarknet.py after the checks pass.
-- Parameters, filled from src/units.py so the conversion lives in one place:
--   {qtl_kg}   kg in one quintal   (prices are Rs per quintal)
--   {tonne_kg} kg in one tonne     (arrivals are Metric Tonnes)
--   {period_start}, {period_end}   the twelve months of the client files
-- Source view stg_agmarknet is defined in the loader: text columns turned into numbers and dates.

-- 1. One row per market, variety and day. Prices in Rs per kg, arrivals in kg.
CREATE OR REPLACE TABLE public_price_daily AS
SELECT
    market,
    district,
    arrival_date                          AS market_date,
    variety,
    grade,
    price_min                             AS min_price_rs_qtl,
    price_max                             AS max_price_rs_qtl,
    price_modal                           AS modal_price_rs_qtl,
    price_min   / {qtl_kg}                AS min_price_rs_kg,
    price_max   / {qtl_kg}                AS max_price_rs_kg,
    price_modal / {qtl_kg}                AS modal_price_rs_kg,
    arrival_qty                           AS arrivals_tonnes,
    arrival_qty * {tonne_kg}              AS arrivals_kg,
    source_file,
    row_in_file
FROM stg_agmarknet
ORDER BY market, market_date;

-- 2. Days with no row, per market. Listed, never filled (BRD A.2, R7).
CREATE OR REPLACE TABLE public_missing_days AS
SELECT m.market, d.day AS missing_date, dayname(d.day) AS weekday
FROM (SELECT DISTINCT market FROM public_price_daily) m
CROSS JOIN (SELECT CAST(unnest(generate_series(DATE '{period_start}', DATE '{period_end}', INTERVAL 1 DAY)) AS DATE) AS day) d
WHERE NOT EXISTS (
    SELECT 1 FROM public_price_daily p WHERE p.market = m.market AND p.market_date = d.day)
ORDER BY m.market, d.day;

-- 3. Where each file came from and how complete it is (BRD R7).
CREATE OR REPLACE TABLE public_source_log AS
SELECT
    f.source_file, f.sha256, f.downloaded_on, f.source_system,
    p.market, p.district,
    COUNT(*)                         AS rows_loaded,
    COUNT(DISTINCT p.market_date)    AS days_present,
    MIN(p.market_date)               AS first_date,
    MAX(p.market_date)               AS last_date,
    (SELECT COUNT(*) FROM public_missing_days g WHERE g.market = p.market) AS days_missing
FROM public_price_daily p
JOIN agmarknet_files f USING (source_file)
GROUP BY ALL
ORDER BY p.market;
