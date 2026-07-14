# Power BI Dashboard Build Guide
### ABC Retail — Store Location Expansion Analysis

> A `.pbix` file is a binary format tied to a local Power BI Desktop
> installation and can't be generated outside of it. This guide gets you
> from the CSVs in `/data` and `/outputs` to the finished 5-page dashboard
> in **~30–45 minutes**. Every number, column, and measure referenced below
> already exists in this repo.

## 1. Get Data

Power BI Desktop → **Get Data → Folder** → point at this repo's `/data`
folder, then a second **Get Data → Text/CSV** for each file in `/outputs`
(`location_scores.csv`, `financial_feasibility.csv`). Load all 11 tables.

Alternatively, load everything into a database first using `/sql/01_schema.sql`
+ `/sql/02_analysis_queries.sql`, then connect Power BI via **Get Data →
SQL Server / PostgreSQL** and import `vw_location_analysis` plus the base
tables — this better demonstrates the SQL skill if that matters for your
portfolio narrative.

## 2. Power Query transformations (Power Query Editor)

- `store_sales.month` → change type to **Date** (append `-01`, then Date type),
  used to build the `Calendar` date table.
- Merge queries are **not** needed for the model tables — keep them separate
  (star schema) and relate them in the Model view instead of merging in Power Query.
- `competitor_stores.dominant_competitor_brand` → trim/clean text.
- Add a conditional column `Tier Label` on `locations_master`:
  `if [tier] = 1 then "Metro Premium" else if [tier] = 2 then "Secondary City" else "Emerging Town"`.
- Rename queries to match the DAX measures doc exactly (case-sensitive references).

## 3. Model view — relationships

Set `locations_master[location_id]` as the **one** side, related to the
`location_id` column in every other table (all one-to-many, single direction).
Build a `Calendar` table from `store_sales[month]` (Modeling → New Table):

```DAX
Calendar =
CALENDAR ( MIN ( store_sales[month] ), MAX ( store_sales[month] ) )
```

Mark it as a **Date Table** (Table tools → Mark as Date Table), and relate
`Calendar[Date]` to `store_sales[month]`.

## 4. Add all DAX measures

Copy every measure from `DAX_measures.md` into a dedicated `_Measures` table.

## 5. Build the 5 pages

### Page 1 — Executive Summary
- 4 KPI cards: `Total Stores`, `Total Revenue`, `Portfolio ROI %`, `Average Sales per Store`
- Line chart: `Total Revenue` by `Calendar[Date]`, one line per `location_id` (top 5)
- Map visual (Bing/ArcGIS): bubble size = `Total Revenue`, location = `city`
- Slicers: `city`, `tier`

### Page 2 — Market Analysis
- 3 KPI cards: `Avg Population Density`, `Avg Household Income (BDT)`, `Purchasing Power Index`
- Bar chart: `Avg Catchment Population` by `area_name`, sorted descending
- Scatter chart: X = `avg_monthly_household_income_bdt`, Y = `catchment_population_3km`,
  size = `avg_daily_footfall`, one bubble per location — classic
  "market attractiveness" scatter
- Filled map or heat map: `purchasing_power_index` by `city`

### Page 3 — Competitor Analysis
- 3 KPI cards: `Total Competitor Count`, `Avg Competitor Distance (km)`, `Avg Competitor Market Share %`
- Bar chart: `competitor_count_1km` by `area_name`
- Donut chart: count of locations by `dominant_competitor_brand`
- Table: `area_name`, `competitor_count_1km`, `avg_competitor_market_share_pct`,
  `Available Market Share %`, conditionally formatted (red = high saturation)

### Page 4 — Location Score
- Stacked bar chart: one bar per `area_name`, segments = the 5 weighted
  sub-scores (`Score - Population (30%)` … `Score - Traffic (15%)`) — this
  visually shows *why* each location scored the way it did
- Ranked table: `area_name`, `city`, `location_score`, `Location Rank`
- (Optional) 5 What-If parameter slicers per the note in `DAX_measures.md`
  so viewers can re-weight the model live

### Page 5 — Final Recommendation + Financial Feasibility
- Card: `Recommended Store` name (top-ranked location)
- Table: Store A / B / C comparison — `location_score`, `NPV (BDT)`,
  `ROI %`, `Payback Period (Years)`, `Feasibility Status` (conditional icons)
- Waterfall or column chart: 5-year projected sales trajectory per store
  (`year1_sales_bdt` → `year5_sales_bdt`, if you expand `financial_feasibility`
  into a yearly table — see note below)
- Card/gauge: `Break-even Monthly Sales (BDT)` vs actual predicted monthly sales

> **Tip:** `financial_feasibility.csv` only has Year 1 and Year 5 columns.
> For a true 5-year waterfall, re-run `python/02_location_scoring_and_feasibility.py`
> with a small edit to also export the `yearly` list per store to a long-format
> CSV (`store_label, year, net_income_bdt`) — one loop, ~5 lines.

## 6. Formatting & theme

- Use a consistent brand color: e.g. deep green (`#1B5E20`) for "good/feasible"
  and amber/red for "needs review" (matches `Feasibility Status`).
- Apply a Power BI theme JSON (View → Themes → Browse for themes) for
  consistent fonts/colors across all 5 pages.
- Set page size to 16:9, add a title text box + ABC Retail logo placeholder
  on every page header.

## 7. Publish

File → Publish → Power BI Service, or File → Export → PDF for a static
portfolio artifact. Include a screenshot export in `/docs/screenshots/`
in this repo for your GitHub README.
