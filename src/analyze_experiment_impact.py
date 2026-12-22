
"""
ZIPPTO NIGHT OWL — M4.3 POST-LAUNCH EXPERIMENT IMPACT

Compares free_delivery and control users after launch.

Methodology:
1. Include every assigned customer, including zero-order users.
2. Calculate conversion and order frequency per assigned customer.
3. Calculate primary AOV as total GMV / total delivered orders.
4. Use customer-level bootstrap and permutation testing for AOV.
5. Report mean customer AOV among purchasers as a secondary metric.
6. Calculate contribution margin using the full night store x calendar-night
   overhead grid, including zero-order store-nights.
7. Allocate total fixed overhead equally across all assigned customers.
8. Compare customer-level outcomes using Welch tests.
9. Adjust models for pre-launch conversion and customer city.
10. Apply Holm correction to the 16 weekly novelty tests.
"""

from pathlib import Path
import json

import numpy as np
import pandas as pd

from scipy import stats
from statsmodels.stats.proportion import proportions_ztest
from statsmodels.stats.multitest import multipletests
import statsmodels.formula.api as smf


# ------------------------------------------------------------
# 1. PROJECT PATHS AND BUSINESS CONSTANTS
# ------------------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

CLEAN_DIR = ROOT / "data" / "clean"
REPORT_DIR = ROOT / "reports" / "m4"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

LAUNCH_DATE = pd.Timestamp("2026-09-28")

GROSS_MARGIN = 0.22
PACKAGING_COST = 7.00
NIGHT_STORE_OVERHEAD = 2300.00

GROUP_ORDER = ["free_delivery", "control"]

RANDOM_SEED = 20261222
BOOTSTRAP_ITERATIONS = 5000
PERMUTATION_ITERATIONS = 5000


# ------------------------------------------------------------
# 2. HELPER FUNCTIONS
# ------------------------------------------------------------

def load_parquet(filename):
    """Load a cleaned Parquet file."""
    path = CLEAN_DIR / filename

    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")

    return pd.read_parquet(path)


def welch_comparison(free_values, control_values):
    """
    Compare independent customer-level samples using Welch's t-test.

    Returns the difference in means, 95% confidence interval and p-value.
    Difference direction is free_delivery minus control.
    """

    free_values = np.asarray(free_values, dtype=float)
    control_values = np.asarray(control_values, dtype=float)

    free_values = free_values[np.isfinite(free_values)]
    control_values = control_values[np.isfinite(control_values)]

    if len(free_values) < 2 or len(control_values) < 2:
        raise ValueError("Each group needs at least two observations.")

    test = stats.ttest_ind(
        free_values,
        control_values,
        equal_var=False
    )

    mean_difference = np.mean(free_values) - np.mean(control_values)

    variance_free = np.var(free_values, ddof=1)
    variance_control = np.var(control_values, ddof=1)

    component_free = variance_free / len(free_values)
    component_control = variance_control / len(control_values)

    standard_error = np.sqrt(component_free + component_control)

    degrees_freedom = (
        (component_free + component_control) ** 2
        /
        (
            component_free ** 2 / (len(free_values) - 1)
            +
            component_control ** 2 / (len(control_values) - 1)
        )
    )

    critical_value = stats.t.ppf(0.975, degrees_freedom)

    return {
        "free_mean": float(np.mean(free_values)),
        "control_mean": float(np.mean(control_values)),
        "difference": float(mean_difference),
        "ci_95_lower": float(
            mean_difference - critical_value * standard_error
        ),
        "ci_95_upper": float(
            mean_difference + critical_value * standard_error
        ),
        "p_value": float(test.pvalue),
        "free_sample_size": int(len(free_values)),
        "control_sample_size": int(len(control_values))
    }


def conversion_comparison(
    free_success,
    control_success,
    free_total,
    control_total
):
    """Compare two conversion rates using a two-proportion z-test."""

    p_free = free_success / free_total
    p_control = control_success / control_total

    difference = p_free - p_control

    standard_error = np.sqrt(
        p_free * (1 - p_free) / free_total
        +
        p_control * (1 - p_control) / control_total
    )

    z_statistic, p_value = proportions_ztest(
        count=[free_success, control_success],
        nobs=[free_total, control_total],
        alternative="two-sided"
    )

    return {
        "free_mean": float(p_free),
        "control_mean": float(p_control),
        "difference": float(difference),
        "ci_95_lower": float(difference - 1.96 * standard_error),
        "ci_95_upper": float(difference + 1.96 * standard_error),
        "p_value": float(p_value),
        "free_sample_size": int(free_total),
        "control_sample_size": int(control_total),
        "z_statistic": float(z_statistic)
    }


def ratio_aov_comparison(data):
    """
    Compare order-weighted AOV using customer-level resampling.

    AOV = total customer GMV / total customer delivered orders.

    Bootstrap resampling uses customers, not individual order rows,
    so repeated orders from one customer remain in the same cluster.

    A permutation test provides the two-sided p-value.
    """

    rng = np.random.default_rng(RANDOM_SEED)

    free = data[
        data["experiment_group"] == "free_delivery"
    ][["postlaunch_gmv", "postlaunch_order_count"]].to_numpy(
        dtype=float
    )

    control = data[
        data["experiment_group"] == "control"
    ][["postlaunch_gmv", "postlaunch_order_count"]].to_numpy(
        dtype=float
    )

    free_gmv = free[:, 0]
    free_orders = free[:, 1]

    control_gmv = control[:, 0]
    control_orders = control[:, 1]

    free_aov = free_gmv.sum() / free_orders.sum()
    control_aov = control_gmv.sum() / control_orders.sum()

    observed_difference = free_aov - control_aov

    bootstrap_differences = np.empty(BOOTSTRAP_ITERATIONS)

    # Resample customers independently within each experiment group.
    for iteration in range(BOOTSTRAP_ITERATIONS):

        free_indices = rng.integers(
            0, len(free), size=len(free)
        )

        control_indices = rng.integers(
            0, len(control), size=len(control)
        )

        sampled_free = free[free_indices]
        sampled_control = control[control_indices]

        sampled_free_aov = (
            sampled_free[:, 0].sum()
            / sampled_free[:, 1].sum()
        )

        sampled_control_aov = (
            sampled_control[:, 0].sum()
            / sampled_control[:, 1].sum()
        )

        bootstrap_differences[iteration] = (
            sampled_free_aov - sampled_control_aov
        )

    ci_lower, ci_upper = np.percentile(
        bootstrap_differences,
        [2.5, 97.5]
    )

    # Permute customer group labels while preserving group sizes.
    pooled = np.vstack([free, control])

    free_size = len(free)
    total_size = len(pooled)

    permutation_differences = np.empty(PERMUTATION_ITERATIONS)

    for iteration in range(PERMUTATION_ITERATIONS):

        shuffled_indices = rng.permutation(total_size)

        permuted_free = pooled[shuffled_indices[:free_size]]
        permuted_control = pooled[shuffled_indices[free_size:]]

        permuted_free_aov = (
            permuted_free[:, 0].sum()
            / permuted_free[:, 1].sum()
        )

        permuted_control_aov = (
            permuted_control[:, 0].sum()
            / permuted_control[:, 1].sum()
        )

        permutation_differences[iteration] = (
            permuted_free_aov - permuted_control_aov
        )

    extreme_count = np.sum(
        np.abs(permutation_differences)
        >= abs(observed_difference)
    )

    permutation_p_value = (
        extreme_count + 1
    ) / (
        PERMUTATION_ITERATIONS + 1
    )

    return {
        "metric": "Order-weighted AOV",
        "free_mean": float(free_aov),
        "control_mean": float(control_aov),
        "difference": float(observed_difference),
        "ci_95_lower": float(ci_lower),
        "ci_95_upper": float(ci_upper),
        "p_value": float(permutation_p_value),
        "free_sample_size": int(free_size),
        "control_sample_size": int(len(control)),
        "ci_method": "Customer-level percentile bootstrap",
        "p_value_method": "Customer-level permutation test",
        "bootstrap_iterations": BOOTSTRAP_ITERATIONS,
        "permutation_iterations": PERMUTATION_ITERATIONS
    }


def relative_lift(difference, control_mean):
    """Calculate relative lift when the control mean is positive."""

    if control_mean <= 0:
        return np.nan

    return (difference / control_mean) * 100


def add_result(results, metric, comparison):
    """Add a standardized treatment comparison to the results."""

    results.append({
        "metric": metric,
        **comparison,
        "relative_lift_pct": relative_lift(
            comparison["difference"],
            comparison["control_mean"]
        ),
        "significant_at_5pct": comparison["p_value"] < 0.05
    })


def adjusted_ols_result(data, outcome, metric_name):
    """Fit an OLS model with HC3 robust standard errors."""

    model = smf.ols(
        f"{outcome} ~ treatment + prelaunch_conversion + C(city)",
        data=data
    ).fit(cov_type="HC3")

    confidence_interval = model.conf_int().loc["treatment"]

    return {
        "metric": metric_name,
        "adjusted_treatment_effect": float(
            model.params["treatment"]
        ),
        "ci_95_lower": float(confidence_interval.iloc[0]),
        "ci_95_upper": float(confidence_interval.iloc[1]),
        "p_value": float(model.pvalues["treatment"]),
        "significant_at_5pct": bool(
            model.pvalues["treatment"] < 0.05
        ),
        "model": "OLS with HC3 robust standard errors"
    }


# ------------------------------------------------------------
# 3. LOAD CLEANED DATA
# ------------------------------------------------------------

print("=" * 75)
print("ZIPPTO NIGHT OWL — M4.3 POST-LAUNCH EXPERIMENT IMPACT")
print("=" * 75)

assignments = load_parquet("experiment_assignment_clean.parquet")
customers = load_parquet("customers_clean.parquet")
delivered_orders = load_parquet("delivered_orders.parquet")
all_clean_orders = load_parquet("orders_clean.parquet")
stores = load_parquet("stores_clean.parquet")
rider_costs = load_parquet("cost_rider_by_hour.parquet")

print("\nLoaded cleaned data successfully.")

required_assignment_columns = {
    "customer_id", "experiment_group"
}

required_customer_columns = {
    "customer_id", "city"
}

required_order_columns = {
    "order_id", "customer_id", "store_id",
    "gmv", "discount", "delivery_fee",
    "hour", "order_date"
}

assert required_assignment_columns.issubset(assignments.columns)
assert required_customer_columns.issubset(customers.columns)
assert required_order_columns.issubset(delivered_orders.columns)

assert {"store_id", "night_enabled"}.issubset(stores.columns)

assert {"hour", "rider_cost_per_order"}.issubset(
    rider_costs.columns
)

assert assignments["customer_id"].is_unique
assert customers["customer_id"].is_unique

assert set(assignments["experiment_group"].dropna().unique()) == set(
    GROUP_ORDER
)


# ------------------------------------------------------------
# 4. BUILD THE ASSIGNED-CUSTOMER POPULATION
# ------------------------------------------------------------

analysis = assignments.merge(
    customers[["customer_id", "city"]],
    on="customer_id",
    how="left",
    validate="one_to_one"
)

if analysis["city"].isna().any():
    raise ValueError("Some assigned customers have no matching city.")

analysis["treatment"] = (
    analysis["experiment_group"] == "free_delivery"
).astype(int)

group_sizes = analysis["experiment_group"].value_counts()

if set(group_sizes.index) != set(GROUP_ORDER):
    raise ValueError("Unexpected experiment group values.")

print("\n1. ASSIGNED-CUSTOMER POPULATION")
print("-" * 65)
print(f"Total assigned customers: {len(analysis):,}")
print(f"Free-delivery customers: {group_sizes['free_delivery']:,}")
print(f"Control customers:       {group_sizes['control']:,}")


# ------------------------------------------------------------
# 5. PRE-LAUNCH CUSTOMER BASELINE
# ------------------------------------------------------------

delivered_orders["order_date"] = pd.to_datetime(
    delivered_orders["order_date"]
).dt.normalize()

prelaunch_orders = delivered_orders[
    delivered_orders["order_date"] < LAUNCH_DATE
].copy()

prelaunch_counts = (
    prelaunch_orders.groupby("customer_id")
    .size()
    .rename("prelaunch_order_count")
)

analysis = analysis.merge(
    prelaunch_counts,
    on="customer_id",
    how="left",
    validate="one_to_one"
)

analysis["prelaunch_order_count"] = (
    analysis["prelaunch_order_count"].fillna(0).astype(int)
)

analysis["prelaunch_conversion"] = (
    analysis["prelaunch_order_count"] > 0
).astype(int)


# ------------------------------------------------------------
# 6. POST-LAUNCH DELIVERED ORDERS
# ------------------------------------------------------------

post_orders = delivered_orders[
    delivered_orders["order_date"] >= LAUNCH_DATE
].copy()

assigned_customer_ids = set(analysis["customer_id"])

unassigned_order_count = (
    ~post_orders["customer_id"].isin(assigned_customer_ids)
).sum()

if unassigned_order_count != 0:
    raise ValueError(
        f"Found {unassigned_order_count:,} post-launch orders "
        "without an experiment assignment."
    )

post_orders["hour"] = post_orders["hour"].astype(int)

postlaunch_order_count = len(post_orders)

print("\n2. POST-LAUNCH DELIVERED ORDERS")
print("-" * 65)
print(f"Post-launch delivered orders: {postlaunch_order_count:,}")
print(f"Unassigned post-launch orders: {unassigned_order_count:,}")


# ------------------------------------------------------------
# 7. ORDER-LEVEL VARIABLE CONTRIBUTION MARGIN
# ------------------------------------------------------------

post_orders = post_orders.merge(
    rider_costs[["hour", "rider_cost_per_order"]],
    on="hour",
    how="left",
    validate="many_to_one"
)

if post_orders["rider_cost_per_order"].isna().any():
    raise ValueError("Some orders have no matching rider cost.")

numeric_columns = [
    "gmv", "discount", "delivery_fee", "rider_cost_per_order"
]

for column in numeric_columns:
    post_orders[column] = pd.to_numeric(
        post_orders[column],
        errors="raise"
    )

post_orders["net_revenue"] = (
    GROSS_MARGIN * (post_orders["gmv"] - post_orders["discount"])
    + post_orders["delivery_fee"]
)

post_orders["packaging_cost"] = PACKAGING_COST

post_orders["variable_contribution_margin"] = (
    post_orders["net_revenue"]
    - post_orders["rider_cost_per_order"]
    - post_orders["packaging_cost"]
)


# ------------------------------------------------------------
# 8. FULL NIGHT STORE x CALENDAR NIGHT OVERHEAD GRID
# ------------------------------------------------------------

all_clean_orders["order_date"] = pd.to_datetime(
    all_clean_orders["order_date"]
).dt.normalize()

last_calendar_date = all_clean_orders["order_date"].max()

if pd.isna(last_calendar_date) or last_calendar_date < LAUNCH_DATE:
    raise ValueError("Could not establish the post-launch calendar range.")

night_enabled_stores = stores[
    stores["night_enabled"].astype(bool)
]["store_id"].dropna().unique()

calendar_nights = pd.date_range(
    start=LAUNCH_DATE,
    end=last_calendar_date,
    freq="D"
)

store_night_grid = pd.MultiIndex.from_product(
    [night_enabled_stores, calendar_nights],
    names=["store_id", "night_date"]
).to_frame(index=False)

post_orders["order_date"] = pd.to_datetime(
    post_orders["order_date"]
).dt.normalize()

night_orders = post_orders[
    post_orders["hour"].between(0, 3)
].copy()

night_orders_by_store = (
    night_orders.groupby(["store_id", "order_date"])
    .size()
    .rename("night_order_count")
    .reset_index()
    .rename(columns={"order_date": "night_date"})
)

store_night_grid = store_night_grid.merge(
    night_orders_by_store,
    on=["store_id", "night_date"],
    how="left",
    validate="one_to_one"
)

store_night_grid["night_order_count"] = (
    store_night_grid["night_order_count"].fillna(0).astype(int)
)

store_night_grid["night_store_overhead"] = NIGHT_STORE_OVERHEAD

total_night_overhead = store_night_grid[
    "night_store_overhead"
].sum()

zero_order_store_nights = (
    store_night_grid["night_order_count"] == 0
).sum()

overhead_per_assigned_user = (
    total_night_overhead / len(analysis)
)

print("\n3. NIGHT STORE OVERHEAD ALLOCATION")
print("-" * 65)
print(f"Night-enabled stores: {len(night_enabled_stores):,}")
print(f"Calendar nights: {len(calendar_nights):,}")
print(f"Store-night grid rows: {len(store_night_grid):,}")
print(f"Zero-order store-nights: {zero_order_store_nights:,}")
print(f"Total night overhead: Rs. {total_night_overhead:,.2f}")
print(
    "Overhead per assigned customer: "
    f"Rs. {overhead_per_assigned_user:,.4f}"
)


# ------------------------------------------------------------
# 9. CUSTOMER-LEVEL POST-LAUNCH OUTCOMES
# ------------------------------------------------------------

customer_orders = (
    post_orders.groupby("customer_id")
    .agg(
        postlaunch_order_count=("order_id", "count"),
        postlaunch_gmv=("gmv", "sum"),
        variable_contribution_margin=(
            "variable_contribution_margin", "sum"
        )
    )
)

analysis = analysis.merge(
    customer_orders,
    on="customer_id",
    how="left",
    validate="one_to_one"
)

analysis["postlaunch_order_count"] = (
    analysis["postlaunch_order_count"].fillna(0).astype(int)
)

analysis["postlaunch_gmv"] = (
    analysis["postlaunch_gmv"].fillna(0.0)
)

analysis["variable_contribution_margin"] = (
    analysis["variable_contribution_margin"].fillna(0.0)
)

analysis["post_conversion"] = (
    analysis["postlaunch_order_count"] > 0
).astype(int)

analysis["orders_per_user"] = (
    analysis["postlaunch_order_count"]
)

analysis["customer_aov"] = np.where(
    analysis["postlaunch_order_count"] > 0,
    (
        analysis["postlaunch_gmv"]
        / analysis["postlaunch_order_count"]
    ),
    np.nan
)

# Allocate total fixed overhead once across the assigned population.
analysis["cm_per_assigned_user"] = (
    analysis["variable_contribution_margin"]
    - overhead_per_assigned_user
)


# ------------------------------------------------------------
# 10. GROUP-LEVEL DESCRIPTIVE METRICS
# ------------------------------------------------------------

group_summary = (
    analysis.groupby("experiment_group")
    .agg(
        assigned_users=("customer_id", "count"),
        converted_users=("post_conversion", "sum"),
        total_delivered_orders=("postlaunch_order_count", "sum"),
        total_gmv=("postlaunch_gmv", "sum"),
        total_variable_cm=("variable_contribution_margin", "sum"),
        total_cm_after_overhead=("cm_per_assigned_user", "sum")
    )
    .reindex(GROUP_ORDER)
)

group_summary["conversion_rate"] = (
    group_summary["converted_users"]
    / group_summary["assigned_users"]
)

group_summary["orders_per_assigned_user"] = (
    group_summary["total_delivered_orders"]
    / group_summary["assigned_users"]
)

group_summary["order_weighted_aov"] = (
    group_summary["total_gmv"]
    / group_summary["total_delivered_orders"]
)

group_summary["cm_per_assigned_user"] = (
    group_summary["total_cm_after_overhead"]
    / group_summary["assigned_users"]
)

purchaser_aov = (
    analysis[analysis["post_conversion"] == 1]
    .groupby("experiment_group")["customer_aov"]
    .mean()
    .reindex(GROUP_ORDER)
)

group_summary["mean_customer_aov_among_purchasers"] = (
    purchaser_aov
)

group_summary.to_csv(
    REPORT_DIR / "m4_group_summary.csv",
    index=True
)


# ------------------------------------------------------------
# 11. UNADJUSTED TREATMENT EFFECTS
# ------------------------------------------------------------

results = []

free_users = analysis[
    analysis["experiment_group"] == "free_delivery"
]

control_users = analysis[
    analysis["experiment_group"] == "control"
]

# Conversion: all assigned customers are included.
conversion_result = conversion_comparison(
    int(free_users["post_conversion"].sum()),
    int(control_users["post_conversion"].sum()),
    len(free_users),
    len(control_users)
)

add_result(
    results,
    "Conversion rate",
    conversion_result
)

# Order frequency: all assigned customers, including zero-order users.
frequency_result = welch_comparison(
    free_users["orders_per_user"],
    control_users["orders_per_user"]
)

add_result(
    results,
    "Orders per assigned customer",
    frequency_result
)

# Primary AOV: order-weighted ratio with customer-level inference.
aov_result = ratio_aov_comparison(analysis)

add_result(
    results,
    "Order-weighted AOV",
    aov_result
)

# Secondary AOV: mean customer AOV among purchasers only.
customer_aov_result = welch_comparison(
    free_users["customer_aov"],
    control_users["customer_aov"]
)

add_result(
    results,
    "Mean customer AOV among purchasers (conditional)",
    customer_aov_result
)

# Contribution margin per assigned customer.
cm_result = welch_comparison(
    free_users["cm_per_assigned_user"],
    control_users["cm_per_assigned_user"]
)

add_result(
    results,
    "Contribution margin per assigned customer",
    cm_result
)

unadjusted_results = pd.DataFrame(results)

unadjusted_results.to_csv(
    REPORT_DIR / "m4_experiment_effects.csv",
    index=False
)


# ------------------------------------------------------------
# 12. BASELINE-ADJUSTED TREATMENT EFFECTS
# ------------------------------------------------------------

adjusted_results = []

# Logistic regression for conversion.
conversion_model = smf.logit(
    "post_conversion ~ treatment + prelaunch_conversion + C(city)",
    data=analysis
).fit(
    disp=False,
    cov_type="HC1"
)

marginal_effects = conversion_model.get_margeff(
    at="overall",
    method="dydx",
    dummy=True
).summary_frame()

if "treatment" not in marginal_effects.index:
    raise ValueError(
        "Could not locate treatment effect in adjusted conversion model."
    )

conversion_marginal_effect = marginal_effects.loc["treatment"]

adjusted_results.append({
    "metric": "Conversion rate",
    "adjusted_treatment_effect": float(
        conversion_marginal_effect["dy/dx"]
    ),
    "ci_95_lower": float(
        conversion_marginal_effect["Conf. Int. Low"]
    ),
    "ci_95_upper": float(
        conversion_marginal_effect["Cont. Int. Hi."]
    ),
    "p_value": float(
        conversion_marginal_effect["Pr(>|z|)"]
    ),
    "significant_at_5pct": bool(
        conversion_marginal_effect["Pr(>|z|)"] < 0.05
    ),
    "model": "Logistic regression average marginal effect"
})

# Order frequency.
adjusted_results.append(
    adjusted_ols_result(
        analysis,
        "orders_per_user",
        "Orders per assigned customer"
    )
)

# Secondary AOV adjustment among purchasers only.
# This is conditional on post-launch purchase and is not a
# clean all-assigned-customer causal estimate.
purchaser_analysis = analysis[
    analysis["post_conversion"] == 1
].copy()

adjusted_results.append(
    adjusted_ols_result(
        purchaser_analysis,
        "customer_aov",
        "Mean customer AOV among purchasers (conditional)"
    )
)

# Contribution margin.
adjusted_results.append(
    adjusted_ols_result(
        analysis,
        "cm_per_assigned_user",
        "Contribution margin per assigned customer"
    )
)

adjusted_results = pd.DataFrame(adjusted_results)

adjusted_results.to_csv(
    REPORT_DIR / "m4_adjusted_effects.csv",
    index=False
)


# ------------------------------------------------------------
# 13. NOVELTY EFFECT — LAUNCH WEEKS 1 TO 8
# ------------------------------------------------------------

post_orders["launch_week"] = (
    (
        post_orders["order_date"] - LAUNCH_DATE
    ).dt.days // 7
) + 1

novelty_orders = post_orders[
    post_orders["launch_week"].between(1, 8)
].copy()

weekly_order_counts = (
    novelty_orders.groupby(["customer_id", "launch_week"])
    .size()
    .unstack(fill_value=0)
)

weekly_order_counts = weekly_order_counts.reindex(
    index=analysis["customer_id"],
    columns=range(1, 9),
    fill_value=0
)

weekly_order_counts.index.name = "customer_id"

weekly_analysis = analysis[
    ["customer_id", "experiment_group"]
].set_index("customer_id").join(
    weekly_order_counts,
    how="left",
    validate="one_to_one"
)

weekly_analysis = weekly_analysis.fillna(0)

novelty_rows = []

for week in range(1, 9):

    free_week = weekly_analysis.loc[
        weekly_analysis["experiment_group"] == "free_delivery",
        week
    ]

    control_week = weekly_analysis.loc[
        weekly_analysis["experiment_group"] == "control",
        week
    ]

    # Weekly order frequency per assigned customer.
    frequency_week_result = welch_comparison(
        free_week,
        control_week
    )

    novelty_rows.append({
        "launch_week": week,
        "metric": "Orders per assigned customer",
        **frequency_week_result,
        "relative_lift_pct": relative_lift(
            frequency_week_result["difference"],
            frequency_week_result["control_mean"]
        )
    })

    # Weekly conversion: at least one delivered order that week.
    free_week_converted = int((free_week > 0).sum())
    control_week_converted = int((control_week > 0).sum())

    weekly_conversion_result = conversion_comparison(
        free_week_converted,
        control_week_converted,
        len(free_week),
        len(control_week)
    )

    novelty_rows.append({
        "launch_week": week,
        "metric": "Weekly conversion rate",
        **weekly_conversion_result,
        "relative_lift_pct": relative_lift(
            weekly_conversion_result["difference"],
            weekly_conversion_result["control_mean"]
        )
    })

novelty_results = pd.DataFrame(novelty_rows)

# Correct the complete family of 16 weekly tests using Holm's method.
reject, adjusted_p_values, _, _ = multipletests(
    novelty_results["p_value"],
    alpha=0.05,
    method="holm"
)

novelty_results["p_value_holm"] = adjusted_p_values
novelty_results["significant_at_5pct"] = reject

novelty_results.to_csv(
    REPORT_DIR / "m4_novelty_weeks_1_to_8.csv",
    index=False
)


# ------------------------------------------------------------
# 14. SAVE MACHINE-READABLE SUMMARY
# ------------------------------------------------------------

summary = {
    "launch_date": LAUNCH_DATE.strftime("%Y-%m-%d"),
    "assigned_customers": int(len(analysis)),
    "free_delivery_customers": int(group_sizes["free_delivery"]),
    "control_customers": int(group_sizes["control"]),
    "postlaunch_delivered_orders": int(postlaunch_order_count),
    "night_enabled_stores": int(len(night_enabled_stores)),
    "calendar_nights": int(len(calendar_nights)),
    "store_night_grid_rows": int(len(store_night_grid)),
    "zero_order_store_nights": int(zero_order_store_nights),
    "total_night_overhead": float(total_night_overhead),
    "overhead_per_assigned_user": float(overhead_per_assigned_user),
    "aov_primary_definition": (
        "Total delivered GMV divided by total delivered orders "
        "within each group."
    ),
    "aov_primary_inference": (
        "Customer-level percentile bootstrap confidence interval "
        "and customer-level permutation-test p-value."
    ),
    "aov_secondary_definition": (
        "Mean customer-level AOV among post-launch purchasers only."
    ),
    "overhead_allocation_method": (
        "Total fixed night-store overhead from the complete "
        "night-enabled store x calendar-night grid is allocated "
        "equally across all assigned customers."
    ),
    "bootstrap_iterations": BOOTSTRAP_ITERATIONS,
    "permutation_iterations": PERMUTATION_ITERATIONS,
    "random_seed": RANDOM_SEED,
    "novelty_multiple_testing_correction": (
        "Holm correction across 16 weekly comparisons."
    ),
    "analysis_notes": [
        "Unadjusted comparisons use customer-level observations.",
        "Adjusted models control for pre-launch conversion and city.",
        "Purchaser-only AOV is conditional and may be affected by selection.",
        "The fixed overhead allocation is common to all assigned customers.",
        "Weekly p-values are reported both before and after Holm correction.",
        "The adjusted models are sensitivity analyses, not proof of "
        "complete removal of confounding."
    ]
}

with open(
    REPORT_DIR / "m4_experiment_summary.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(summary, file, indent=4)


# ------------------------------------------------------------
# 15. PRINT RESULTS
# ------------------------------------------------------------

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 25)

print("\n" + "=" * 75)
print("4. GROUP-LEVEL POST-LAUNCH METRICS")
print("=" * 75)

print(
    group_summary[
        [
            "assigned_users",
            "converted_users",
            "conversion_rate",
            "total_delivered_orders",
            "orders_per_assigned_user",
            "order_weighted_aov",
            "mean_customer_aov_among_purchasers",
            "cm_per_assigned_user"
        ]
    ].to_string()
)

print("\n" + "=" * 75)
print("5. UNADJUSTED TREATMENT EFFECTS")
print("=" * 75)

print(
    unadjusted_results[
        [
            "metric",
            "free_mean",
            "control_mean",
            "difference",
            "ci_95_lower",
            "ci_95_upper",
            "p_value",
            "relative_lift_pct",
            "significant_at_5pct"
        ]
    ].to_string(index=False)
)

print("\nAOV inference settings:")
print(f"Bootstrap iterations: {BOOTSTRAP_ITERATIONS:,}")
print(f"Permutation iterations: {PERMUTATION_ITERATIONS:,}")
print(f"Random seed: {RANDOM_SEED}")

print("\n" + "=" * 75)
print("6. BASELINE-ADJUSTED TREATMENT EFFECTS")
print("=" * 75)

print(adjusted_results.to_string(index=False))

print("\n" + "=" * 75)
print("7. NOVELTY EFFECT — WEEKS 1 TO 8")
print("=" * 75)

print(
    novelty_results[
        [
            "launch_week",
            "metric",
            "difference",
            "ci_95_lower",
            "ci_95_upper",
            "p_value",
            "p_value_holm",
            "significant_at_5pct"
        ]
    ].to_string(index=False)
)

print("\n" + "=" * 75)
print("M4.3 POST-LAUNCH EXPERIMENT ANALYSIS COMPLETED")
print("=" * 75)

print("\nSaved reports:")
print(" - reports/m4/m4_group_summary.csv")
print(" - reports/m4/m4_experiment_effects.csv")
print(" - reports/m4/m4_adjusted_effects.csv")
print(" - reports/m4/m4_novelty_weeks_1_to_8.csv")
print(" - reports/m4/m4_experiment_summary.json")
