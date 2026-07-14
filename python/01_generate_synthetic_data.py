"""
01_generate_synthetic_data.py
------------------------------
Generates realistic SYNTHETIC datasets for the ABC Retail — Store Location
Expansion Analysis project (Bangladesh market).

Why synthetic data?
Bangladesh does not have a single free, store-level, licensed dataset that
covers population + income + traffic + rent + competitors + mall + sales +
footfall for the same set of locations. Real reference points (BBS Census
2022 population figures, national income/HIES bands, published commercial
rent ranges in Dhaka/Chittagong) are used to anchor the RANGES so the data
is realistic, but the actual per-location numbers are simulated with a
fixed random seed for reproducibility.

Output: 8 CSV files in /data, all keyed by `location_id`.

Run:
    python 01_generate_synthetic_data.py
"""

import numpy as np
import pandas as pd
from pathlib import Path

SEED = 42
rng = np.random.default_rng(SEED)

OUT_DIR = Path(__file__).resolve().parent.parent / "data"
OUT_DIR.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Candidate locations (real areas across Bangladesh's major cities)
#    City tiering reflects real BBS/urban-hierarchy patterns.
# ---------------------------------------------------------------------------
LOCATIONS = [
    # (location_id, area_name, city, division, tier)
    ("LOC01", "Gulshan",        "Dhaka",       "Dhaka",      1),
    ("LOC02", "Banani",         "Dhaka",       "Dhaka",      1),
    ("LOC03", "Dhanmondi",      "Dhaka",       "Dhaka",      1),
    ("LOC04", "Uttara",         "Dhaka",       "Dhaka",      1),
    ("LOC05", "Bashundhara R/A","Dhaka",       "Dhaka",      1),
    ("LOC06", "Mirpur",         "Dhaka",       "Dhaka",      1),
    ("LOC07", "Mohammadpur",    "Dhaka",       "Dhaka",      1),
    ("LOC08", "Motijheel",      "Dhaka",       "Dhaka",      1),
    ("LOC09", "Malibagh",       "Dhaka",       "Dhaka",      1),
    ("LOC10", "Wari",           "Dhaka",       "Dhaka",      1),
    ("LOC11", "Agrabad",        "Chittagong",  "Chittagong", 2),
    ("LOC12", "GEC Circle",     "Chittagong",  "Chittagong", 2),
    ("LOC13", "Nasirabad",      "Chittagong",  "Chittagong", 2),
    ("LOC14", "Halishahar",     "Chittagong",  "Chittagong", 2),
    ("LOC15", "Zindabazar",     "Sylhet",      "Sylhet",     2),
    ("LOC16", "Amberkhana",     "Sylhet",      "Sylhet",     2),
    ("LOC17", "Khulna Sadar",   "Khulna",      "Khulna",     2),
    ("LOC18", "Boyra",          "Khulna",      "Khulna",     2),
    ("LOC19", "Shaheb Bazar",   "Rajshahi",    "Rajshahi",   2),
    ("LOC20", "Rangpur Town",   "Rangpur",     "Rangpur",    3),
    ("LOC21", "Barisal Sadar",  "Barisal",     "Barisal",    3),
    ("LOC22", "Comilla Town",   "Comilla",     "Chittagong", 3),
    ("LOC23", "Narayanganj City","Narayanganj","Dhaka",      2),
    ("LOC24", "Tongi",          "Gazipur",     "Dhaka",      2),
    ("LOC25", "Savar",          "Dhaka",       "Dhaka",      3),
    ("LOC26", "Cox's Bazar Town","Cox's Bazar","Chittagong", 3),
    ("LOC27", "Jessore Town",   "Jessore",     "Khulna",     3),
    ("LOC28", "Bogura Town",    "Bogura",      "Rajshahi",   3),
    ("LOC29", "Mymensingh Town","Mymensingh",  "Mymensingh", 3),
    ("LOC30", "Feni Town",      "Feni",        "Chittagong", 3),
]

loc_df = pd.DataFrame(
    LOCATIONS, columns=["location_id", "area_name", "city", "division", "tier"]
)

# Tier drives the baseline for every other metric (1 = premium metro area,
# 3 = secondary town), then we add area-specific noise.
tier_base = {1: 1.00, 2: 0.65, 3: 0.40}
loc_df["tier_base"] = loc_df["tier"].map(tier_base)

# ---------------------------------------------------------------------------
# 2. Population (anchored loosely to BBS Census 2022 city-level scale)
# ---------------------------------------------------------------------------
pop_df = loc_df[["location_id", "area_name", "city"]].copy()
pop_df["population_density_per_sqkm"] = (
    rng.normal(loc=loc_df["tier_base"] * 18000, scale=2500, size=len(loc_df))
    .clip(3000, 35000)
    .round(0)
    .astype(int)
)
pop_df["catchment_population_3km"] = (
    rng.normal(loc=loc_df["tier_base"] * 220000, scale=30000, size=len(loc_df))
    .clip(40000, 320000)
    .round(0)
    .astype(int)
)
pop_df["household_count_3km"] = (pop_df["catchment_population_3km"] / 4.2).round(0).astype(int)
pop_df["population_growth_rate_pct"] = rng.normal(2.3, 0.6, len(loc_df)).clip(0.5, 4.5).round(2)

# ---------------------------------------------------------------------------
# 3. Income (anchored to national HIES-style monthly household income bands, BDT)
# ---------------------------------------------------------------------------
inc_df = loc_df[["location_id"]].copy()
inc_df["avg_monthly_household_income_bdt"] = (
    rng.normal(loc=loc_df["tier_base"] * 95000, scale=12000, size=len(loc_df))
    .clip(22000, 220000)
    .round(-2)
    .astype(int)
)
inc_df["median_monthly_household_income_bdt"] = (
    inc_df["avg_monthly_household_income_bdt"] * rng.uniform(0.82, 0.92, len(loc_df))
).round(-2).astype(int)
inc_df["pct_middle_upper_income_hh"] = (
    (loc_df["tier_base"] * 70 + rng.normal(0, 8, len(loc_df))).clip(15, 92).round(1)
)
inc_df["purchasing_power_index"] = (
    (inc_df["avg_monthly_household_income_bdt"] / inc_df["avg_monthly_household_income_bdt"].max()) * 100
).round(1)

# ---------------------------------------------------------------------------
# 4. Traffic / footfall potential (daily vehicle + pedestrian counts)
# ---------------------------------------------------------------------------
traffic_df = loc_df[["location_id"]].copy()
traffic_df["avg_daily_vehicle_count"] = (
    rng.normal(loc=loc_df["tier_base"] * 42000, scale=6000, size=len(loc_df))
    .clip(4000, 65000)
    .round(0)
    .astype(int)
)
traffic_df["avg_daily_pedestrian_count"] = (
    rng.normal(loc=loc_df["tier_base"] * 26000, scale=4000, size=len(loc_df))
    .clip(2500, 40000)
    .round(0)
    .astype(int)
)
traffic_df["road_accessibility_score"] = rng.integers(4, 11, len(loc_df))  # 1-10 scale
traffic_df["public_transport_access_score"] = rng.integers(3, 11, len(loc_df))

# ---------------------------------------------------------------------------
# 5. Rental price (BDT per sq. ft. per month — commercial retail space)
# ---------------------------------------------------------------------------
rent_df = loc_df[["location_id"]].copy()
rent_df["rent_bdt_per_sqft_month"] = (
    rng.normal(loc=loc_df["tier_base"] * 165, scale=25, size=len(loc_df))
    .clip(28, 260)
    .round(0)
    .astype(int)
)
rent_df["avg_available_space_sqft"] = rng.integers(1200, 6000, len(loc_df))
rent_df["service_charge_bdt_per_sqft_month"] = (rent_df["rent_bdt_per_sqft_month"] * 0.08).round(0)

# ---------------------------------------------------------------------------
# 6. Competitor stores nearby (count + distance + estimated market share)
# ---------------------------------------------------------------------------
comp_df = loc_df[["location_id"]].copy()
comp_df["competitor_count_1km"] = rng.poisson(loc_df["tier_base"] * 5 + 1).clip(0, 14)
comp_df["nearest_competitor_distance_km"] = (
    rng.exponential(scale=1.0 / (loc_df["tier_base"] + 0.3), size=len(loc_df))
    .clip(0.1, 5.0)
    .round(2)
)
comp_df["avg_competitor_market_share_pct"] = (
    (comp_df["competitor_count_1km"] * rng.uniform(3.5, 6.5, len(loc_df))).clip(0, 78).round(1)
)
comp_df["dominant_competitor_brand"] = rng.choice(
    ["Shwapno", "Meena Bazar", "Agora", "Unimart", "Daily Shopping", "Local Chain", "None Major"],
    size=len(loc_df),
)

# ---------------------------------------------------------------------------
# 7. Shopping mall / commercial hub presence
# ---------------------------------------------------------------------------
mall_df = loc_df[["location_id"]].copy()
mall_df["shopping_malls_within_2km"] = rng.poisson(loc_df["tier_base"] * 1.8).clip(0, 6)
mall_df["nearest_mall_distance_km"] = (
    rng.exponential(scale=1.4 / (loc_df["tier_base"] + 0.3), size=len(loc_df)).clip(0.1, 6.0).round(2)
)
mall_df["mall_footfall_daily_est"] = np.where(
    mall_df["shopping_malls_within_2km"] > 0,
    (rng.normal(loc_df["tier_base"] * 9000, 1500, len(loc_df))).clip(500, 20000).round(0).astype(int),
    0,
)

# ---------------------------------------------------------------------------
# 8. Customer footfall (estimated daily footfall AT the candidate site)
# ---------------------------------------------------------------------------
foot_df = loc_df[["location_id"]].copy()
base_footfall = (
    0.35 * (pop_df["catchment_population_3km"] / pop_df["catchment_population_3km"].max())
    + 0.25 * (traffic_df["avg_daily_pedestrian_count"] / traffic_df["avg_daily_pedestrian_count"].max())
    + 0.20 * (mall_df["mall_footfall_daily_est"] / (mall_df["mall_footfall_daily_est"].max() + 1))
    + 0.20 * (inc_df["purchasing_power_index"] / 100)
)
foot_df["avg_daily_footfall"] = (base_footfall * rng.normal(3200, 250, len(loc_df))).clip(300, 6000).round(0).astype(int)
foot_df["weekend_footfall_uplift_pct"] = rng.normal(28, 6, len(loc_df)).clip(5, 55).round(1)
foot_df["avg_dwell_time_minutes"] = rng.normal(22, 5, len(loc_df)).clip(8, 45).round(1)

# ---------------------------------------------------------------------------
# 9. Store sales — 24 months of HISTORY for ABC's EXISTING stores only
#    (a subset of locations already have a store; used to calibrate the
#    sales-prediction model applied to new candidate sites).
# ---------------------------------------------------------------------------
existing_store_locs = ["LOC01", "LOC03", "LOC04", "LOC06", "LOC11", "LOC15", "LOC17", "LOC23"]
months = pd.date_range("2024-01-01", periods=24, freq="MS")

sales_rows = []
for lid in existing_store_locs:
    row = loc_df[loc_df.location_id == lid].iloc[0]
    foot = foot_df.loc[foot_df.location_id == lid, "avg_daily_footfall"].iloc[0]
    inc = inc_df.loc[inc_df.location_id == lid, "purchasing_power_index"].iloc[0]
    base_monthly_sales = foot * 30 * (55 + inc * 1.6) * 0.01 * 1000 / 100  # BDT, rough basket logic
    trend = rng.normal(0.012, 0.01)  # small monthly growth
    for i, m in enumerate(months):
        seasonal = 1 + 0.18 * np.sin((i % 12) / 12 * 2 * np.pi + 1.2)  # Eid/seasonal bump pattern
        noise = rng.normal(1.0, 0.06)
        monthly_sales = base_monthly_sales * (1 + trend) ** i * seasonal * noise
        sales_rows.append(
            {
                "location_id": lid,
                "month": m.strftime("%Y-%m"),
                "monthly_sales_bdt": round(monthly_sales, 0),
                "transactions_count": int(monthly_sales / rng.normal(850, 60)),
                "avg_basket_size_bdt": round(rng.normal(820, 70), 0),
            }
        )
sales_df = pd.DataFrame(sales_rows)

# ---------------------------------------------------------------------------
# Save all CSVs
# ---------------------------------------------------------------------------
loc_df.drop(columns=["tier_base"]).to_csv(OUT_DIR / "locations_master.csv", index=False)
pop_df.to_csv(OUT_DIR / "population.csv", index=False)
inc_df.to_csv(OUT_DIR / "income.csv", index=False)
traffic_df.to_csv(OUT_DIR / "traffic.csv", index=False)
rent_df.to_csv(OUT_DIR / "rental_price.csv", index=False)
comp_df.to_csv(OUT_DIR / "competitor_stores.csv", index=False)
mall_df.to_csv(OUT_DIR / "shopping_mall_data.csv", index=False)
foot_df.to_csv(OUT_DIR / "customer_footfall.csv", index=False)
sales_df.to_csv(OUT_DIR / "store_sales.csv", index=False)

print("✅ Synthetic datasets generated in /data:")
for f in sorted(OUT_DIR.glob("*.csv")):
    df = pd.read_csv(f)
    print(f"   {f.name:<30} {df.shape[0]:>4} rows x {df.shape[1]} cols")
