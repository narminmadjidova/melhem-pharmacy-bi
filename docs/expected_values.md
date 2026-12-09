# Expected values

Computed with pandas by `checks/expected_values.py` from the CSVs in `data/`.
The EVALUATE query at the end of `model/measures.dax` should give the same numbers
(it rounds percentages to four decimals, shown here as percent).

| Measure | 2024 | 2025 |
|---|---:|---:|
| Net Sales | 7,437,940 | 8,981,923 |
| Gross Margin % | 31.04 % | 31.84 % |
| Discount % | 2.12 % | 2.37 % |
| Net Sales YoY % | (blank) | 20.76 % |
| LFL Growth % | (blank) | 9.72 % |
| Price Effect % | 0.00 % | 4.50 % |
| LFL Volume Growth % | (blank) | 5.28 % |
| Receipt Count | 347,428 | 403,746 |
| Average Basket | 21.41 | 22.25 |
| Items per Receipt | 1.70 | 1.70 |
| Loyalty Card % | 26.75 % | 35.55 % |
| Target Attainment % | 98.66 % | 100.74 % |
| Generic Share of Units | 52.50 % | 52.62 % |
| Rx Share of Sales | 35.13 % | 34.61 % |
| Stock at Cost | 775,831 | 886,835 |
| Days of Cover | 55.4 | 52.9 |
| Expiring within 90 Days % | 4.26 % | 4.03 % |
| Write-off Cost | 80,258 | 103,353 |
| Write-off % of Cost of Sales | 1.56 % | 1.69 % |

## Pharmacies, 2025

| Rank | Pharmacy | Site | Net Sales | YoY | Target Attainment | Net Sales per m2 |
|---:|---|---|---:|---:|---:|---:|
| 1 | Melhem City Mall | MALL | 1,292,117 | 9.87 % | 98.12 % | 9,789 |
| 2 | Melhem Central Clinic | HOSPITAL | 1,236,600 | 10.29 % | 104.32 % | 21,321 |
| 3 | Melhem Nasimi | STREET | 1,115,893 | 9.54 % | 100.15 % | 11,624 |
| 4 | Melhem Yasamal | STREET | 975,617 | 9.64 % | 96.73 % | 13,184 |
| 5 | Melhem Narimanov Metro | METRO | 894,459 | 9.50 % | 99.32 % | 18,635 |
| 6 | Melhem Binagadi | STREET | 838,608 | 113.25 % | 100.90 % | 10,353 |
| 7 | Melhem Sumgait Centre | STREET | 760,257 | 8.82 % | 99.67 % | 8,639 |
| 8 | Melhem Ganja Hospital | HOSPITAL | 745,291 | 11.41 % | 106.61 % | 14,333 |
| 9 | Melhem Ganja Nizami | STREET | 579,397 | 8.02 % | 100.75 % | 6,298 |
| 10 | Melhem Mingachevir | STREET | 543,684 | 360.20 % | 104.19 % | 7,767 |
