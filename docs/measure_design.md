HarvestIQ – Measure Design Document

Project: HarvestIQ Phase 1 – Data Foundation and Market Analytics
Version: 1.0.0
Source Dataset: data/processed/clean_transactions.parquet



R12 – Purchase Price vs Market Price

Objective

Compare the company's average purchase price per kg with the Kolar APMC modal market price to evaluate procurement price competitiveness.

Dimensions

* Transaction Date
* Grade
* Collection Point

Measures

* Purchase Price per kg
* Modal Market Price per kg
* Price Difference per kg
* Total Purchase Quantity (kg)
* Transaction Count

Calculation

* Purchase Price per kg = Total Purchase Amount / Total Purchase Quantity (kg)
* Price Difference per kg = Purchase Price per kg - Modal Market Price per kg
* Modal Market Price per kg = Kolar APMC modal price converted to kg

SQL File

sql/r12_purchase_price_vs_market.sql

Output File

data/outputs/r12_purchase_price_vs_market.csv

Validation

* Total rows: 4320
* Missing values: 0
* Status: PASS

⸻

R13 – Sale Price by Buyer and Grade

Objective

Analyze sale prices across buyers, varieties, and grades to understand sales price variation and buyer-level performance.

Dimensions

* Party Code
* Party Name
* Variety
* Grade

Measures

* Transaction Count
* Total Quantity (kg)
* Total Amount
* Median Sale Price per kg
* Average Sale Price per kg
* Minimum Sale Price per kg
* Maximum Sale Price per kg

Calculation

* Average Sale Price per kg = Total Sale Amount / Total Sale Quantity (kg)
* Median Sale Price per kg = Median of transaction-level sale prices per kg
* Minimum Sale Price per kg = Minimum transaction-level sale price per kg
* Maximum Sale Price per kg = Maximum transaction-level sale price per kg

SQL File

sql/r13_sale_price_by_buyer_grade.sql

Output File

data/outputs/r13_sale_price_by_buyer_grade.csv

Validation

* Total rows: 692
* Missing values: 0
* Status: PASS

⸻

R14 – Payment Delays

Objective

Analyze payment timing to understand payment behavior and identify advance, timely, and delayed payments.

Dimensions

* Payment Category
* Party Name

Measures

* Transaction Count
* Average Payment Delay (days)
* Median Payment Delay (days)
* Minimum Payment Delay (days)
* Maximum Payment Delay (days)
* Advance Payment Count

Calculation

* Payment Delay (days) = Payment Date - Transaction Date
* Average Payment Delay = AVG(payment delay in days)
* Median Payment Delay = MEDIAN(payment delay in days)
* Advance Payment Count = Count of transactions where payment date precedes transaction date

SQL File

sql/measure_03_payment_delays.sql

Output File

data/outputs/r14_payment_delays.csv

Validation

* Total rows: 115
* Missing values: 0
* Status: PASS

⸻
⸻

R15 – Volume by Collection Point and Month

Objective

Analyze monthly purchase volume across different collection points to understand procurement patterns.

Dimensions

* Transaction Month
* Collection Point

Measures

* Transaction Count
* Unique Transaction Count
* Total Purchase Volume (kg)
* Average Purchase Volume (kg)
* Total Purchase Volume (tonnes)

Calculation

* Total Purchase Volume (kg) = SUM(QTY converted to kg)
* Average Purchase Volume (kg) = Total Purchase Volume / Transaction Count
* Total Purchase Volume (tonnes) = Total Purchase Volume (kg) / 1000

SQL File

sql/r15_volume_by_collection_point_month.sql

Python File

src/run_r15.py

Output File

data/outputs/r15_volume_by_collection_point_month.csv

Validation

* Total rows: 36
* Missing values: 0
* Status: PASS

⸻

R16 – Rejection Percentage by Collection Point, Month, and Grade

Objective

Analyze recorded rejection percentages across collection points, months, and grades.

Dimensions

* Transaction Month
* Collection Point
* Grade

Measures

* Transaction Count
* Rejection Data Count
* Average Rejection Percentage
* Minimum Rejection Percentage
* Maximum Rejection Percentage

Calculation

* Average Rejection Percentage = AVG(normalized REJECT_PCT)
* Minimum Rejection Percentage = MIN(normalized REJECT_PCT)
* Maximum Rejection Percentage = MAX(normalized REJECT_PCT)

Rejection values are normalized by removing percentage symbols and the pct suffix.

SQL File

sql/r16_rejection_by_collection_point_month_grade.sql

Python File

src/run_r16.py

Output File

data/outputs/r16_rejection_by_collection_point_month_grade.csv

Validation

* Total rows: 432
* Missing values: 0
* Status: PASS
⸻

R17 – Margin per kg Sold (Measure 06)

Objective

Estimate margin per kg sold by considering purchase cost, rejection-adjusted costs, freight estimates, and sauce-factory recovery allocation.

Dimensions

* Transaction Month
* Buyer
* Sale Market

Measures

* Sale Quantity (kg)
* Sale Transaction Count
* Sale Amount Total
* Sale Price per kg
* Purchase Cost per kg Purchased
* Average Rejection Percentage
* Freight per kg
* Margin per kg Sold

Calculation

* Sale Price per kg = Sale Amount Total / Sale Quantity (kg)
* Purchase Cost per kg Purchased = Purchase Cost allocated per kg purchased
* Rejection-adjusted purchase cost = Purchase cost adjusted using recorded rejection percentage
* Freight per kg = Estimated freight cost allocated per kg
* Margin per kg Sold = Sale Price per kg - Rejection-adjusted purchase cost - Freight per kg, subject to the documented recovery allocation assumptions

Freight values depend on destination mapping. Rows with missing freight estimates are flagged for review rather than treated as zero, to avoid overstating margin.

SQL File

sql/measure_06_margin_per_kg.sql

Output File

data/outputs/measure_06_margin_per_kg.csv

Validation

* Total rows: 429
* Missing values: 66 in freight_per_kg and 66 in margin_per_kg_sold
* Affected rows are flagged CHECK_FREIGHT_DESTINATION
* No output column is completely empty
* Status: PARTIAL PASS – freight destination mapping requires review

⸻

R18 – Company Purchase Price on Glut Days

Objective

Analyze company purchase prices on glut days to understand procurement pricing behavior during periods of high market arrivals.

Dimensions

* Glut Date
* Company Purchase Price per kg

Measures

* Purchase Price per kg
* Transaction Count

SQL File

sql/r18_glut_days_company_purchase_price.sql

Output File

data/outputs/r18_glut_days_company_purchase_price.csv

Validation

* Total rows: 677
* Missing values: 0
* Status: PASS

⸻
