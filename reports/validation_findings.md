HarvestIQ – Data Validation Findings

Project: HarvestIQ Phase 1 – Data Foundation and Market Analytics
Client: Kolar Fresh Agro Aggregators Pvt. Ltd.
Validation Task: Task 3 – Data Validation
Finding ID: VAL_AMOUNT_RATIO_001
Status: Requires Business Rule Confirmation
Severity: Medium
Date Identified: 30 December 2026

⸻

1. Validation Finding: Systematic AMOUNT-to-QTY-RATE Ratio Discrepancy

Description

Transaction records exhibit systematic deviations between the recorded AMOUNT and the direct product of QTY and RATE.

The validation analysis identified recurring ratio patterns across transaction units, varieties, grades, and monthly source files.

The ratio is calculated as:

[
\text{Ratio} = \frac{\text{AMOUNT}}{\text{QTY} \times \text{RATE}}
]

A ratio of 1.00 indicates that the recorded amount matches the direct calculation of quantity multiplied by rate. Ratios significantly different from 1.00 may indicate different rate calculation bases, unit conversions, or business-specific transaction conventions.

⸻

2. Observed Patterns

2.1 Dominant Ratio Distribution

The overall ratio distribution for purchase transactions revealed the following dominant patterns:

UNIT	Dominant Ratio	Count	Observation
crates	1.000	2,070	AMOUNT matches QTY × RATE
crates	0.150	232	AMOUNT is approximately 15% of QTY × RATE
crates	15.000	171	AMOUNT is approximately 15 times QTY × RATE
kg	0.067	604	AMOUNT is approximately QTY × RATE divided by 15
kg	1.000	269	AMOUNT matches QTY × RATE
kg	0.010	84	AMOUNT is approximately 1% of QTY × RATE
qtl	6.667	231	AMOUNT is approximately 6.66667 times QTY × RATE
qtl	1.000	19	AMOUNT matches QTY × RATE
qtl	100.000	21	AMOUNT is approximately 100 times QTY × RATE

These patterns were observed across multiple varieties and grades.

2.2 Monthly Pattern Consistency

The dominant ratio patterns were also examined across the monthly source files from December 2025 to November 2026.

Recurring patterns were observed throughout the examined period:

* Crates: Ratios around 0.15, 1.00, and 15.00 appeared in multiple months.
* Kg: Ratios around 0.01, 0.06667, and 1.00 appeared in multiple months.
* Qtl: Ratios around 1.00, 6.66667, and 100.00 appeared in multiple months.

The recurring monthly patterns suggest that the discrepancy may be systematic rather than limited to isolated transaction records.

The observed conversion factors may be related to unit conversion or rate-basis differences. However, their business meaning has not yet been confirmed.

⸻

3. Investigation

The ratio patterns were analyzed using the cleaned transaction dataset:

data/processed/clean_transactions.parquet

Monthly source files examined:

KFA_trades_2025_12.csv to KFA_trades_2026_11.csv

The investigation included:

1. Filtering purchase transactions using transaction types PUR, BUY, and PURCHASE.
2. Calculating the ratio between AMOUNT and QTY × RATE.
3. Grouping the results by transaction unit.
4. Identifying dominant ratio patterns.
5. Examining ratio distributions across monthly source files.
6. Comparing recurring patterns across units.

The analysis revealed multiple recurring ratio patterns, including values approximately equal to 1, 15, 1/15, 0.15, 100, and 100/15.

These patterns suggest possible unit conversion or rate-basis differences.

However, the investigation does not establish which calculation basis is correct. The business meaning of these conversion factors must be confirmed by the client.

⸻

4. Business Impact

The discrepancy may affect the accuracy of the following HarvestIQ analytics:

* Price paid per kilogram
* Price received per kilogram
* Gross margin calculations
* Collection-point profitability
* Market price comparisons
* Rejection-adjusted profitability analysis

Incorrect interpretation of the AMOUNT field could result in misleading financial analytics.

In particular, the discrepancy may affect the reliability of profitability comparisons across collection points and the identification of locations with lower or higher margins.

Therefore, the AMOUNT calculation basis must be clarified before finalizing financial measures.

⸻

5. Recommended Action

The following actions are recommended:

1. Confirm the RATE calculation basis with the client.
2. Verify the intended unit conversion rules for Crates, Kg, and Qtl.
3. Determine whether the observed ratios represent valid business-specific calculation conventions.
4. Identify transactions that do not follow the confirmed business rule.
5. Flag suspicious records for review.
6. Avoid automatically modifying AMOUNT values.
7. Preserve the original transaction records.
8. Reassess the validation rule after the business rules are confirmed.

⸻

6. Validation Rule

Attribute	Value
Rule ID	VAL_AMOUNT_RATIO_001
Column	AMOUNT
Related Columns	QTY, UNIT, RATE
Check	Compare AMOUNT with QTY × RATE
Severity	Medium
Status	Requires Business Rule Confirmation
Action	Flag for review; do not automatically correct

The validation rule is currently treated as an investigation finding rather than a definitive error check because the expected calculation logic has not yet been established.

⸻

7. Current Conclusion

Systematic AMOUNT-to-QTY × RATE ratio discrepancies have been identified in the transaction dataset.

The observed ratios are consistent across multiple units and monthly source files from December 2025 to November 2026. This suggests that the discrepancies may be related to business-specific conversion rules or rate calculation bases rather than isolated data-entry errors.

The finding remains unresolved until the client confirms the intended rate basis and conversion logic.

No transaction amounts have been automatically modified as part of this investigation.

Final Finding Status: Requires Business Rule Confirmation.