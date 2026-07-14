# DAX Measures — ABC Retail Store Expansion Dashboard

Create a new **Measures table** (Modeling → New Table → name it `_Measures`) and
add all measures below to it, organized by dashboard page. Data types, currency
format `#,##0 "BDT"`, and percentage format `0.0%` unless noted.

Model relationships (Star Schema):
```
locations_master (1) ---- (*) population
                  (1) ---- (*) income
                  (1) ---- (*) traffic
                  (1) ---- (*) rental_price
                  (1) ---- (*) competitor_stores
                  (1) ---- (*) shopping_mall_data
                  (1) ---- (*) customer_footfall
                  (1) ---- (*) store_sales
                  (1) ---- (*) location_scores   <- from Python output
                  (1) ---- (*) financial_feasibility <- from Python output
```
All relationships are one-to-many from `locations_master[location_id]`. Import
`location_scores.csv` and `financial_feasibility.csv` from `/outputs` as their
own tables (they are Python-generated, pre-scored outputs — Power BI does not
need to re-derive the scoring logic, though the same weights are documented
here for transparency/what-if slicers).

---

## 1. Executive Summary page

```DAX
Total Stores =
DISTINCTCOUNT ( store_sales[location_id] )
```

```DAX
Total Revenue =
SUM ( store_sales[monthly_sales_bdt] )
```

```DAX
Average Sales per Store =
DIVIDE ( [Total Revenue], [Total Stores], 0 )
```

```DAX
Average Monthly Transactions =
AVERAGE ( store_sales[transactions_count] )
```

```DAX
Portfolio ROI % =
AVERAGE ( financial_feasibility[roi_5yr_pct] ) / 100
```

```DAX
Portfolio NPV (BDT) =
SUM ( financial_feasibility[npv_bdt] )
```

```DAX
Revenue MoM Growth % =
VAR CurrentRev = [Total Revenue]
VAR PrevRev =
    CALCULATE (
        [Total Revenue],
        DATEADD ( 'Calendar'[Date], -1, MONTH )
    )
RETURN
    DIVIDE ( CurrentRev - PrevRev, PrevRev, 0 )
```

> Build a `Calendar` date table (Modeling → New Table) from `store_sales[month]`
> and mark it as a Date Table so time-intelligence functions like `DATEADD` work.

---

## 2. Market Analysis page

```DAX
Avg Population Density =
AVERAGE ( population[population_density_per_sqkm] )
```

```DAX
Avg Catchment Population =
AVERAGE ( population[catchment_population_3km] )
```

```DAX
Avg Household Income (BDT) =
AVERAGE ( income[avg_monthly_household_income_bdt] )
```

```DAX
Purchasing Power Index =
AVERAGE ( income[purchasing_power_index] )
```

```DAX
High-Income Location Count =
CALCULATE (
    DISTINCTCOUNT ( income[location_id] ),
    income[purchasing_power_index] >= 70
)
```

---

## 3. Competitor Analysis page

```DAX
Total Competitor Count =
SUM ( competitor_stores[competitor_count_1km] )
```

```DAX
Avg Competitor Distance (km) =
AVERAGE ( competitor_stores[nearest_competitor_distance_km] )
```

```DAX
Avg Competitor Market Share % =
AVERAGE ( competitor_stores[avg_competitor_market_share_pct] ) / 100
```

```DAX
Available Market Share % =
1 - [Avg Competitor Market Share %]
```

```DAX
Competitive Saturation Flag =
IF ( [Avg Competitor Market Share %] > 0.5, "High Saturation", "Open Market" )
```

---

## 4. Location Score page (weighted model, matches `/python/02_location_scoring...py`)

```DAX
Location Score =
AVERAGE ( location_scores[location_score] )
```

```DAX
Score - Population (30%) =
AVERAGE ( location_scores[score_population] ) * 0.30
```

```DAX
Score - Income (20%) =
AVERAGE ( location_scores[score_income] ) * 0.20
```

```DAX
Score - Competitors (20%) =
AVERAGE ( location_scores[score_competitors] ) * 0.20
```

```DAX
Score - Rent (15%) =
AVERAGE ( location_scores[score_rent] ) * 0.15
```

```DAX
Score - Traffic (15%) =
AVERAGE ( location_scores[score_traffic] ) * 0.15
```

```DAX
Location Rank =
RANKX (
    ALL ( location_scores[area_name] ),
    CALCULATE ( AVERAGE ( location_scores[location_score] ) ),
    ,
    DESC,
    Dense
)
```

**What-if parameter (optional, for interactivity):** add 5 "What-If" slicers
(Modeling → New Parameter → Numeric range 0–100 step 5) for each weight, then
replace the hardcoded `0.30 / 0.20 / 0.20 / 0.15 / 0.15` above with the
parameter measures — normalize so weights sum to 100% using `DIVIDE(...,
SUM of all 5 parameters)`. This lets stakeholders adjust priorities live.

---

## 5. Final Recommendation page

```DAX
Top 3 Flag =
IF ( [Location Rank] <= 3, "Shortlisted", "Not Shortlisted" )
```

```DAX
Recommended Store =
VAR TopScore = MAXX ( ALL ( location_scores ), location_scores[location_score] )
RETURN
    IF ( SELECTEDVALUE ( location_scores[location_score] ) = TopScore, "★ Recommended", "" )
```

---

## 6. Financial Feasibility page

```DAX
Projected Year 1 Sales (BDT) =
SUM ( financial_feasibility[year1_sales_bdt] )
```

```DAX
Projected Year 5 Sales (BDT) =
SUM ( financial_feasibility[year5_sales_bdt] )
```

```DAX
5-Year Sales CAGR % =
VAR Y1 = [Projected Year 1 Sales (BDT)]
VAR Y5 = [Projected Year 5 Sales (BDT)]
RETURN
    IF ( Y1 > 0, ( ( Y5 / Y1 ) ^ ( 1 / 4 ) - 1 ), BLANK () )
```

```DAX
ROI % =
AVERAGE ( financial_feasibility[roi_5yr_pct] ) / 100
```

```DAX
NPV (BDT) =
SUM ( financial_feasibility[npv_bdt] )
```

```DAX
Payback Period (Years) =
AVERAGE ( financial_feasibility[payback_period_years] )
```

```DAX
Break-even Monthly Sales (BDT) =
AVERAGE ( financial_feasibility[breakeven_monthly_sales_bdt] )
```

```DAX
Feasibility Status =
VAR Npv = [NPV (BDT)]
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( Npv ), "N/A",
        Npv > 0, "✅ Feasible",
        "⚠️ Needs Review"
    )
```

---

## Formatting notes
- Currency measures: custom format `#,##0 "BDT"` (or `৳ #,##0` if the Bangla
  Taka symbol font is available).
- Percent measures already divided by 100 in DAX (source CSVs store `47.9`
  meaning 47.9%) — format as `0.0%` in the visual, not `0.0%%`.
- Use a card visual for `Total Stores`, `Total Revenue`, `Portfolio ROI %`,
  `Average Sales per Store` on the Executive Summary page.
- Use a gauge or KPI visual with the `Feasibility Status` measure as a
  conditional-formatted card on the Financial Feasibility page.
