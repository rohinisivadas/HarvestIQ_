# Decision log: units and farmer codes

Status: **Team** = our decision, **Client** = answered by the client, **Open** = waiting for the client.

| ID | Date | Decision | Why / source | Status |
|---|---|---|---|---|
| U-01 | 2026-12-20 | All quantities are kilograms. | BRD R5. | Client |
| U-02 | 2026-12-20 | 1 crate = 15 kg; 1 quintal = 100 kg. | BRD business rule 1; BRD abbreviations. | Client |
| U-03 | 2026-12-20 | Agmarknet arrivals (Metric Tonnes) x 1,000 to kg. | Public data guide: arrivals may be tonnes or quintals; the downloaded files say Metric Tonnes. | Team |
| U-04 | 2026-12-20 | "MT" is not treated as tonnes. | BRD defines MT as modern trade. | Team |
| U-05 | 2026-12-20 | The unit label in UNIT is trusted. Quantities are not corrected here. | Quantity checks belong to the validation rules. | Team |
| F-01 | 2026-12-20 | Farmer codes are F001... assigned to the client's sorted PARTY_CODEs. | Repeatable rebuild (BRD A.3); codes not names (R11, A.4). | Team |
| F-02 | 2026-12-20 | 188 purchase rows with no PARTY_CODE are matched by mobile number, only where the mobile belongs to one code. | Mobile maps to exactly one client code in the data. | Team |
| F-03 | 2026-12-20 | 33 purchase rows with neither code nor mobile get `F-UNKNOWN` and are flagged. Not set aside, not guessed. | Names are not unique (111 distinct names on purchase rows for 420 farmers), so matching by name is unsafe. | Team |
| F-04 | 2026-12-20 | 10 client codes carry more than one name. The code wins; the names are ignored. | Names are personal data and not reliable keys. | Team |
| F-05 | 2026-12-20 | Sale rows get no farmer code. Buyers are not farmers. | BRD R9, R11. | Team |
| F-06 | 2026-12-20 | The code map is stored in `data/private/` (git-ignored) and holds no names or phones. | BRD A.4. | Team |
| F-07 | 2026-12-20 | VILLAGE is not carried into clean tables for now. | It can identify a farmer; BRD does not list it. | **Open**: ask Ms. Gowda |
| F-08 | 2026-12-20 | Duplicates and test rows still get codes and kg. Shruti's labels set them aside later. Codes are built from all raw rows so a set-aside row never shifts another farmer's code. | Keeps the work independent of the labelling task. | Team |
| P-01 | 2026-12-20 | Leak check ignores the client's placeholder names (test, demo, dummy, sample). | They are ordinary words, not farmers. | Team |
| A-01 | 2026-12-26 | Public data comes from one source only: the Agmarknet portal Daily Price Arrival Report, one file per market, 1 Dec 2025 to 30 Nov 2026. CEDA and data.gov.in are not used. | Data guide: one main source, others only for gaps; no gaps needed filling. | Team |
| A-02 | 2026-12-26 | Public files are kept unedited in `data/public/agmarknet/`, with the download date in the name and SHA-256 in `CHECKSUMS.sha256`. The loader stops if a checksum changes. | BRD A.2; data guide steps 3 and 6. | Team |
| A-03 | 2026-12-26 | Prices are divided by 100 (Rs per quintal to Rs per kg) and arrivals multiplied by 1,000 (tonnes to kg), using `units.py`. Original columns are kept. | BRD R8, R5. | Client |
| A-04 | 2026-12-26 | Market names need no mapping: the files say "Kolar APMC" and "Chintamani APMC", as in the BRD. | Data guide step 2. | Team |
| A-05 | 2026-12-26 | Missing days are listed in `public_missing_days` and never filled. Chintamani has 8; Kolar has none. If the previous trading day is used later, it will be counted and reported. | BRD A.2, R7; data guide step 5. | Team |
| A-06 | 2026-12-26 | Comparison series is Agmarknet Tomato / Local. Kolar reports Hybrid on 15 and 16 Apr 2026 only; those two rows are kept as the day's only row and flagged. | Data guide section 4: choose one variety and write it down. | **Open**: confirm with Ms. Gowda |
| A-07 | 2026-12-26 | Public data stops at 30 Nov 2026 to match the client's twelve months. December 2026 prices are not downloaded. | BRD A.2 says "to the latest date available". | **Open**: ask whether to extend |
| A-08 | 2026-12-26 | Downloaded on 20 Dec 2026 (date the files were supplied to the project). | Needed for R7. | **Open**: correct if the true download date differs |
