
import json
from pathlib import Path

import duckdb
import pandas as pd


# ---------------------------------------------------------
# 1. PROJECT CONFIGURATION
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "data" / "clean"
RAW_DIR = PROJECT_ROOT / "data" / "raw"
OUTPUT_DIR = PROJECT_ROOT / "reports" / "m2"

LAUNCH_DATE = pd.Timestamp("2026-09-28")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------
# 2. LOAD CLEANED DATA AND COST CONFIGURATION
# ---------------------------------------------------------

connection = duckdb.connect()

orders = connection.execute(
    "SELECT * FROM read_parquet(?)",
    [str(DATA_DIR / "delivered_orders.parquet")]
).df()

all_orders = connection.execute(
    "SELECT * FROM read_parquet(?)",
    [str(DATA_DIR / "orders_clean.parquet")]
).df()

stores = connection.execute(
    "SELECT * FROM read_parquet(?)",
    [str(DATA_DIR / "stores_clean.parquet")]
).df()

rider_costs = connection.execute(
    "SELECT * FROM read_parquet(?)",
    [str(DATA_DIR / "cost_rider_by_hour.parquet")]
).df()

connection.close()

with open(RAW_DIR / "cost_sheet.json", "r", encoding="utf-8") as file:
    cost_config = json.load(file)


# ---------------------------------------------------------
# 3. VALIDATE REQUIRED COLUMNS
# ---------------------------------------------------------

required_order_columns = [
    "order_id",
    "store_id",
    "city",
    "created_at_ist",
    "order_date",
    "hour",
    "is_night",
    "is_post_launch",
    "gmv",
    "discount",
    "delivery_fee",
]

required_store_columns = [
    "store_id",
    "city",
    "night_enabled",
]

for column in required_order_columns:
    if column not in orders.columns:
        raise ValueError(f"Missing order column: {column}")

for column in required_store_columns:
    if column not in stores.columns:
        raise ValueError(f"Missing store column: {column}")

if not set(range(24)).issubset(set(rider_costs["hour"].astype(int))):
    raise ValueError("Rider cost table must contain all 24 hours.")

if stores["store_id"].duplicated().any():
    raise ValueError("Duplicate store_id found in stores_clean.")

if rider_costs["hour"].duplicated().any():
    raise ValueError("Duplicate hour found in rider cost table.")


# ---------------------------------------------------------
# 4. FILTER POST-LAUNCH DELIVERED ORDERS
# ---------------------------------------------------------

orders["order_date"] = pd.to_datetime(
    orders["order_date"]
).dt.normalize()

orders["hour"] = orders["hour"].astype(int)

orders = orders[
    (orders["is_post_launch"] == True)
    & (orders["order_date"] >= LAUNCH_DATE)
].copy()

if orders.empty:
    raise ValueError("No delivered orders found after launch.")

analysis_end_date = pd.to_datetime(
    all_orders["order_date"]
).max().normalize()

if analysis_end_date < LAUNCH_DATE:
    raise ValueError("Dataset does not contain post-launch dates.")

print("\nPOST-LAUNCH DATA")
print("-" * 55)
print(f"Analysis start date: {LAUNCH_DATE.date()}")
print(f"Analysis end date:   {analysis_end_date.date()}")
print(f"Delivered orders:    {len(orders):,}")


# ---------------------------------------------------------
# 5. CALCULATE ORDER-LEVEL ECONOMICS
# ---------------------------------------------------------

gross_margin_rate = float(
    cost_config["gross_margin_on_goods"]
)

packaging_cost = float(
    cost_config["packaging_cost_per_order"]
)

night_store_cost = float(
    cost_config["night_store_cost_per_store_per_night_inr"]
)

orders["gmv"] = pd.to_numeric(orders["gmv"])
orders["discount"] = pd.to_numeric(orders["discount"])
orders["delivery_fee"] = pd.to_numeric(orders["delivery_fee"])

# Gross margin earned on goods after discounts.
orders["goods_margin"] = (
    gross_margin_rate * (orders["gmv"] - orders["discount"])
)

# Net revenue includes delivery fee.
orders["net_revenue"] = (
    orders["goods_margin"] + orders["delivery_fee"]
)

# Attach the exact rider cost for each IST hour.
rider_costs["hour"] = rider_costs["hour"].astype(int)

orders = orders.merge(
    rider_costs,
    on="hour",
    how="left",
    validate="many_to_one",
)

if orders["rider_cost_per_order"].isna().any():
    raise ValueError("Some orders have no matching rider cost.")

orders["rider_cost"] = orders["rider_cost_per_order"]
orders["packaging_cost"] = packaging_cost

# Hour bands required for comparison.
orders["hour_band"] = "Core Day (06-21)"

orders.loc[
    orders["hour"].isin([0, 1, 2, 3]),
    "hour_band"
] = "Night (00-03)"

orders.loc[
    orders["hour"].isin([4, 5, 22, 23]),
    "hour_band"
] = "Early/Late (04-05, 22-23)"


# ---------------------------------------------------------
# 6. AGGREGATE NIGHT ORDERS BY STORE AND NIGHT DATE
# ---------------------------------------------------------

night_orders = orders[
    orders["hour"].isin([0, 1, 2, 3])
].copy()

night_orders["night_date"] = night_orders["order_date"]

store_night_orders = (
    night_orders
    .groupby(["store_id", "night_date"], as_index=False)
    .agg(
        order_count=("order_id", "count"),
        gmv=("gmv", "sum"),
        discount=("discount", "sum"),
        goods_margin=("goods_margin", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum"),
    )
)


# ---------------------------------------------------------
# 7. BUILD COMPLETE NIGHT-ENABLED STORE CALENDAR
# ---------------------------------------------------------

stores["night_enabled"] = (
    stores["night_enabled"].astype(bool)
)

night_stores = stores[
    stores["night_enabled"]
][["store_id", "city"]].copy()

if night_stores.empty:
    raise ValueError("No night-enabled stores found.")

all_nights = pd.DataFrame({
    "night_date": pd.date_range(
        start=LAUNCH_DATE,
        end=analysis_end_date,
        freq="D",
    )
})

# Full cross join: every night-enabled store × every launch night.
night_stores["_join_key"] = 1
all_nights["_join_key"] = 1

store_night_calendar = night_stores.merge(
    all_nights,
    on="_join_key",
).drop(columns="_join_key")

# Attach actual order activity to the complete calendar.
store_night_calendar = store_night_calendar.merge(
    store_night_orders,
    on=["store_id", "night_date"],
    how="left",
    validate="one_to_one",
)

financial_columns = [
    "order_count",
    "gmv",
    "discount",
    "goods_margin",
    "net_revenue",
    "rider_cost",
    "packaging_cost",
]

store_night_calendar[financial_columns] = (
    store_night_calendar[financial_columns].fillna(0)
)

store_night_calendar["order_count"] = (
    store_night_calendar["order_count"].astype(int)
)

# Fixed overhead is charged once per store-night,
# including store-nights with zero orders.
store_night_calendar["night_store_overhead"] = (
    night_store_cost
)

store_night_calendar["contribution_margin"] = (
    store_night_calendar["net_revenue"]
    - store_night_calendar["rider_cost"]
    - store_night_calendar["packaging_cost"]
    - store_night_calendar["night_store_overhead"]
)

store_night_calendar["zero_order_night"] = (
    store_night_calendar["order_count"] == 0
)


# ---------------------------------------------------------
# 8. AGGREGATE ORDER ECONOMICS BY CITY AND HOUR BAND
# ---------------------------------------------------------

city_hour_orders = (
    orders
    .groupby(["city", "hour_band"], as_index=False)
    .agg(
        order_count=("order_id", "count"),
        gmv=("gmv", "sum"),
        discount=("discount", "sum"),
        goods_margin=("goods_margin", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum"),
    )
)

cities = sorted(stores["city"].dropna().unique())

hour_bands = [
    "Night (00-03)",
    "Early/Late (04-05, 22-23)",
    "Core Day (06-21)",
]

# Include city/hour combinations even when there are no orders.
complete_city_hour = pd.MultiIndex.from_product(
    [cities, hour_bands],
    names=["city", "hour_band"],
).to_frame(index=False)

city_hour = complete_city_hour.merge(
    city_hour_orders,
    on=["city", "hour_band"],
    how="left",
)

city_hour[financial_columns] = (
    city_hour[financial_columns].fillna(0)
)

city_hour["order_count"] = (
    city_hour["order_count"].astype(int)
)

# Include overhead from ALL store-nights, including zero-order nights.
city_overhead = (
    store_night_calendar
    .groupby("city", as_index=False)
    .agg(
        night_store_overhead=("night_store_overhead", "sum")
    )
)

city_hour = city_hour.merge(
    city_overhead,
    on="city",
    how="left",
)

city_hour["night_store_overhead"] = (
    city_hour["night_store_overhead"].fillna(0)
)

# Daytime bands do not carry night-store overhead.
city_hour.loc[
    city_hour["hour_band"] != "Night (00-03)",
    "night_store_overhead"
] = 0

city_hour["contribution_margin"] = (
    city_hour["net_revenue"]
    - city_hour["rider_cost"]
    - city_hour["packaging_cost"]
    - city_hour["night_store_overhead"]
)


# ---------------------------------------------------------
# 9. AGGREGATE BY HOUR BAND
# ---------------------------------------------------------

hour_band_summary = (
    city_hour
    .groupby("hour_band", as_index=False)
    .agg(
        order_count=("order_count", "sum"),
        gmv=("gmv", "sum"),
        discount=("discount", "sum"),
        goods_margin=("goods_margin", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        night_store_overhead=("night_store_overhead", "sum"),
        contribution_margin=("contribution_margin", "sum"),
    )
)


# ---------------------------------------------------------
# 10. AGGREGATE BY CITY
# ---------------------------------------------------------

city_summary = (
    city_hour
    .groupby("city", as_index=False)
    .agg(
        order_count=("order_count", "sum"),
        gmv=("gmv", "sum"),
        discount=("discount", "sum"),
        goods_margin=("goods_margin", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        night_store_overhead=("night_store_overhead", "sum"),
        contribution_margin=("contribution_margin", "sum"),
    )
)


# ---------------------------------------------------------
# 11. ADD PER-ORDER METRICS
# ---------------------------------------------------------

for report in [city_hour, hour_band_summary, city_summary]:

    report["aov"] = (
        report["gmv"]
        .div(report["order_count"].replace(0, pd.NA))
        .fillna(0)
    )

    report["contribution_margin_per_order"] = (
        report["contribution_margin"]
        .div(report["order_count"].replace(0, pd.NA))
        .fillna(0)
    )

    report["contribution_margin_pct_of_net_revenue"] = (
        report["contribution_margin"]
        .div(report["net_revenue"].replace(0, pd.NA))
        .fillna(0)
        * 100
    )


# ---------------------------------------------------------
# 12. SAVE STORE-NIGHT REPORT
# ---------------------------------------------------------

store_night_report = store_night_calendar.copy()

store_night_report = store_night_report.sort_values(
    ["city", "store_id", "night_date"]
)

# ---------------------------------------------------------
# 13. SAVE ALL M2 REPORTS
# ---------------------------------------------------------

reports = {
    "m2_city_hour_band.csv": city_hour,
    "m2_hour_band.csv": hour_band_summary,
    "m2_city.csv": city_summary,
    "m2_store_night.csv": store_night_report,
}

for filename, dataframe in reports.items():
    dataframe.to_csv(
        OUTPUT_DIR / filename,
        index=False,
    )

# Summary reconciliation.
total_store_nights = len(store_night_calendar)

zero_order_store_nights = int(
    store_night_calendar["zero_order_night"].sum()
)

total_night_overhead = float(
    store_night_calendar["night_store_overhead"].sum()
)

summary = {
    "analysis_start_date": str(LAUNCH_DATE.date()),
    "analysis_end_date": str(analysis_end_date.date()),
    "delivered_orders_since_launch": int(len(orders)),
    "night_orders_since_launch": int(len(night_orders)),
    "night_enabled_stores": int(len(night_stores)),
    "calendar_nights_since_launch": int(len(all_nights)),
    "total_store_nights": int(total_store_nights),
    "zero_order_store_nights": zero_order_store_nights,
    "night_store_overhead_per_store_night": night_store_cost,
    "total_night_store_overhead": round(total_night_overhead, 2),
    "total_contribution_margin": round(
        float(city_summary["contribution_margin"].sum()), 2
    ),
    "cost_configuration": cost_config,
}

with open(
    OUTPUT_DIR / "m2_summary.json",
    "w",
    encoding="utf-8",
) as file:
    json.dump(summary, file, indent=4)


# ---------------------------------------------------------
# 14. PRINT RESULTS FOR REVIEW
# ---------------------------------------------------------

money_columns = [
    "gmv",
    "discount",
    "goods_margin",
    "net_revenue",
    "rider_cost",
    "packaging_cost",
    "night_store_overhead",
    "contribution_margin",
    "aov",
    "contribution_margin_per_order",
    "contribution_margin_pct_of_net_revenue",
]

print("\nSTORE-NIGHT OVERHEAD VALIDATION")
print("-" * 65)
print(f"Night-enabled stores:       {len(night_stores):,}")
print(f"Calendar nights:            {len(all_nights):,}")
print(f"Total store-nights:         {total_store_nights:,}")
print(f"Zero-order store-nights:    {zero_order_store_nights:,}")
print(f"Overhead per store-night:   Rs. {night_store_cost:,.2f}")
print(f"Total night overhead:       Rs. {total_night_overhead:,.2f}")

print("\nUNIT ECONOMICS BY HOUR BAND")
print("-" * 65)
print(
    hour_band_summary[
        [
            "hour_band",
            "order_count",
            "gmv",
            "net_revenue",
            "rider_cost",
            "packaging_cost",
            "night_store_overhead",
            "contribution_margin",
            "contribution_margin_per_order",
        ]
    ].round(2).to_string(index=False)
)

print("\nUNIT ECONOMICS BY CITY")
print("-" * 65)
print(
    city_summary[
        [
            "city",
            "order_count",
            "gmv",
            "net_revenue",
            "night_store_overhead",
            "contribution_margin",
            "contribution_margin_per_order",
        ]
    ].round(2).to_string(index=False)
)

print("\nM2 REPORTS SAVED")
print("-" * 65)

for filename in reports:
    print(OUTPUT_DIR / filename)

print(OUTPUT_DIR / "m2_summary.json")
print("\nM2 calculation completed successfully.")
