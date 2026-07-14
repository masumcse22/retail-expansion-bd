-- =============================================================================
-- ABC Retail — Store Location Expansion Analysis
-- 01_schema.sql : Database schema (PostgreSQL / MySQL compatible with minor tweaks)
-- =============================================================================
-- Load order: run this file first, then load /data/*.csv into each table
-- (e.g. via \copy in psql, or LOAD DATA INFILE in MySQL, or the Power Query /
-- pandas.to_sql route described in the README).
-- =============================================================================

DROP TABLE IF EXISTS store_sales;
DROP TABLE IF EXISTS customer_footfall;
DROP TABLE IF EXISTS shopping_mall_data;
DROP TABLE IF EXISTS competitor_stores;
DROP TABLE IF EXISTS rental_price;
DROP TABLE IF EXISTS traffic;
DROP TABLE IF EXISTS income;
DROP TABLE IF EXISTS population;
DROP TABLE IF EXISTS locations_master;

CREATE TABLE locations_master (
    location_id   VARCHAR(10)  PRIMARY KEY,
    area_name     VARCHAR(60)  NOT NULL,
    city          VARCHAR(40)  NOT NULL,
    division      VARCHAR(40)  NOT NULL,
    tier          SMALLINT     NOT NULL CHECK (tier IN (1,2,3))
);

CREATE TABLE population (
    location_id                  VARCHAR(10) PRIMARY KEY REFERENCES locations_master(location_id),
    area_name                    VARCHAR(60),
    city                         VARCHAR(40),
    population_density_per_sqkm  INT,
    catchment_population_3km     INT,
    household_count_3km          INT,
    population_growth_rate_pct   NUMERIC(4,2)
);

CREATE TABLE income (
    location_id                          VARCHAR(10) PRIMARY KEY REFERENCES locations_master(location_id),
    avg_monthly_household_income_bdt     INT,
    median_monthly_household_income_bdt  INT,
    pct_middle_upper_income_hh           NUMERIC(4,1),
    purchasing_power_index               NUMERIC(5,1)
);

CREATE TABLE traffic (
    location_id                     VARCHAR(10) PRIMARY KEY REFERENCES locations_master(location_id),
    avg_daily_vehicle_count         INT,
    avg_daily_pedestrian_count      INT,
    road_accessibility_score        SMALLINT,
    public_transport_access_score   SMALLINT
);

CREATE TABLE rental_price (
    location_id                        VARCHAR(10) PRIMARY KEY REFERENCES locations_master(location_id),
    rent_bdt_per_sqft_month            NUMERIC(6,1),
    avg_available_space_sqft           INT,
    service_charge_bdt_per_sqft_month  NUMERIC(6,2)
);

CREATE TABLE competitor_stores (
    location_id                       VARCHAR(10) PRIMARY KEY REFERENCES locations_master(location_id),
    competitor_count_1km              SMALLINT,
    nearest_competitor_distance_km    NUMERIC(4,2),
    avg_competitor_market_share_pct   NUMERIC(4,1),
    dominant_competitor_brand         VARCHAR(40)
);

CREATE TABLE shopping_mall_data (
    location_id                 VARCHAR(10) PRIMARY KEY REFERENCES locations_master(location_id),
    shopping_malls_within_2km   SMALLINT,
    nearest_mall_distance_km    NUMERIC(4,2),
    mall_footfall_daily_est     INT
);

CREATE TABLE customer_footfall (
    location_id                  VARCHAR(10) PRIMARY KEY REFERENCES locations_master(location_id),
    avg_daily_footfall           INT,
    weekend_footfall_uplift_pct  NUMERIC(4,1),
    avg_dwell_time_minutes       NUMERIC(4,1)
);

CREATE TABLE store_sales (
    sale_id               SERIAL PRIMARY KEY,
    location_id           VARCHAR(10) REFERENCES locations_master(location_id),
    month                 CHAR(7),      -- 'YYYY-MM'
    monthly_sales_bdt     NUMERIC(14,2),
    transactions_count    INT,
    avg_basket_size_bdt   NUMERIC(8,2)
);

CREATE INDEX idx_store_sales_location ON store_sales(location_id);
CREATE INDEX idx_store_sales_month    ON store_sales(month);
