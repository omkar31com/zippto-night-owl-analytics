from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st


# ------------------------------------------------------------
# PAGE CONFIGURATION
# ------------------------------------------------------------

st.set_page_config(
    page_title="Zippto Night Owl Analytics",
    page_icon="🌙",
    layout="wide"
)

st.title("🌙 Zippto Night Owl Analytics")
st.caption(
    "Post-launch business performance and free-delivery experiment dashboard"
)


# ------------------------------------------------------------
# BUSINESS CONSTANTS
# ------------------------------------------------------------

DATA_DIR = Path("data/clean")

LAUNCH_DATE = pd.Timestamp("2026-09-28")
DATA_END_DATE = pd.Timestamp("2026-11-23")

NIGHT_OVERHEAD_PER_STORE_NIGHT = 2300.0
PACKAGING_COST_PER_ORDER = 7.0
PLATFORM_REVENUE_RATE = 0.22


# ------------------------------------------------------------
# LOAD CLEANED DATA
# ------------------------------------------------------------

@st.cache_data
def load_data():

    required_files = [
        "delivered_orders.parquet",
        "customers_clean.parquet",
        "stores_clean.parquet",
        "experiment_assignment_clean.parquet",
        "cost_rider_by_hour.parquet"
    ]

    missing_files = [
        filename
        for filename in required_files
        if not (DATA_DIR / filename).exists()
    ]

    if missing_files:
        raise FileNotFoundError(
            "Missing cleaned data files: "
            + ", ".join(missing_files)
        )

    orders = pd.read_parquet(
        DATA_DIR / "delivered_orders.parquet"
    )

    customers = pd.read_parquet(
        DATA_DIR / "customers_clean.parquet"
    )

    stores = pd.read_parquet(
        DATA_DIR / "stores_clean.parquet"
    )

    assignments = pd.read_parquet(
        DATA_DIR / "experiment_assignment_clean.parquet"
    )

    rider_costs = pd.read_parquet(
        DATA_DIR / "cost_rider_by_hour.parquet"
    )

    return orders, customers, stores, assignments, rider_costs


try:
    (
        orders,
        customers,
        stores,
        assignments,
        rider_costs
    ) = load_data()

except Exception as error:
    st.error(f"Unable to load dashboard data: {error}")
    st.stop()


# ------------------------------------------------------------
# PREPARE POST-LAUNCH ORDERS
# ------------------------------------------------------------

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"]
)

orders["order_date"] = pd.to_datetime(
    orders["order_date"]
).dt.normalize()

orders = orders.loc[
    orders["is_post_launch"] == True
].copy()

orders = orders.loc[
    orders["created_at_ist"] >= LAUNCH_DATE
].copy()


# ------------------------------------------------------------
# ADD EXPERIMENT GROUP
# ------------------------------------------------------------

orders = orders.merge(
    assignments[["customer_id", "experiment_group"]],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

if orders["experiment_group"].isna().any():
    st.error(
        "Some post-launch delivered orders do not have "
        "an experiment assignment. Please investigate the data."
    )
    st.stop()


# ------------------------------------------------------------
# ADD HOUR BAND
# ------------------------------------------------------------

orders["hour_band"] = np.select(
    [
        orders["hour"].between(0, 3),
        orders["hour"].between(4, 5)
        | orders["hour"].between(22, 23),
        orders["hour"].between(6, 21)
    ],
    [
        "Night",
        "Early/Late",
        "Core Day"
    ],
    default="Unknown"
)


# ------------------------------------------------------------
# ADD WEEK
# Weeks start on Monday.
# ------------------------------------------------------------

orders["week_start"] = (
    orders["created_at_ist"]
    .dt.to_period("W-SUN")
    .dt.start_time
)


# ------------------------------------------------------------
# CALCULATE ORDER-LEVEL VARIABLE CONTRIBUTION
# ------------------------------------------------------------

rider_cost_map = rider_costs.set_index(
    "hour"
)["rider_cost_per_order"]

orders["rider_cost"] = orders["hour"].map(
    rider_cost_map
)

if orders["rider_cost"].isna().any():
    st.error(
        "Rider cost is missing for one or more order hours."
    )
    st.stop()


# Net revenue = 22% of (GMV - discount) + delivery fee
orders["net_revenue"] = (
    PLATFORM_REVENUE_RATE
    * (orders["gmv"] - orders["discount"])
    + orders["delivery_fee"]
)

orders["packaging_cost"] = PACKAGING_COST_PER_ORDER

orders["variable_contribution"] = (
    orders["net_revenue"]
    - orders["rider_cost"]
    - orders["packaging_cost"]
)


# ------------------------------------------------------------
# PREPARE CUSTOMER ASSIGNMENT COUNTS BY CITY
# Used for transparent overhead allocation.
# ------------------------------------------------------------

assignment_city = assignments.merge(
    customers[["customer_id", "city"]],
    on="customer_id",
    how="left",
    validate="one_to_one"
)

assignment_counts = (
    assignment_city
    .groupby(["city", "experiment_group"])
    ["customer_id"]
    .nunique()
    .reset_index(name="assigned_customers")
)

total_assigned_by_city = (
    assignment_city
    .groupby("city")["customer_id"]
    .nunique()
)


# ------------------------------------------------------------
# BUILD COMPLETE NIGHT STORE-DATE GRID
# This includes store-nights with zero orders.
# ------------------------------------------------------------

night_stores = stores.loc[
    stores["night_enabled"] == True,
    ["store_id", "city"]
].copy()

calendar_dates = pd.DataFrame({
    "night_date": pd.date_range(
        start=LAUNCH_DATE,
        end=DATA_END_DATE,
        freq="D"
    )
})

night_stores["_key"] = 1
calendar_dates["_key"] = 1

store_night_grid = (
    night_stores
    .merge(calendar_dates, on="_key")
    .drop(columns="_key")
)

store_night_grid["night_overhead"] = (
    NIGHT_OVERHEAD_PER_STORE_NIGHT
)


# ------------------------------------------------------------
# FILTER CONTROLS
# ------------------------------------------------------------

st.sidebar.header("Dashboard Filters")

city_options = [
    "All Cities"
] + sorted(orders["city"].dropna().unique().tolist())

selected_city = st.sidebar.selectbox(
    "City",
    city_options
)

hour_options = [
    "All Hour Bands",
    "Night",
    "Early/Late",
    "Core Day"
]

selected_hour_band = st.sidebar.selectbox(
    "Hour Band",
    hour_options
)

week_values = sorted(
    orders["week_start"].dropna().unique()
)

week_labels = {
    "All Weeks": None
}

for week in week_values:
    week_timestamp = pd.Timestamp(week)
    label = f"Week of {week_timestamp:%d %b %Y}"
    week_labels[label] = week_timestamp

selected_week_label = st.sidebar.selectbox(
    "Week",
    list(week_labels.keys())
)

selected_week = week_labels[selected_week_label]

experiment_options = [
    "All Groups",
    "control",
    "free_delivery"
]

selected_experiment = st.sidebar.selectbox(
    "Experiment Group",
    experiment_options
)


# ------------------------------------------------------------
# APPLY FILTERS TO ORDERS
# ------------------------------------------------------------

filtered_orders = orders.copy()

if selected_city != "All Cities":
    filtered_orders = filtered_orders.loc[
        filtered_orders["city"] == selected_city
    ]

if selected_hour_band != "All Hour Bands":
    filtered_orders = filtered_orders.loc[
        filtered_orders["hour_band"] == selected_hour_band
    ]

if selected_week is not None:
    filtered_orders = filtered_orders.loc[
        filtered_orders["week_start"] == selected_week
    ]

if selected_experiment != "All Groups":
    filtered_orders = filtered_orders.loc[
        filtered_orders["experiment_group"] == selected_experiment
    ]


# ------------------------------------------------------------
# CALCULATE NIGHT OVERHEAD FOR THE FILTER SELECTION
# ------------------------------------------------------------

filtered_store_nights = store_night_grid.copy()

if selected_city != "All Cities":
    filtered_store_nights = filtered_store_nights.loc[
        filtered_store_nights["city"] == selected_city
    ]

if selected_week is not None:
    week_end = selected_week + pd.Timedelta(days=6)

    filtered_store_nights = filtered_store_nights.loc[
        filtered_store_nights["night_date"].between(
            selected_week,
            week_end
        )
    ]

# Night overhead applies only when Night orders are included.
include_night_overhead = (
    selected_hour_band in ["All Hour Bands", "Night"]
)

if not include_night_overhead:
    filtered_store_nights = filtered_store_nights.iloc[0:0]


# Calculate overhead city by city.
overhead_by_city = (
    filtered_store_nights
    .groupby("city")["night_overhead"]
    .sum()
)

if selected_experiment == "All Groups":

    allocated_overhead = float(
        overhead_by_city.sum()
    )

else:

    allocated_overhead = 0.0

    for city, city_overhead in overhead_by_city.items():

        city_total_assigned = int(
            total_assigned_by_city.get(city, 0)
        )

        city_group_rows = assignment_counts.loc[
            (assignment_counts["city"] == city)
            & (
                assignment_counts["experiment_group"]
                == selected_experiment
            )
        ]

        if city_group_rows.empty or city_total_assigned == 0:
            continue

        city_group_assigned = int(
            city_group_rows["assigned_customers"].iloc[0]
        )

        group_share = (
            city_group_assigned / city_total_assigned
        )

        allocated_overhead += (
            city_overhead * group_share
        )


# ------------------------------------------------------------
# CALCULATE DASHBOARD KPIs
# ------------------------------------------------------------

total_orders = len(filtered_orders)

total_gmv = float(
    filtered_orders["gmv"].sum()
)

aov = (
    total_gmv / total_orders
    if total_orders > 0
    else 0.0
)

total_variable_contribution = float(
    filtered_orders["variable_contribution"].sum()
)

total_contribution = (
    total_variable_contribution - allocated_overhead
)

contribution_per_order = (
    total_contribution / total_orders
    if total_orders > 0
    else 0.0
)

customer_order_counts = (
    filtered_orders
    .groupby("customer_id")["order_id"]
    .nunique()
)

active_customers = len(customer_order_counts)

repeat_customers = int(
    (customer_order_counts >= 2).sum()
)

repeat_rate = (
    repeat_customers / active_customers * 100
    if active_customers > 0
    else 0.0
)

on_time_orders = int(
    (
        filtered_orders["delivered_minutes"]
        <= filtered_orders["promised_minutes"]
    ).sum()
)

on_time_rate = (
    on_time_orders / total_orders * 100
    if total_orders > 0
    else 0.0
)


# ------------------------------------------------------------
# KPI CARDS
# ------------------------------------------------------------

st.subheader("Business Performance")

kpi1, kpi2, kpi3 = st.columns(3)
kpi4, kpi5, kpi6 = st.columns(3)

kpi1.metric(
    "Delivered Orders",
    f"{total_orders:,}"
)

kpi2.metric(
    "GMV",
    f"₹{total_gmv:,.0f}"
)

kpi3.metric(
    "Average Order Value",
    f"₹{aov:,.2f}"
)

kpi4.metric(
    "Contribution Margin / Order",
    f"₹{contribution_per_order:,.2f}"
)

kpi5.metric(
    "Repeat Rate",
    f"{repeat_rate:.2f}%"
)

kpi6.metric(
    "On-Time Delivery",
    f"{on_time_rate:.2f}%"
)

st.caption(
    "GMV is the sum of delivered-order GMV before discounts. "
    "AOV = GMV / delivered orders. "
    "Repeat Rate = customers with 2+ orders / customers with 1+ orders. "
    "On-Time = delivered minutes less than or equal to promised minutes."
)

st.caption(
    f"Allocated night overhead: ₹{allocated_overhead:,.2f}. "
    "When an experiment group is selected, fixed overhead is allocated "
    "using that group's share of assigned customers within each city."
)


# ------------------------------------------------------------
# ORDER TREND
# ------------------------------------------------------------

st.divider()
st.subheader("1. Daily Order Trend")

if filtered_orders.empty:

    st.info("No orders match the selected filters.")

else:

    daily_orders = (
        filtered_orders
        .groupby("order_date")
        .size()
        .reset_index(name="orders")
    )

    daily_chart = px.line(
        daily_orders,
        x="order_date",
        y="orders",
        markers=True,
        title="Delivered Orders by Date"
    )

    daily_chart.update_layout(
        xaxis_title="Order Date",
        yaxis_title="Delivered Orders"
    )

    st.plotly_chart(
        daily_chart,
        use_container_width=True
    )


# ------------------------------------------------------------
# HOURLY DEMAND
# ------------------------------------------------------------

st.subheader("2. Hourly Demand")

if filtered_orders.empty:

    st.info("No hourly data available for these filters.")

else:

    hourly_orders = (
        filtered_orders
        .groupby("hour")
        .size()
        .reindex(range(24), fill_value=0)
        .rename("orders")
        .reset_index()
    )

    hourly_chart = px.bar(
        hourly_orders,
        x="hour",
        y="orders",
        title="Delivered Orders by Hour"
    )

    hourly_chart.update_layout(
        xaxis_title="Hour of Day (IST)",
        yaxis_title="Delivered Orders",
        xaxis=dict(
            tickmode="linear",
            dtick=1
        )
    )

    st.plotly_chart(
        hourly_chart,
        use_container_width=True
    )


# ------------------------------------------------------------
# CITY PERFORMANCE
# ------------------------------------------------------------

st.subheader("3. City Performance")

if filtered_orders.empty:

    st.info("No city performance data available.")

else:

    city_performance = (
        filtered_orders
        .groupby("city")
        .agg(
            orders=("order_id", "nunique"),
            gmv=("gmv", "sum"),
            variable_contribution=(
                "variable_contribution",
                "sum"
            )
        )
        .reset_index()
    )

    city_performance["allocated_overhead"] = 0.0

    for index, row in city_performance.iterrows():

        city = row["city"]

        city_overhead = float(
            overhead_by_city.get(city, 0.0)
        )

        if selected_experiment == "All Groups":

            city_performance.loc[
                index,
                "allocated_overhead"
            ] = city_overhead

        else:

            city_total_assigned = int(
                total_assigned_by_city.get(city, 0)
            )

            city_group_rows = assignment_counts.loc[
                (assignment_counts["city"] == city)
                & (
                    assignment_counts["experiment_group"]
                    == selected_experiment
                )
            ]

            if (
                not city_group_rows.empty
                and city_total_assigned > 0
            ):

                city_group_assigned = int(
                    city_group_rows["assigned_customers"].iloc[0]
                )

                city_share = (
                    city_group_assigned / city_total_assigned
                )

                city_performance.loc[
                    index,
                    "allocated_overhead"
                ] = city_overhead * city_share

    city_performance["contribution"] = (
        city_performance["variable_contribution"]
        - city_performance["allocated_overhead"]
    )

    city_performance["contribution_per_order"] = (
        city_performance["contribution"]
        / city_performance["orders"].replace(0, np.nan)
    )

    city_chart = px.bar(
        city_performance,
        x="city",
        y="contribution_per_order",
        title="Contribution Margin per Order by City",
        labels={
            "city": "City",
            "contribution_per_order": "Contribution Margin / Order (₹)"
        }
    )

    st.plotly_chart(
        city_chart,
        use_container_width=True
    )

    st.dataframe(
        city_performance[
            [
                "city",
                "orders",
                "gmv",
                "allocated_overhead",
                "contribution",
                "contribution_per_order"
            ]
        ].round(2),
        use_container_width=True,
        hide_index=True
    )


# ------------------------------------------------------------
# EXPERIMENT GROUP COMPARISON
# ------------------------------------------------------------

st.subheader("4. Experiment Group Comparison")

if selected_experiment == "All Groups":

    experiment_orders = filtered_orders.copy()

    if selected_city == "All Cities":

        selected_assignment_city = assignment_city.copy()

    else:

        selected_assignment_city = assignment_city.loc[
            assignment_city["city"] == selected_city
        ].copy()

    assigned_by_group = (
        selected_assignment_city
        .groupby("experiment_group")["customer_id"]
        .nunique()
    )

    experiment_summary = (
        experiment_orders
        .groupby("experiment_group")
        .agg(
            delivered_orders=("order_id", "nunique"),
            gmv=("gmv", "sum"),
            customers_with_orders=("customer_id", "nunique")
        )
    )

    experiment_summary["assigned_customers"] = (
        assigned_by_group
    )

    experiment_summary = (
        experiment_summary
        .fillna(0)
        .reset_index()
    )

    experiment_summary["orders_per_assigned_customer"] = (
        experiment_summary["delivered_orders"]
        / experiment_summary["assigned_customers"].replace(0, np.nan)
    )

    experiment_chart = px.bar(
        experiment_summary,
        x="experiment_group",
        y="orders_per_assigned_customer",
        title="Delivered Orders per Assigned Customer",
        labels={
            "experiment_group": "Experiment Group",
            "orders_per_assigned_customer": "Orders per Assigned Customer"
        }
    )

    st.plotly_chart(
        experiment_chart,
        use_container_width=True
    )

    st.dataframe(
        experiment_summary.round(3),
        use_container_width=True,
        hide_index=True
    )

else:

    st.info(
        "Select 'All Groups' in the Experiment Group filter "
        "to compare control and free_delivery side by side."
    )


# ------------------------------------------------------------
# ORDER-LEVEL DRILL-DOWN
# ------------------------------------------------------------

st.divider()
st.subheader("5. Order-Level Drill-Down")

st.write(
    f"Showing {len(filtered_orders):,} orders matching the selected filters."
)

drilldown_columns = [
    "order_id",
    "customer_id",
    "city",
    "store_id",
    "created_at_ist",
    "hour",
    "hour_band",
    "experiment_group",
    "gmv",
    "discount",
    "delivery_fee",
    "net_revenue",
    "rider_cost",
    "packaging_cost",
    "variable_contribution",
    "promised_minutes",
    "delivered_minutes"
]

if filtered_orders.empty:

    st.info("No order records to display.")

else:

    st.dataframe(
        filtered_orders[drilldown_columns]
        .sort_values("created_at_ist", ascending=False),
        use_container_width=True,
        hide_index=True
    )

    csv_data = filtered_orders[
        drilldown_columns
    ].to_csv(index=False).encode("utf-8")

    st.download_button(
        label="Download Filtered Orders CSV",
        data=csv_data,
        file_name="zippto_filtered_orders.csv",
        mime="text/csv"
    )


# ------------------------------------------------------------
# FOOTER
# ------------------------------------------------------------

st.divider()

st.caption(
    "Zippto Night Owl Analytics | AccioJob AI Open 2026 | "
    "Data source: cleaned project Parquet files"
)
