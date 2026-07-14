-- =============================================================================
-- ABC Retail — Store Location Expansion Analysis
-- 02_analysis_queries.sql : Analytical queries used to power the Power BI model
-- (also runnable standalone in any Postgres/MySQL client to sanity-check numbers)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- Q1. Master analytical view — one row per candidate location, all drivers joined
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_location_analysis AS
SELECT
    l.location_id,
    l.area_name,
    l.city,
    l.division,
    l.tier,
    p.catchment_population_3km,
    p.population_density_per_sqkm,
    i.avg_monthly_household_income_bdt,
    i.purchasing_power_index,
    t.avg_daily_vehicle_count,
    t.avg_daily_pedestrian_count,
    r.rent_bdt_per_sqft_month,
    r.avg_available_space_sqft,
    c.competitor_count_1km,
    c.nearest_competitor_distance_km,
    c.avg_competitor_market_share_pct,
    m.shopping_malls_within_2km,
    f.avg_daily_footfall
FROM locations_master l
JOIN population p          ON p.location_id = l.location_id
JOIN income i               ON i.location_id = l.location_id
JOIN traffic t               ON t.location_id = l.location_id
JOIN rental_price r           ON r.location_id = l.location_id
JOIN competitor_stores c       ON c.location_id = l.location_id
JOIN shopping_mall_data m       ON m.location_id = l.location_id
JOIN customer_footfall f         ON f.location_id = l.location_id;

-- -----------------------------------------------------------------------------
-- Q2. Weighted Location Score (Population 30 / Income 20 / Competitors 20 /
--     Rent 15 / Traffic 15) using min-max normalization via window functions
-- -----------------------------------------------------------------------------
WITH bounds AS (
    SELECT
        MIN(catchment_population_3km)          AS pop_min,  MAX(catchment_population_3km)          AS pop_max,
        MIN(avg_monthly_household_income_bdt)  AS inc_min,  MAX(avg_monthly_household_income_bdt)  AS inc_max,
        MIN(competitor_count_1km)              AS comp_min, MAX(competitor_count_1km)              AS comp_max,
        MIN(rent_bdt_per_sqft_month)           AS rent_min, MAX(rent_bdt_per_sqft_month)           AS rent_max,
        MIN(avg_daily_vehicle_count + avg_daily_pedestrian_count) AS traf_min,
        MAX(avg_daily_vehicle_count + avg_daily_pedestrian_count) AS traf_max
    FROM vw_location_analysis
),
scored AS (
    SELECT
        v.location_id, v.area_name, v.city, v.tier,
        ROUND(100.0 * (v.catchment_population_3km - b.pop_min) / NULLIF(b.pop_max - b.pop_min,0), 1) AS score_population,
        ROUND(100.0 * (v.avg_monthly_household_income_bdt - b.inc_min) / NULLIF(b.inc_max - b.inc_min,0), 1) AS score_income,
        ROUND(100.0 - 100.0 * (v.competitor_count_1km - b.comp_min) / NULLIF(b.comp_max - b.comp_min,0), 1) AS score_competitors,
        ROUND(100.0 - 100.0 * (v.rent_bdt_per_sqft_month - b.rent_min) / NULLIF(b.rent_max - b.rent_min,0), 1) AS score_rent,
        ROUND(100.0 * ((v.avg_daily_vehicle_count + v.avg_daily_pedestrian_count) - b.traf_min) / NULLIF(b.traf_max - b.traf_min,0), 1) AS score_traffic
    FROM vw_location_analysis v
    CROSS JOIN bounds b
)
SELECT
    location_id, area_name, city, tier,
    score_population, score_income, score_competitors, score_rent, score_traffic,
    ROUND(
        score_population * 0.30 + score_income * 0.20 + score_competitors * 0.20 +
        score_rent * 0.15 + score_traffic * 0.15, 1
    ) AS location_score,
    RANK() OVER (
        ORDER BY score_population * 0.30 + score_income * 0.20 + score_competitors * 0.20 +
                 score_rent * 0.15 + score_traffic * 0.15 DESC
    ) AS location_rank
FROM scored
ORDER BY location_rank;

-- -----------------------------------------------------------------------------
-- Q3. Competitor saturation — locations with high competitor density and
--     low remaining "white space" market share
-- -----------------------------------------------------------------------------
SELECT
    location_id, area_name, city,
    competitor_count_1km,
    avg_competitor_market_share_pct,
    ROUND(100 - avg_competitor_market_share_pct, 1) AS available_market_share_pct
FROM vw_location_analysis
ORDER BY competitor_count_1km DESC, available_market_share_pct ASC;

-- -----------------------------------------------------------------------------
-- Q4. Existing store performance — monthly revenue trend + month-over-month
--     growth using a window function (LAG)
-- -----------------------------------------------------------------------------
SELECT
    s.location_id,
    l.area_name,
    s.month,
    s.monthly_sales_bdt,
    LAG(s.monthly_sales_bdt) OVER (PARTITION BY s.location_id ORDER BY s.month) AS prev_month_sales,
    ROUND(
        100.0 * (s.monthly_sales_bdt - LAG(s.monthly_sales_bdt) OVER (PARTITION BY s.location_id ORDER BY s.month))
        / NULLIF(LAG(s.monthly_sales_bdt) OVER (PARTITION BY s.location_id ORDER BY s.month), 0), 2
    ) AS mom_growth_pct
FROM store_sales s
JOIN locations_master l ON l.location_id = s.location_id
ORDER BY s.location_id, s.month;

-- -----------------------------------------------------------------------------
-- Q5. Existing-store average monthly sales (used to calibrate the sales
--     prediction model applied to new candidate locations)
-- -----------------------------------------------------------------------------
SELECT
    s.location_id,
    l.area_name,
    ROUND(AVG(s.monthly_sales_bdt), 0)      AS avg_monthly_sales_bdt,
    ROUND(AVG(s.transactions_count), 0)     AS avg_monthly_transactions,
    ROUND(AVG(s.avg_basket_size_bdt), 0)    AS avg_basket_size_bdt,
    ROUND(STDDEV(s.monthly_sales_bdt), 0)   AS sales_volatility_bdt
FROM store_sales s
JOIN locations_master l ON l.location_id = s.location_id
GROUP BY s.location_id, l.area_name
ORDER BY avg_monthly_sales_bdt DESC;

-- -----------------------------------------------------------------------------
-- Q6. Division / city rollup — market summary for the "Market Analysis" page
-- -----------------------------------------------------------------------------
SELECT
    city,
    COUNT(*)                                              AS candidate_locations,
    ROUND(AVG(catchment_population_3km), 0)               AS avg_catchment_population,
    ROUND(AVG(avg_monthly_household_income_bdt), 0)        AS avg_household_income_bdt,
    ROUND(AVG(purchasing_power_index), 1)                  AS avg_purchasing_power_index,
    ROUND(AVG(competitor_count_1km), 1)                    AS avg_competitors_1km,
    ROUND(AVG(rent_bdt_per_sqft_month), 1)                 AS avg_rent_bdt_per_sqft
FROM vw_location_analysis
GROUP BY city
ORDER BY avg_purchasing_power_index DESC;

-- -----------------------------------------------------------------------------
-- Q7. Top-3 shortlist with NTILE bucketing into feasibility-review tiers
--     (Tier 1 = top third by score, handed off to Python for the financial
--     feasibility model). Recommend materializing Q2 as `location_scores`
--     table/view first; shown here as a self-contained CTE for portability.
-- -----------------------------------------------------------------------------
WITH bounds AS (
    SELECT
        MIN(catchment_population_3km) AS pop_min, MAX(catchment_population_3km) AS pop_max,
        MIN(avg_monthly_household_income_bdt) AS inc_min, MAX(avg_monthly_household_income_bdt) AS inc_max,
        MIN(competitor_count_1km) AS comp_min, MAX(competitor_count_1km) AS comp_max,
        MIN(rent_bdt_per_sqft_month) AS rent_min, MAX(rent_bdt_per_sqft_month) AS rent_max,
        MIN(avg_daily_vehicle_count + avg_daily_pedestrian_count) AS traf_min,
        MAX(avg_daily_vehicle_count + avg_daily_pedestrian_count) AS traf_max
    FROM vw_location_analysis
),
scored AS (
    SELECT
        v.location_id, v.area_name, v.city,
        (100.0 * (v.catchment_population_3km - b.pop_min) / NULLIF(b.pop_max - b.pop_min,0)) * 0.30 +
        (100.0 * (v.avg_monthly_household_income_bdt - b.inc_min) / NULLIF(b.inc_max - b.inc_min,0)) * 0.20 +
        (100.0 - 100.0 * (v.competitor_count_1km - b.comp_min) / NULLIF(b.comp_max - b.comp_min,0)) * 0.20 +
        (100.0 - 100.0 * (v.rent_bdt_per_sqft_month - b.rent_min) / NULLIF(b.rent_max - b.rent_min,0)) * 0.15 +
        (100.0 * ((v.avg_daily_vehicle_count + v.avg_daily_pedestrian_count) - b.traf_min) / NULLIF(b.traf_max - b.traf_min,0)) * 0.15
        AS location_score
    FROM vw_location_analysis v
    CROSS JOIN bounds b
)
SELECT
    location_id, area_name, city,
    ROUND(location_score, 1) AS location_score,
    NTILE(3) OVER (ORDER BY location_score DESC) AS feasibility_review_tier
FROM scored
ORDER BY location_score DESC;
