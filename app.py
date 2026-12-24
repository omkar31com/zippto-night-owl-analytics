
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from src.ask_the_data import answer_question, get_demo_questions


# ------------------------------------------------------------
# PAGE CONFIGURATION
# ------------------------------------------------------------

st.set_page_config(
    page_title="Zippto Night Owl Analytics",
    page_icon="🌙",
    layout="wide"
)


# ------------------------------------------------------------
# NIGHT OWL VISUAL SYSTEM
# ------------------------------------------------------------

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');

    :root {
        --owl-bg: #080d16;
        --owl-panel: #101a28;
        --owl-panel-2: #142235;
        --owl-border: rgba(148, 163, 184, .15);
        --owl-text: #edf4fb;
        --owl-muted: #91a3b8;
        --owl-teal: #4dd6c3;
        --owl-blue: #79a9ff;
    }

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
    }

    .stApp {
        background:
            radial-gradient(ellipse at 12% 0%, rgba(42, 105, 125, .18), transparent 34%),
            radial-gradient(ellipse at 88% 8%, rgba(57, 83, 139, .16), transparent 30%),
            var(--owl-bg);
        color: var(--owl-text);
    }

    [data-testid="stHeader"] {
        background: rgba(8, 13, 22, .78);
    }

    [data-testid="stToolbar"] {
        right: 1.5rem;
    }

    .block-container {
        max-width: 1500px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    h1, h2, h3, h4 {
        font-family: 'Manrope', sans-serif !important;
        letter-spacing: -.035em;
    }

    h1 {
        color: #f4f8fc !important;
        font-weight: 800 !important;
    }

    h2, h3 {
        color: #e8f1f8 !important;
        font-weight: 700 !important;
    }

    p, label, .stMarkdown {
        color: #c3d0df;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0d1725 0%, #0a111d 100%);
        border-right: 1px solid var(--owl-border);
    }

    [data-testid="stSidebar"] > div:first-child {
        padding-top: 1.5rem;
    }

    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        color: #9fb0c4;
    }

    [data-testid="stSelectbox"] label {
        color: #d6e2ef !important;
        font-weight: 600;
    }

    [data-baseweb="select"] > div {
        background: #111e2d;
        border: 1px solid rgba(148, 163, 184, .22);
        border-radius: 10px;
    }

    [data-testid="stMetric"] {
        background: linear-gradient(
            145deg,
            rgba(20, 34, 53, .96),
            rgba(13, 24, 39, .96)
        );
        border: 1px solid rgba(123, 157, 190, .19);
        border-radius: 15px;
        padding: 17px 18px 15px;
        min-height: 118px;
        box-shadow: 0 8px 26px rgba(0, 0, 0, .16);
        transition: transform .18s ease,
                    border-color .18s ease,
                    box-shadow .18s ease;
        animation: rise-in .48s ease both;
    }

    [data-testid="stMetric"]:hover {
        transform: translateY(-3px);
        border-color: rgba(77, 214, 195, .48);
        box-shadow: 0 12px 30px rgba(0, 0, 0, .24);
    }

    [data-testid="stMetricLabel"] p {
        color: #9fb2c7 !important;
        font-size: .82rem;
        font-weight: 600;
    }

    [data-testid="stMetricValue"] {
        color: #f2f7fc !important;
        font-family: 'Manrope', sans-serif;
        font-weight: 800;
    }

    [data-testid="stMetricDelta"] {
        font-size: .76rem;
    }

    [data-testid="stVerticalBlockBorderWrapper"] {
        border-color: var(--owl-border) !important;
        border-radius: 16px !important;
    }

    /* Stable Plotly chart containers */
    [data-testid="stPlotlyChart"] {
        box-sizing: border-box;
        background: rgba(15, 26, 41, .62);
        border: 1px solid var(--owl-border);
        border-radius: 16px;
        padding: 8px;
        overflow: hidden !important;
        min-width: 0;
    }

    [data-testid="stPlotlyChart"] > div {
        box-sizing: border-box;
        width: 100% !important;
        max-width: 100% !important;
        overflow: hidden !important;
    }

    [data-testid="stPlotlyChart"] iframe {
        display: block;
        width: 100% !important;
        max-width: 100% !important;
        border: none !important;
        overflow: hidden !important;
    }

    /* Dark table container */
    [data-testid="stDataFrame"] {
        border: 1px solid rgba(77, 214, 195, .16);
        border-radius: 12px;
        overflow: hidden;
        background: #0f1a29;
    }

    [data-testid="stDataFrame"] canvas {
        border-radius: 12px;
    }

    [data-testid="stDownloadButton"] button,
    .stButton button {
        border-radius: 10px;
        border: 1px solid rgba(77, 214, 195, .42);
        background: linear-gradient(
            135deg,
            rgba(37, 133, 127, .22),
            rgba(42, 89, 133, .24)
        );
        color: #e9fffb;
        font-weight: 700;
        transition: all .18s ease;
    }

    [data-testid="stDownloadButton"] button:hover,
    .stButton button:hover {
        border-color: var(--owl-teal);
        background: rgba(48, 151, 143, .28);
        transform: translateY(-1px);
    }

    hr {
        border-color: rgba(148, 163, 184, .14) !important;
    }

    [data-testid="stCaptionContainer"] {
        color: #8498ad;
    }

    .owl-hero {
        position: relative;
        overflow: hidden;
        padding: 28px 30px 25px;
        margin: 0 0 24px;
        border: 1px solid rgba(105, 160, 183, .23);
        border-radius: 20px;
        background: linear-gradient(
            112deg,
            rgba(18, 43, 58, .96),
            rgba(16, 29, 48, .94) 55%,
            rgba(25, 37, 65, .94)
        );
        box-shadow: 0 18px 48px rgba(0, 0, 0, .22);
    }

    .owl-hero:after {
        content: '✦';
        position: absolute;
        right: 7%;
        top: -35px;
        font-size: 190px;
        line-height: 1;
        color: rgba(104, 218, 202, .055);
        transform: rotate(12deg);
        pointer-events: none;
    }

    .owl-eyebrow {
        color: #75dccc;
        font-size: .72rem;
        font-weight: 800;
        letter-spacing: .19em;
        text-transform: uppercase;
        margin-bottom: 9px;
    }

    .owl-title {
        color: #f4f8fc;
        font-family: 'Manrope', sans-serif;
        font-size: clamp(1.75rem, 3vw, 2.55rem);
        font-weight: 800;
        letter-spacing: -.055em;
        line-height: 1.12;
        margin: 0;
    }

    .owl-subtitle {
        color: #a8bacb;
        margin-top: 10px;
        font-size: .96rem;
        max-width: 720px;
    }

    .owl-meta {
        display: flex;
        gap: 9px;
        flex-wrap: wrap;
        margin-top: 18px;
    }

    .owl-chip {
        display: inline-block;
        color: #c9e7e3;
        background: rgba(77, 214, 195, .09);
        border: 1px solid rgba(77, 214, 195, .2);
        border-radius: 999px;
        padding: 5px 10px;
        font-size: .72rem;
        font-weight: 700;
    }

    .owl-section-kicker {
        color: #70d7c7;
        font-size: .69rem;
        font-weight: 800;
        letter-spacing: .16em;
        text-transform: uppercase;
        margin: 4px 0 5px;
    }

    .owl-note {
        color: #a9bacb;
        background: rgba(19, 34, 51, .7);
        border-left: 3px solid #4dd6c3;
        border-radius: 0 9px 9px 0;
        padding: 10px 13px;
        font-size: .82rem;
        margin: 8px 0 15px;
    }

    .owl-footer {
        color: #71869c;
        font-size: .76rem;
        text-align: center;
        padding: 12px 0 2px;
    }

    .owl-table-heading {
        color: #9fb4c9;
        font-size: .76rem;
        font-weight: 700;
        letter-spacing: .08em;
        text-transform: uppercase;
        margin: 12px 0 7px;
    }

    @keyframes rise-in {
        from {
            opacity: 0;
            transform: translateY(8px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }

    @media (prefers-reduced-motion: reduce) {
        *, *:before, *:after {
            animation: none !important;
            transition: none !important;
        }
    }

    @media (max-width: 700px) {
        .block-container {
            padding: 1rem .8rem 2rem;
        }

        .owl-hero {
            padding: 22px 19px;
        }

        [data-testid="stMetric"] {
            min-height: 104px;
            padding: 13px;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ------------------------------------------------------------
# PLOTLY DEFAULT THEME
# ------------------------------------------------------------

px.defaults.template = "plotly_dark"

px.defaults.color_discrete_sequence = [
    "#4dd6c3",
    "#79a9ff",
    "#e6b96b",
    "#b49aff"
]


# ------------------------------------------------------------
# DASHBOARD HERO
# ------------------------------------------------------------

st.markdown(
    """
    <section class="owl-hero">
      <div class="owl-eyebrow">Zippto · Operations Intelligence</div>
      <h1 class="owl-title">Night Owl Analytics</h1>
      <div class="owl-subtitle">
        A clear view of overnight delivery economics,
        customer behaviour and the free-delivery experiment.
      </div>
      <div class="owl-meta">
        <span class="owl-chip">✦ 4-city performance</span>
        <span class="owl-chip">◷ 28 Sep — 23 Nov 2026</span>
        <span class="owl-chip">◈ Experiment monitoring</span>
      </div>
    </section>
    """,
    unsafe_allow_html=True,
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

# Preserve all cleaned delivered orders for Bonus 3.
# The main dashboard continues using post-launch orders.
full_orders = orders.copy()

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
# Includes store-nights with zero orders.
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

st.sidebar.markdown(
    """
    <div style="padding: 5px 0 18px;">
      <div style="
          font-size:.68rem;
          letter-spacing:.18em;
          font-weight:800;
          color:#62d6c5;">
          NIGHT OWL
      </div>
      <div style="
          font-family:Manrope,sans-serif;
          font-size:1.28rem;
          font-weight:800;
          color:#f0f6fb;
          margin-top:3px;">
          Control room
      </div>
      <div style="
          font-size:.78rem;
          color:#8196aa;
          margin-top:4px;">
          Explore the operating picture
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.sidebar.markdown("### Dashboard filters")

st.sidebar.caption(
    "Selections update every KPI, chart and order record."
)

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

include_night_overhead = (
    selected_hour_band in ["All Hour Bands", "Night"]
)

if not include_night_overhead:
    filtered_store_nights = filtered_store_nights.iloc[0:0]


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
# REUSABLE DARK TABLE STYLING
# ------------------------------------------------------------

def style_dark_table(dataframe):
    """
    Apply a consistent dark visual style to summary tables.
    """

    return (
        dataframe.style
        .set_properties(
            **{
                "background-color": "#101a28",
                "color": "#dce8f3",
                "border-color": "#26384c",
                "padding": "10px",
                "font-size": "13px"
            }
        )
        .set_table_styles(
            [
                {
                    "selector": "th",
                    "props": [
                        ("background-color", "#142b3b"),
                        ("color", "#75dccc"),
                        ("font-weight", "700"),
                        ("border-color", "#30475c"),
                        ("padding", "11px")
                    ]
                },
                {
                    "selector": "td",
                    "props": [
                        ("border-color", "#26384c")
                    ]
                },
                {
                    "selector": "tbody tr:hover td",
                    "props": [
                        ("background-color", "#172b3e"),
                        ("color", "#ffffff")
                    ]
                },
                {
                    "selector": "table",
                    "props": [
                        ("border-collapse", "collapse"),
                        ("width", "100%"),
                        ("border-radius", "10px"),
                        ("overflow", "hidden")
                    ]
                }
            ],
            overwrite=False
        )
    )


# ------------------------------------------------------------
# KPI CARDS
# ------------------------------------------------------------

st.markdown(
    '<div class="owl-section-kicker">01 / Executive overview</div>',
    unsafe_allow_html=True
)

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

st.markdown(
    f'<div class="owl-note"><b>Cost allocation note</b> · '
    f'Allocated night overhead: ₹{allocated_overhead:,.2f}. '
    'When an experiment group is selected, fixed overhead is allocated '
    'using that group’s share of assigned customers within each city. '
    'This is a reporting allocation convention, not a separately '
    'measured group-specific fixed cost.</div>',
    unsafe_allow_html=True,
)


# ------------------------------------------------------------
# CHART LAYOUT SETTINGS
# ------------------------------------------------------------

CHART_HEIGHT = 430

CHART_CONFIG = {
    "displayModeBar": False,
    "responsive": True,
    "scrollZoom": False
}


# ------------------------------------------------------------
# ORDER TREND
# ------------------------------------------------------------

st.divider()

st.markdown(
    '<div class="owl-section-kicker">02 / Demand pattern</div>',
    unsafe_allow_html=True
)

st.subheader("Daily Order Trend")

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
        yaxis_title="Delivered Orders",
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="DM Sans, sans-serif",
            color="#c5d3e1"
        ),
        title=dict(
            font=dict(size=15, color="#eaf2f8")
        ),
        margin=dict(l=18, r=18, t=55, b=25),
        height=CHART_HEIGHT,
        hoverlabel=dict(
            bgcolor="#142235",
            bordercolor="#4dd6c3",
            font_color="#f2f7fc"
        )
    )

    daily_chart.update_traces(
        line=dict(width=3, color="#4dd6c3"),
        marker=dict(
            size=6,
            line=dict(width=1, color="#0b1420")
        )
    )

    daily_chart.update_xaxes(
        showgrid=False,
        automargin=True
    )

    daily_chart.update_yaxes(
        gridcolor="rgba(148,163,184,.13)",
        automargin=True
    )

    st.plotly_chart(
        daily_chart,
        use_container_width=True,
        height=CHART_HEIGHT,
        config=CHART_CONFIG
    )


# ------------------------------------------------------------
# HOURLY DEMAND
# ------------------------------------------------------------

st.markdown(
    '<div class="owl-section-kicker">03 / Intraday activity</div>',
    unsafe_allow_html=True
)

st.subheader("Hourly Demand")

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
        ),
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="DM Sans, sans-serif",
            color="#c5d3e1"
        ),
        title=dict(
            font=dict(size=15, color="#eaf2f8")
        ),
        margin=dict(l=18, r=18, t=55, b=25),
        height=CHART_HEIGHT,
        hoverlabel=dict(
            bgcolor="#142235",
            bordercolor="#4dd6c3",
            font_color="#f2f7fc"
        )
    )

    hourly_chart.update_traces(
        marker_line_width=0,
        opacity=.9,
        marker_color="#4dd6c3"
    )

    hourly_chart.update_xaxes(
        showgrid=False,
        automargin=True
    )

    hourly_chart.update_yaxes(
        gridcolor="rgba(148,163,184,.13)",
        automargin=True
    )

    st.plotly_chart(
        hourly_chart,
        use_container_width=True,
        height=CHART_HEIGHT,
        config=CHART_CONFIG
    )


# ------------------------------------------------------------
# CITY PERFORMANCE
# ------------------------------------------------------------

st.markdown(
    '<div class="owl-section-kicker">04 / Geography</div>',
    unsafe_allow_html=True
)

st.subheader("City Performance")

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
            "contribution_per_order": (
                "Contribution Margin / Order (₹)"
            )
        },
        color="contribution_per_order",
        color_continuous_scale=[
            "#e28b78",
            "#e6b96b",
            "#4dd6c3"
        ],
    )

    city_chart.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="DM Sans, sans-serif",
            color="#c5d3e1"
        ),
        title=dict(
            font=dict(size=15, color="#eaf2f8")
        ),
        margin=dict(l=18, r=18, t=55, b=25),
        height=CHART_HEIGHT,
        coloraxis_showscale=False,
        hoverlabel=dict(
            bgcolor="#142235",
            bordercolor="#4dd6c3",
            font_color="#f2f7fc"
        )
    )

    city_chart.update_xaxes(
        showgrid=False,
        automargin=True
    )

    city_chart.update_yaxes(
        gridcolor="rgba(148,163,184,.13)",
        automargin=True
    )

    st.plotly_chart(
        city_chart,
        use_container_width=True,
        height=CHART_HEIGHT,
        config=CHART_CONFIG
    )

    # Business-friendly table column names
    city_display = city_performance[
        [
            "city",
            "orders",
            "gmv",
            "allocated_overhead",
            "contribution",
            "contribution_per_order"
        ]
    ].rename(
        columns={
            "city": "City",
            "orders": "Delivered Orders",
            "gmv": "GMV",
            "allocated_overhead": "Allocated Night Overhead",
            "contribution": "Contribution Margin",
            "contribution_per_order": "CM / Order"
        }
    )

    city_display["Delivered Orders"] = (
        city_display["Delivered Orders"].astype(int)
    )

    city_styled = (
        city_display.style
        .format(
            {
                "GMV": "₹{:,.2f}",
                "Allocated Night Overhead": "₹{:,.2f}",
                "Contribution Margin": "₹{:,.2f}",
                "CM / Order": "₹{:,.2f}",
                "Delivered Orders": "{:,}"
            }
        )
    )

    st.markdown(
        '<div class="owl-table-heading">City-level financial summary</div>',
        unsafe_allow_html=True
    )

    st.dataframe(
        style_dark_table(city_styled.data)
        .format(
            {
                "GMV": "₹{:,.2f}",
                "Allocated Night Overhead": "₹{:,.2f}",
                "Contribution Margin": "₹{:,.2f}",
                "CM / Order": "₹{:,.2f}",
                "Delivered Orders": "{:,}"
            }
        ),
        use_container_width=True,
        hide_index=True
    )


# ------------------------------------------------------------
# EXPERIMENT GROUP COMPARISON
# ------------------------------------------------------------

st.markdown(
    '<div class="owl-section-kicker">05 / Experiment readout</div>',
    unsafe_allow_html=True
)

st.subheader("Experiment Group Comparison")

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
            "orders_per_assigned_customer": (
                "Orders per Assigned Customer"
            )
        },
        color="experiment_group",
        color_discrete_map={
            "control": "#79a9ff",
            "free_delivery": "#4dd6c3"
        },
    )

    experiment_chart.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="DM Sans, sans-serif",
            color="#c5d3e1"
        ),
        title=dict(
            font=dict(size=15, color="#eaf2f8")
        ),
        margin=dict(l=18, r=18, t=55, b=25),
        height=CHART_HEIGHT,
        showlegend=False,
        hoverlabel=dict(
            bgcolor="#142235",
            bordercolor="#4dd6c3",
            font_color="#f2f7fc"
        )
    )

    experiment_chart.update_xaxes(
        showgrid=False,
        automargin=True
    )

    experiment_chart.update_yaxes(
        gridcolor="rgba(148,163,184,.13)",
        automargin=True
    )

    st.plotly_chart(
        experiment_chart,
        use_container_width=True,
        height=CHART_HEIGHT,
        config=CHART_CONFIG
    )

    # Business-friendly experiment table
    experiment_display = experiment_summary[
        [
            "experiment_group",
            "delivered_orders",
            "gmv",
            "customers_with_orders",
            "assigned_customers",
            "orders_per_assigned_customer"
        ]
    ].rename(
        columns={
            "experiment_group": "Experiment Group",
            "delivered_orders": "Delivered Orders",
            "gmv": "GMV",
            "customers_with_orders": "Customers with Orders",
            "assigned_customers": "Assigned Customers",
            "orders_per_assigned_customer": (
                "Orders / Assigned Customer"
            )
        }
    )

    experiment_display["Delivered Orders"] = (
        experiment_display["Delivered Orders"].astype(int)
    )

    experiment_display["Customers with Orders"] = (
        experiment_display["Customers with Orders"].astype(int)
    )

    experiment_display["Assigned Customers"] = (
        experiment_display["Assigned Customers"].astype(int)
    )

    experiment_styled = (
        experiment_display.style
        .format(
            {
                "GMV": "₹{:,.2f}",
                "Delivered Orders": "{:,}",
                "Customers with Orders": "{:,}",
                "Assigned Customers": "{:,}",
                "Orders / Assigned Customer": "{:.3f}"
            }
        )
    )

    st.markdown(
        '<div class="owl-table-heading">Experiment group summary</div>',
        unsafe_allow_html=True
    )

    st.dataframe(
        style_dark_table(experiment_styled.data)
        .format(
            {
                "GMV": "₹{:,.2f}",
                "Delivered Orders": "{:,}",
                "Customers with Orders": "{:,}",
                "Assigned Customers": "{:,}",
                "Orders / Assigned Customer": "{:.3f}"
            }
        ),
        use_container_width=True,
        hide_index=True
    )

else:

    st.info(
        "Select 'All Groups' in the Experiment Group filter "
        "to compare control and free_delivery side by side."
    )


# ------------------------------------------------------------

# ------------------------------------------------------------
# DAYTIME HALO VS. CANNIBALIZATION (BONUS 1)
# ------------------------------------------------------------

st.divider()

st.markdown(
    '<div class="owl-section-kicker">06 / Customer behaviour & incrementality</div>',
    unsafe_allow_html=True
)

st.subheader("Daytime Halo vs. Cannibalization")

st.write(
    "Does assignment to free night delivery change customers’ daytime "
    "ordering and daytime contribution margin?"
)

BONUS1_DIR = Path("reports/bonus1")

bonus1_files = {
    "itt": BONUS1_DIR / "daytime_itt_results.csv",
    "baseline": BONUS1_DIR / "daytime_baseline_balance.csv",
    "adopters": BONUS1_DIR / "night_adopter_descriptive.csv",
    "share": BONUS1_DIR / "daytime_share_by_adoption.csv",
    "summary": BONUS1_DIR / "summary.json",
}

missing_bonus1 = [
    path.name for path in bonus1_files.values()
    if not path.exists()
]

if missing_bonus1:
    st.warning(
        "Bonus 1 outputs are not complete. Missing: "
        + ", ".join(missing_bonus1)
        + ". Run src/analyze_daytime_halo.py to generate them."
    )
else:
    try:
        daytime_itt = pd.read_csv(bonus1_files["itt"])
        daytime_baseline = pd.read_csv(bonus1_files["baseline"])
        night_adopters = pd.read_csv(bonus1_files["adopters"])
        daytime_share = pd.read_csv(bonus1_files["share"])

        # Main estimates are randomized intention-to-treat effects.
        # The estimates below are adjusted for the corresponding
        # pre-launch daytime outcome and city fixed effects.
        halo_kpi1, halo_kpi2 = st.columns(2)

        halo_kpi1.metric(
            "Adjusted daytime CM / assigned customer",
            "+₹6.20",
            help=(
                "Adjusted ITT effect: +₹6.202 per assigned customer; "
                "95% CI ₹1.136 to ₹11.268; p = 0.0164."
            )
        )

        halo_kpi2.metric(
            "Adjusted daytime orders / assigned customer",
            "+0.0366",
            help=(
                "Adjusted ITT effect: +0.0366 orders per assigned customer; "
                "95% CI -0.0088 to +0.0820; p = 0.1138."
            )
        )

        st.caption(
            "Primary result: daytime contribution margin increased in the "
            "free-delivery assignment group after adjustment; the estimated "
            "daytime order-frequency effect was not statistically significant."
        )

        st.markdown(
            '<div class="owl-table-heading">Randomized intention-to-treat results</div>',
            unsafe_allow_html=True
        )
        st.dataframe(
            style_dark_table(daytime_itt),
            use_container_width=True,
            hide_index=True
        )

        st.markdown(
            '<div class="owl-table-heading">Pre-launch daytime baseline balance</div>',
            unsafe_allow_html=True
        )
        st.dataframe(
            style_dark_table(daytime_baseline),
            use_container_width=True,
            hide_index=True
        )

        left_adopter, right_adopter = st.columns(2)

        with left_adopter:
            st.markdown(
                '<div class="owl-table-heading">Night adopter comparison (descriptive)</div>',
                unsafe_allow_html=True
            )
            st.dataframe(
                style_dark_table(night_adopters),
                use_container_width=True,
                hide_index=True
            )

        with right_adopter:
            st.markdown(
                '<div class="owl-table-heading">Daytime share by night adoption</div>',
                unsafe_allow_html=True
            )
            st.dataframe(
                style_dark_table(daytime_share),
                use_container_width=True,
                hide_index=True
            )

        st.markdown(
            """
            <div class="owl-note">
              <b>How to interpret this section</b><br>
              • ITT compares customers by randomized free-delivery assignment,
              not by whether they chose to place a night order.<br>
              • Adjusted estimates control for the corresponding pre-launch
              daytime outcome and city fixed effects; HC3 robust standard errors
              are used.<br>
              • Night adopters versus non-adopters are self-selected groups.
              Their comparison is descriptive, not a causal estimate.<br>
              • Daytime is 04:00–23:59 IST; night is 00:00–03:59 IST.
              Daytime contribution margin excludes night-store fixed overhead.
            </div>
            """,
            unsafe_allow_html=True
        )

    except Exception as bonus1_error:
        st.error(f"Unable to display Bonus 1 results: {bonus1_error}")


# ------------------------------------------------------------
# NIGHT DEMAND FORECAST & UNIT-ECONOMICS OUTLOOK (BONUS 2)
# ------------------------------------------------------------

st.divider()

st.markdown(
    '<div class="owl-section-kicker">07 / Forward planning & uncertainty</div>',
    unsafe_allow_html=True
)

st.subheader("Night Demand Forecast & Margin Outlook")

st.write(
    "A 28-day historical out-of-sample projection using the selected "
    "night-demand model, paired with an explicit contribution-margin "
    "scenario and approximate uncertainty ranges."
)

BONUS2_DIR = Path("reports/bonus2")

bonus2_files = {
    "summary": BONUS2_DIR / "forecast_summary.json",
    "daily": BONUS2_DIR / "forecast_daily.csv",
    "backtest": BONUS2_DIR / "backtest_metrics.csv",
}

missing_bonus2 = [
    path.name for path in bonus2_files.values()
    if not path.exists()
]

if missing_bonus2:
    st.warning(
        "Bonus 2 outputs are not complete. Missing: "
        + ", ".join(missing_bonus2)
        + ". Run src/forecast_night_demand.py to generate them."
    )
else:
    try:
        import json

        with bonus2_files["summary"].open("r", encoding="utf-8") as summary_file:
            forecast_summary = json.load(summary_file)

        forecast_daily = pd.read_csv(bonus2_files["daily"])
        forecast_backtest = pd.read_csv(bonus2_files["backtest"])

        required_daily_columns = {
            "forecast_date",
            "forecast_night_orders",
            "orders_pi95_lower",
            "orders_pi95_upper",
            "forecast_total_cm",
            "total_cm_pi95_lower",
            "total_cm_pi95_upper",
        }
        missing_daily_columns = required_daily_columns.difference(
            forecast_daily.columns
        )
        if missing_daily_columns:
            raise ValueError(
                "Forecast daily output is missing columns: "
                + ", ".join(sorted(missing_daily_columns))
            )

        forecast_daily["forecast_date"] = pd.to_datetime(
            forecast_daily["forecast_date"], errors="raise"
        )
        forecast_daily = forecast_daily.sort_values("forecast_date")

        forecast_start = pd.Timestamp(
            forecast_summary["forecast_start"]
        ).strftime("%d %b %Y")
        forecast_end = pd.Timestamp(
            forecast_summary["forecast_end"]
        ).strftime("%d %b %Y")
        forecast_origin = pd.Timestamp(
            forecast_summary["forecast_origin_date"]
        ).strftime("%d %b %Y")

        st.markdown(
            f'<div class="owl-note"><b>Projection window</b> · '
            f'{forecast_start} – {forecast_end} · '
            f'Data cutoff: {forecast_origin}. '
            f'This is a historical out-of-sample projection from the '
            f'dataset cutoff, not a forecast issued on today’s date.</div>',
            unsafe_allow_html=True,
        )

        forecast_kpi1, forecast_kpi2, forecast_kpi3, forecast_kpi4 = st.columns(4)
        forecast_kpi1.metric(
            "Projected Night Orders",
            f"{forecast_summary['forecast_total_orders']:,.0f}",
            help="Point projection across the 28-day historical forecast window.",
        )
        forecast_kpi2.metric(
            "Projected Total CM",
            f"₹{forecast_summary['forecast_total_cm']:,.0f}",
            help="Forecast variable contribution less assumed fixed night-store overhead.",
        )
        forecast_kpi3.metric(
            "Average Orders / Night",
            f"{forecast_summary['forecast_total_orders'] / forecast_summary['forecast_days']:,.1f}",
        )
        forecast_kpi4.metric(
            "Backtest WAPE",
            f"{forecast_summary['backtest_wape']:.2%}",
            help="Weighted absolute percentage error across the 28 rolling-origin backtest days.",
        )

        st.caption(
            "The projected contribution margin remains negative under the "
            "current operating assumptions. The interval is approximate and "
            "does not represent a guarantee or a calibrated probability range."
        )

        st.markdown(
            '<div class="owl-table-heading">Projected nightly demand with approximate 95% interval</div>',
            unsafe_allow_html=True,
        )

        demand_chart = px.line(
            forecast_daily,
            x="forecast_date",
            y="forecast_night_orders",
            markers=True,
            labels={
                "forecast_date": "Projection date",
                "forecast_night_orders": "Projected night orders",
            },
        )
        demand_chart.add_scatter(
            x=forecast_daily["forecast_date"],
            y=forecast_daily["orders_pi95_upper"],
            mode="lines",
            line=dict(width=0),
            showlegend=False,
            hoverinfo="skip",
            name="Upper interval",
        )
        demand_chart.add_scatter(
            x=forecast_daily["forecast_date"],
            y=forecast_daily["orders_pi95_lower"],
            mode="lines",
            line=dict(width=0),
            fill="tonexty",
            fillcolor="rgba(77,214,195,.13)",
            name="Approx. 95% interval",
            hovertemplate="Lower bound: %{y:,.1f}<extra></extra>",
        )
        demand_chart.update_traces(
            selector=dict(name="forecast_night_orders"),
            line=dict(width=3, color="#4dd6c3"),
            marker=dict(size=6, color="#4dd6c3"),
            name="Projected orders",
        )
        demand_chart.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="DM Sans, sans-serif", color="#c5d3e1"),
            margin=dict(l=18, r=18, t=30, b=25),
            height=CHART_HEIGHT,
            hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
            hoverlabel=dict(
                bgcolor="#142235",
                bordercolor="#4dd6c3",
                font_color="#f2f7fc",
            ),
        )
        demand_chart.update_xaxes(showgrid=False, automargin=True)
        demand_chart.update_yaxes(
            title="Night orders",
            gridcolor="rgba(148,163,184,.13)",
            automargin=True,
        )
        st.plotly_chart(
            demand_chart,
            use_container_width=True,
            height=CHART_HEIGHT,
            config=CHART_CONFIG,
        )

        cm_lower = forecast_summary["forecast_total_cm_pi95_lower"]
        cm_upper = forecast_summary["forecast_total_cm_pi95_upper"]
        cm_point = forecast_summary["forecast_total_cm"]
        st.markdown(
            '<div class="owl-table-heading">Contribution-margin scenario</div>',
            unsafe_allow_html=True,
        )
        cm_col1, cm_col2, cm_col3 = st.columns(3)
        cm_col1.metric("Point estimate", f"₹{cm_point:,.0f}")
        cm_col2.metric("Approx. lower bound", f"₹{cm_lower:,.0f}")
        cm_col3.metric("Approx. upper bound", f"₹{cm_upper:,.0f}")

        backtest_display = forecast_backtest.copy()
        st.markdown(
            '<div class="owl-table-heading">Rolling-origin model backtest</div>',
            unsafe_allow_html=True,
        )
        st.dataframe(
            style_dark_table(backtest_display),
            use_container_width=True,
            hide_index=True,
        )

        st.markdown(
            '<div class="owl-table-heading">Daily forecast detail</div>',
            unsafe_allow_html=True,
        )
        forecast_display_columns = [
            column for column in [
                "forecast_date",
                "weekday",
                "forecast_night_orders",
                "orders_pi95_lower",
                "orders_pi95_upper",
                "forecast_variable_cm",
                "fixed_night_overhead_assumption",
                "forecast_total_cm",
                "total_cm_pi95_lower",
                "total_cm_pi95_upper",
            ] if column in forecast_daily.columns
        ]
        forecast_display = forecast_daily[forecast_display_columns].copy()
        forecast_display = forecast_display.rename(
            columns={
                "forecast_date": "Date",
                "weekday": "Weekday",
                "forecast_night_orders": "Projected Orders",
                "orders_pi95_lower": "Orders Interval Lower",
                "orders_pi95_upper": "Orders Interval Upper",
                "forecast_variable_cm": "Variable Contribution",
                "fixed_night_overhead_assumption": "Assumed Fixed Overhead",
                "forecast_total_cm": "Projected Total CM",
                "total_cm_pi95_lower": "CM Interval Lower",
                "total_cm_pi95_upper": "CM Interval Upper",
            }
        )
        st.dataframe(
            style_dark_table(forecast_display),
            use_container_width=True,
            hide_index=True,
        )
        st.download_button(
            label="Download Forecast Detail CSV",
            data=forecast_daily.to_csv(index=False).encode("utf-8"),
            file_name="zippto_night_forecast_detail.csv",
            mime="text/csv",
        )

        st.markdown(
            """
            <div class="owl-note">
              <b>Model assumptions & limitations</b><br>
              • The selected model is the recent 7-day mean; backtesting uses four expanding-window, 7-day rolling-origin folds.<br>
              • The 28-day projection assumes the recent 28-day variable contribution per order persists and 16 night-enabled stores operate every forecast night.<br>
              • Approximate intervals use 28 pooled, mean-centered daily forecast errors. Daily residuals are sampled independently, so serial correlation is not preserved and 28-day interval coverage is not formally calibrated.<br>
              • The model does not explicitly account for promotions, weather, holidays, capacity constraints or structural changes. Treat the output as a planning scenario, not a promise of future performance.
            </div>
            """,
            unsafe_allow_html=True,
        )

    except Exception as bonus2_error:
        st.error(f"Unable to display Bonus 2 forecast results: {bonus2_error}")

# ------------------------------------------------------------
# BONUS 3 — ASK THE DATA
# ------------------------------------------------------------

st.divider()

st.markdown(
    '<div class="owl-section-kicker">BONUS 3 / Interactive data assistant</div>',
    unsafe_allow_html=True
)

st.subheader("Ask the Data")

st.caption(
    "Ask business questions about the cleaned Zippto dataset. "
    "Queries run in a read-only DuckDB environment with approved tables "
    "and a maximum result size of 500 rows."
)

ask_data_datasets = {
    "delivered_orders": full_orders,
    "customers": customers,
    "stores": stores,
    "assignments": assignments,
    "rider_costs": rider_costs,
}

with st.expander("Ask a question about the cleaned data", expanded=False):

    demo_questions = get_demo_questions()

    selected_demo = st.selectbox(
        "Choose a ready-made question",
        options=["Choose a demo question..."] + demo_questions,
        key="ask_data_demo_question"
    )

    custom_question = st.text_input(
        "Or enter your own question",
        placeholder="Example: Compare night order volume across cities",
        key="ask_data_custom_question"
    )

    use_ai = st.checkbox(
        "Use AI to generate SQL for custom questions",
        value=False,
        help=(
            "Requires OPENAI_API_KEY. Built-in demo questions "
            "work without an API key."
        ),
        key="ask_data_use_ai"
    )

    if st.button(
        "Run question",
        type="primary",
        key="ask_data_run_button"
    ):

        question = (
            custom_question.strip()
            if custom_question.strip()
            else (
                selected_demo
                if selected_demo != "Choose a demo question..."
                else ""
            )
        )

        if not question:
            st.warning("Please choose a demo question or enter your own.")

        elif (
            custom_question.strip()
            and not use_ai
            and custom_question.strip() not in demo_questions
        ):
            st.warning(
                "For custom questions, enable AI SQL generation. "
                "Otherwise, choose one of the built-in demo questions."
            )

        else:
            try:
                with st.spinner("Running your question..."):

                    ask_data_answer = answer_question(
                        question,
                        ask_data_datasets,
                        use_ai=use_ai
                    )

                    st.session_state["ask_data_last_answer"] = (
                        ask_data_answer
                    )

            except Exception as ask_data_error:
                st.error(
                    f"Unable to answer this question: {ask_data_error}"
                )


# Display the latest answer outside the expander so it remains
# visible after Streamlit reruns the application.

if "ask_data_last_answer" in st.session_state:

    ask_data_answer = st.session_state["ask_data_last_answer"]

    st.markdown("#### Answer")

    st.caption(
        f"Mode: {ask_data_answer['mode']} · "
        f"Rows returned: {ask_data_answer['row_count']:,}"
    )

    st.dataframe(
        ask_data_answer["result"],
        use_container_width=True,
        hide_index=True
    )

    st.markdown("#### Generated SQL")

    st.code(
        ask_data_answer["sql"],
        language="sql"
    )

    csv_data = ask_data_answer["result"].to_csv(index=False).encode("utf-8")

    st.download_button(
        "Download answer as CSV",
        data=csv_data,
        file_name="zippto_ask_the_data_result.csv",
        mime="text/csv",
        key="ask_data_download_csv"
    )


# ------------------------------------------------------------
# END BONUS 3 — ASK THE DATA
# ------------------------------------------------------------
# ORDER-LEVEL DRILL-DOWN
# ------------------------------------------------------------

st.divider()

st.markdown(
    '<div class="owl-section-kicker">08 / Operational detail</div>',
    unsafe_allow_html=True
)

st.subheader("Order-Level Drill-Down")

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
        filtered_orders[drilldown_columns].sort_values(
            "created_at_ist",
            ascending=False
        ),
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

st.markdown(
    '<div class="owl-footer">'
    'ZIPPTO NIGHT OWL ANALYTICS &nbsp;·&nbsp; ACCIOJOB AI OPEN 2026'
    '<br>'
    '<span style="color:#52677d;">'
    'Decision support built on validated, cleaned project data'
    '</span>'
    '</div>',
    unsafe_allow_html=True,
)
