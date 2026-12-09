# Building the report in Power BI Desktop

The repository does not contain a `.pbix` file. These steps build one from the
files here. They take about an hour, most of it spent laying out the visuals.

You need Power BI Desktop on Windows. The steps were written against the 2024-2025
versions; menu names may move a little in other versions.

## 1. Load the tables

1. Copy the `data` folder somewhere, for example `C:\melhem-pharmacy-bi\data\`.
2. **Home > Transform data** opens Power Query.
3. **Home > New source > Blank query**. Open **Advanced editor** and paste
   `powerquery/DataFolder.pq`. Change the path to your folder, keeping the
   trailing backslash. Rename the query to `DataFolder`.
4. Do the same for each of the other eight `.pq` files. Name each query after its
   file: `dim_date`, `dim_pharmacy`, `dim_product`, `fact_sales_day`,
   `fact_receipts_hour`, `fact_stock_month`, `fact_writeoff`, `fact_target_month`.
5. **Close & Apply**. The sales table has about 521,000 rows. Loading it takes
   a few seconds.

The type steps use the `en-US` culture on purpose. With Azerbaijani or Russian
regional settings Windows expects a decimal comma, and `12.49` would otherwise
load as text or as 1249.

## 2. Model

### Relationships

All are many-to-one, single direction, from the dimension to the fact.

| From (many) | To (one) |
|---|---|
| `fact_sales_day[date_key]` | `dim_date[date_key]` |
| `fact_sales_day[pharmacy_code]` | `dim_pharmacy[pharmacy_code]` |
| `fact_sales_day[sku]` | `dim_product[sku]` |
| `fact_receipts_hour[date_key]` | `dim_date[date_key]` |
| `fact_receipts_hour[pharmacy_code]` | `dim_pharmacy[pharmacy_code]` |
| `fact_stock_month[date_key]` | `dim_date[date_key]` |
| `fact_stock_month[pharmacy_code]` | `dim_pharmacy[pharmacy_code]` |
| `fact_stock_month[sku]` | `dim_product[sku]` |
| `fact_writeoff[date_key]` | `dim_date[date_key]` |
| `fact_writeoff[pharmacy_code]` | `dim_pharmacy[pharmacy_code]` |
| `fact_writeoff[sku]` | `dim_product[sku]` |
| `fact_target_month[date_key]` | `dim_date[date_key]` |
| `fact_target_month[pharmacy_code]` | `dim_pharmacy[pharmacy_code]` |

Desktop may detect some of these by itself. Check the list in **Model view >
Manage relationships** and delete anything else it guessed.

`fact_receipts_hour` and `fact_target_month` have no product key. Receipts are
counted per hour and pharmacy, and targets are set per pharmacy and month.

### Date table

Select `dim_date`, then **Table tools > Mark as date table** and choose the `date` column.

This step is required. The relationships use the integer `date_key`, so without
it `Net Sales LY` keeps the year filter and returns blank whenever a year is
selected.

### Columns

- Sort `dim_date[month_label]` by `month_no`, and `dim_date[weekday_name]` by `weekday_no`
  (**Column tools > Sort by column**).
- Set `sku`, `hour`, `year`, `month_no`, `iso_week`, `weekday_no` and `floor_area_m2` to
  **Don't summarize**.
- Set the data category of `dim_pharmacy[city]` to **City**.
- Hide the keys in the fact tables (`date_key`, `pharmacy_code`, `sku`) so that
  report users take them from the dimensions.

## 3. Measures

1. Open **DAX query view**, paste the whole of `model/measures.dax` and run it.
2. The result has one row per year. Compare it with `docs/expected_values.md`.
   If the numbers match, the tables, relationships and date table are set up
   correctly.
3. Save the measures to the model. Recent versions show
   **Update model: Add new measure** above each `MEASURE` line, plus an option
   to add them all. In older versions, create each one with **New measure** and
   copy its expression.
4. Set the format string of each measure from the `-- format:` line above it.

Suggested display folders: *Sales*, *Growth*, *Assortment*, *Traffic*, *Target*,
*Stock*, the same as the comment headings in the file.

## 4. Pages

The pictures in `docs/preview_*.png` show the intended layout. They were drawn
with matplotlib from the same CSVs, so the numbers in them are the ones the
report should show.

Each page has a slicer row at the top: `dim_date[year]`, `dim_pharmacy[city]`,
`dim_pharmacy[site_type]`.

### Chain overview (`preview_1_overview.png`)

- Cards: `Net Sales`, `LFL Growth %`, `Gross Margin %`, `Average Basket`,
  `Target Attainment %`, `Loyalty Card %`.
- Line chart: X `dim_date[month_label]`, Y `Net Sales` and `Net Sales LY`.
- Bar chart: Y `dim_pharmacy[pharmacy_name]`, X `Net Sales`, sorted descending.
- Bar chart: Y `dim_pharmacy[pharmacy_name]`, X `Target Gap %`. Use conditional
  formatting on the bar colour: blue above zero, red below.

### Therapy areas and seasons (`preview_2_therapy_areas.png`)

- Matrix: rows `dim_product[therapy_area]`, columns `dim_date[month_label]`,
  values `Seasonality Index`. Use background colour as a diverging scale: blue
  at 0.5, grey at 1, red at 2. Clear the year slicer for this page, or set it to
  both years.
- Bar chart: Y `therapy_area`, X `Net Sales`, with a visual filter `year = 2025`.
- Table: `therapy_area`, `Net Sales YoY %`, `Generic Share of Units`.

### When customers come (`preview_3_traffic.png`)

- Four matrices: rows `dim_date[weekday_name]`, columns `fact_receipts_hour[hour]`,
  values `Receipt Count` shown as **Percent of grand total**, background colour as
  a one-hue scale. Give each matrix a visual filter on `site_type`.
- Line chart: X `dim_date[month_start]`, Y `Loyalty Card %`.
- Bar chart: Y `pharmacy_name`, X `Average Basket`.

### Stock and expiry (`preview_4_stock.png`)

- Stacked column chart: X `dim_date[month_start]`, Y `Write-off Cost`, legend
  `fact_writeoff[reason]`.
- Bar chart: Y `therapy_area`, X `Days of Cover`.
- Table: `dim_product[product_name]`, `therapy_area`, `Stock Units`,
  `Expiring within 90 Days %`. Visual filters: `Stock Units` at least 20, and
  top 8 products by `Expiring within 90 Days %`.

## 5. Checks after building

Each of these tests one of the guards written into the measures:

| Do this | Expect |
|---|---|
| EVALUATE query from step 3 | the values in `docs/expected_values.md` |
| Select only Binagadi or Mingachevir | `LFL Growth %` and `LFL Volume Growth %` blank (they opened in 2024) |
| Select a therapy area or a product | `Average Basket` and `Target Attainment %` blank |
| Put `dim_date[date]` in a table with `Target Attainment %`, one month selected | blank on every day row, a value in the total |
| Table of products with `Stock at Cost`, year 2025 | Bronxil syrup 100 ml blank (recalled in March) |
| Card `Net Sales YoY %` with year 2024 | blank (the data starts in 2024) |

Save the file as `melhem_pharmacy.pbix`. Keep it out of git if the repository
is public: it holds a copy of all the data and can get large.
