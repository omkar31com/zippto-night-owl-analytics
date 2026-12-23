
"""
Bonus 1: Daytime Halo vs. Cannibalization
=========================================

Primary analysis:
    Intention-to-treat (ITT) comparison of randomized free_delivery
    vs control assignment on post-launch daytime outcomes.

Secondary analysis:
    Descriptive comparison of customers who adopted night delivery
    vs customers who did not.

Important:
    Night adoption is not randomized. The adopter comparison is
    descriptive and must not be interpreted as causal.

Daytime definition: 04:00–23:59 IST
Night definition:   00:00–03:59 IST

Daytime contribution margin excludes night-store fixed overhead,
because that overhead is specifically attributable to night operations.
"""

from pathlib import Path
import json
import warnings

import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.formula.api as smf


# ------------------------------------------------------------
# 1. Paths and configuration
# ------------------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data" / "clean"
OUTPUT_DIR = ROOT / "reports" / "bonus1"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

ORDERS_FILE = DATA_DIR / "delivered_orders.parquet"
ASSIGNMENT_FILE = DATA_DIR / "experiment_assignment_clean.parquet"
CUSTOMERS_FILE = DATA_DIR / "customers_clean.parquet"

LAUNCH_DATE = pd.Timestamp("2026-09-28")

# Exact rider cost schedule from the project cost sheet.
RIDER_COST_BY_HOUR = {
    0: 58.0, 1: 58.0, 2: 58.0, 3: 58.0,
    4: 42.0, 5: 42.0,
    6: 34.0, 7: 34.0, 8: 34.0, 9: 34.0,
    10: 34.0, 11: 34.0, 12: 34.0, 13: 34.0,
    14: 34.0, 15: 34.0, 16: 34.0, 17: 34.0,
    18: 34.0, 19: 34.0, 20: 34.0, 21: 34.0,
    22: 42.0, 23: 42.0,
}

PACKAGING_COST_PER_ORDER = 7.0
GROSS_MARGIN_RATE = 0.22


# ------------------------------------------------------------
# 2. Helper functions
# ------------------------------------------------------------

def print_section(title):
    print("\n" + "=" * 88)
    print(title)
    print("=" * 88)


def welch_difference(control, treatment):
    """
    Difference = treatment mean - control mean.
    Returns an unadjusted Welch confidence interval and p-value.
    """
    control = pd.Series(control).dropna().astype(float)
    treatment = pd.Series(treatment).dropna().astype(float)

    difference = treatment.mean() - control.mean()

    if len(control) < 2 or len(treatment) < 2:
        return {
            "difference": difference,
            "ci_95_lower": np.nan,
            "ci_95_upper": np.nan,
            "p_value": np.nan,
        }

    variance_control = control.var(ddof=1) / len(control)
    variance_treatment = treatment.var(ddof=1) / len(treatment)

    standard_error = np.sqrt(variance_control + variance_treatment)

    if standard_error == 0:
        return {
            "difference": difference,
            "ci_95_lower": difference,
            "ci_95_upper": difference,
            "p_value": 1.0,
        }

    degrees_of_freedom = (
        (variance_control + variance_treatment) ** 2
        /
        (
            variance_control ** 2 / (len(control) - 1)
            + variance_treatment ** 2 / (len(treatment) - 1)
        )
    )

    critical_value = stats.t.ppf(0.975, degrees_of_freedom)
    margin = critical_value * standard_error

    test = stats.ttest_ind(
        treatment,
        control,
        equal_var=False,
        nan_policy="omit",
    )

    return {
        "difference": difference,
        "ci_95_lower": difference - margin,
        "ci_95_upper": difference + margin,
        "p_value": test.pvalue,
    }


def safe_divide(numerator, denominator):
    if denominator == 0:
        return np.nan
    return numerator / denominator


def load_inputs():
    required_files = [
        ORDERS_FILE,
        ASSIGNMENT_FILE,
        CUSTOMERS_FILE,
    ]

    for path in required_files:
        if not path.exists():
            raise FileNotFoundError(f"Required file not found: {path}")

    orders = pd.read_parquet(ORDERS_FILE)
    assignments = pd.read_parquet(ASSIGNMENT_FILE)
    customers = pd.read_parquet(CUSTOMERS_FILE)

    return orders, assignments, customers


# ------------------------------------------------------------
# 3. Load and validate data
# ------------------------------------------------------------

def main():
    warnings.filterwarnings("ignore", category=FutureWarning)

    print_section("BONUS 1 — DAYTIME HALO VS. CANNIBALIZATION")

    orders, assignments, customers = load_inputs()

    print("Loaded rows:")
    print(f"Delivered orders: {len(orders):,}")
    print(f"Experiment assignments: {len(assignments):,}")
    print(f"Customers: {len(customers):,}")

    required_order_columns = {
        "order_id", "customer_id", "city", "hour",
        "gmv", "discount", "delivery_fee",
        "is_post_launch", "is_night", "status",
    }

    missing = required_order_columns - set(orders.columns)
    if missing:
        raise ValueError(f"Missing order columns: {sorted(missing)}")

    if assignments["customer_id"].duplicated().any():
        raise ValueError("Duplicate customer IDs found in experiment assignments.")

    if customers["customer_id"].duplicated().any():
        raise ValueError("Duplicate customer IDs found in customer data.")

    valid_groups = {"control", "free_delivery"}
    actual_groups = set(assignments["experiment_group"].dropna().unique())

    if not actual_groups.issubset(valid_groups):
        raise ValueError(f"Unexpected experiment groups: {actual_groups}")

    if assignments["experiment_group"].isna().any():
        raise ValueError("Missing experiment group assignments.")

    # Ensure we only analyze delivered orders.
    orders = orders.loc[orders["status"].eq("DELIVERED")].copy()

    # Use the already normalized IST hour from the validated cleaning pipeline.
    orders["hour"] = orders["hour"].astype(int)

    # Strict daytime definition: 04:00–23:59 IST.
    orders["is_daytime"] = orders["hour"].between(4, 23)

    # Night definition: 00:00–03:59 IST.
    orders["is_night"] = orders["hour"].between(0, 3)

    # Rebuild the margin components at order level.
    orders["net_revenue"] = (
        GROSS_MARGIN_RATE
        * (orders["gmv"] - orders["discount"])
        + orders["delivery_fee"]
    )

    orders["rider_cost"] = orders["hour"].map(RIDER_COST_BY_HOUR)

    if orders["rider_cost"].isna().any():
        raise ValueError("Some orders have hours outside the 0–23 cost schedule.")

    orders["packaging_cost"] = PACKAGING_COST_PER_ORDER

    orders["order_contribution_margin"] = (
        orders["net_revenue"]
        - orders["rider_cost"]
        - orders["packaging_cost"]
    )

    # No night-store fixed overhead is charged to daytime orders.
    # That fixed cost is specific to night-enabled store-nights.

    orders["order_date"] = pd.to_datetime(orders["order_date"])

    orders["period"] = np.where(
        orders["order_date"] >= LAUNCH_DATE,
        "post",
        "pre",
    )

    # Keep the actual pre-launch and post-launch windows in the dataset.
    # Retain every valid dated order, including the final pre-launch day.
    orders = orders.loc[orders["order_date"].notna()].copy()

    print("\nOrder validation:")
    print(f"Delivered orders analyzed: {len(orders):,}")
    print(f"Pre-launch delivered orders: {(orders['period'] == 'pre').sum():,}")
    print(f"Post-launch delivered orders: {(orders['period'] == 'post').sum():,}")
    print(f"Daytime orders: {orders['is_daytime'].sum():,}")
    print(f"Night orders: {orders['is_night'].sum():,}")

    # --------------------------------------------------------
    # 4. Build customer-level outcomes
    # --------------------------------------------------------

    assigned = assignments[
        ["customer_id", "experiment_group"]
    ].merge(
        customers[["customer_id", "city"]],
        on="customer_id",
        how="left",
        validate="one_to_one",
    )

    if assigned["city"].isna().any():
        missing_city_count = assigned["city"].isna().sum()
        raise ValueError(
            f"{missing_city_count} assigned customers have no city."
        )

    # Restrict outcomes to assigned customers.
    orders = orders.merge(
        assigned[["customer_id"]],
        on="customer_id",
        how="inner",
        validate="many_to_one",
    )

    def customer_period_metrics(period, daytime_only=True):
        subset = orders.loc[orders["period"].eq(period)].copy()

        if daytime_only:
            subset = subset.loc[subset["is_daytime"]].copy()

        metrics = (
            subset.groupby("customer_id")
            .agg(
                daytime_orders=("order_id", "nunique"),
                daytime_cm=("order_contribution_margin", "sum"),
            )
            .reset_index()
        )

        return metrics

    pre_metrics = customer_period_metrics("pre", daytime_only=True)
    post_metrics = customer_period_metrics("post", daytime_only=True)

    # Night-adoption flag is based on at least one post-launch night order.
    post_night_orders = orders.loc[
        orders["period"].eq("post") & orders["is_night"]
    ]

    night_adopters = set(post_night_orders["customer_id"].unique())

    customer_data = assigned.copy()

    customer_data = customer_data.merge(
        pre_metrics.rename(
            columns={
                "daytime_orders": "pre_day_orders",
                "daytime_cm": "pre_day_cm",
            }
        ),
        on="customer_id",
        how="left",
        validate="one_to_one",
    )

    customer_data = customer_data.merge(
        post_metrics.rename(
            columns={
                "daytime_orders": "post_day_orders",
                "daytime_cm": "post_day_cm",
            }
        ),
        on="customer_id",
        how="left",
        validate="one_to_one",
    )

    metric_columns = [
        "pre_day_orders",
        "pre_day_cm",
        "post_day_orders",
        "post_day_cm",
    ]

    customer_data[metric_columns] = (
        customer_data[metric_columns].fillna(0.0)
    )

    customer_data["treatment"] = (
        customer_data["experiment_group"].eq("free_delivery").astype(int)
    )

    customer_data["night_adopter"] = (
        customer_data["customer_id"].isin(night_adopters)
    )

    customer_data["post_day_orders_change"] = (
        customer_data["post_day_orders"]
        - customer_data["pre_day_orders"]
    )

    customer_data["post_day_cm_change"] = (
        customer_data["post_day_cm"]
        - customer_data["pre_day_cm"]
    )

    print_section("CUSTOMER-LEVEL COHORT")

    print(f"Assigned customers: {len(customer_data):,}")
    print(f"Control customers: {(customer_data['treatment'] == 0).sum():,}")
    print(f"Free-delivery customers: {(customer_data['treatment'] == 1).sum():,}")
    print(f"Post-launch night adopters: {customer_data['night_adopter'].sum():,}")
    print(
        "Post-launch non-adopters: "
        f"{(~customer_data['night_adopter']).sum():,}"
    )

    # --------------------------------------------------------
    # 5. Primary analysis: randomized ITT comparison
    # --------------------------------------------------------

    print_section("PRIMARY ANALYSIS — RANDOMIZED ITT")

    primary_outcomes = [
        {
            "name": "Daytime orders per assigned customer",
            "outcome": "post_day_orders",
            "baseline": "pre_day_orders",
        },
        {
            "name": "Daytime contribution margin per assigned customer",
            "outcome": "post_day_cm",
            "baseline": "pre_day_cm",
        },
    ]

    itt_results = []

    control = customer_data.loc[customer_data["treatment"].eq(0)]
    treatment = customer_data.loc[customer_data["treatment"].eq(1)]

    for item in primary_outcomes:
        outcome = item["outcome"]
        baseline = item["baseline"]

        raw = welch_difference(
            control[outcome],
            treatment[outcome],
        )

        # Baseline-adjusted OLS with city fixed effects and HC3 robust SE.
        model = smf.ols(
            f"{outcome} ~ treatment + {baseline} + C(city)",
            data=customer_data,
        ).fit(cov_type="HC3")

        adjusted_ci = model.conf_int().loc["treatment"]

        result = {
            "metric": item["name"],
            "control_mean": control[outcome].mean(),
            "free_delivery_mean": treatment[outcome].mean(),
            "unadjusted_difference": raw["difference"],
            "unadjusted_ci_95_lower": raw["ci_95_lower"],
            "unadjusted_ci_95_upper": raw["ci_95_upper"],
            "unadjusted_p_value": raw["p_value"],
            "adjusted_difference": model.params["treatment"],
            "adjusted_ci_95_lower": adjusted_ci.iloc[0],
            "adjusted_ci_95_upper": adjusted_ci.iloc[1],
            "adjusted_p_value": model.pvalues["treatment"],
            "control_n": len(control),
            "free_delivery_n": len(treatment),
            "adjustment": f"Pre-launch {baseline} + city fixed effects; HC3 SE",
        }

        itt_results.append(result)

        print(f"\n{item['name']}")
        print(f"  Control mean:       {result['control_mean']:.4f}")
        print(f"  Free-delivery mean: {result['free_delivery_mean']:.4f}")
        print(
            f"  Unadjusted effect:  {result['unadjusted_difference']:.4f}"
            f" | 95% CI [{result['unadjusted_ci_95_lower']:.4f}, "
            f"{result['unadjusted_ci_95_upper']:.4f}]"
            f" | p={result['unadjusted_p_value']:.6f}"
        )
        print(
            f"  Adjusted effect:    {result['adjusted_difference']:.4f}"
            f" | 95% CI [{result['adjusted_ci_95_lower']:.4f}, "
            f"{result['adjusted_ci_95_upper']:.4f}]"
            f" | p={result['adjusted_p_value']:.6f}"
        )

    itt_df = pd.DataFrame(itt_results)
    itt_df.to_csv(OUTPUT_DIR / "daytime_itt_results.csv", index=False)

    # --------------------------------------------------------
    # 6. Baseline balance for daytime outcomes
    # --------------------------------------------------------

    print_section("PRE-LAUNCH DAYTIME BASELINE BALANCE")

    baseline_results = []

    for metric, label in [
        ("pre_day_orders", "Pre-launch daytime orders per assigned customer"),
        ("pre_day_cm", "Pre-launch daytime CM per assigned customer"),
    ]:
        raw = welch_difference(
            control[metric],
            treatment[metric],
        )

        baseline_results.append({
            "metric": label,
            "control_mean": control[metric].mean(),
            "free_delivery_mean": treatment[metric].mean(),
            **raw,
            "control_n": len(control),
            "free_delivery_n": len(treatment),
        })

    baseline_df = pd.DataFrame(baseline_results)
    baseline_df.to_csv(
        OUTPUT_DIR / "daytime_baseline_balance.csv",
        index=False,
    )

    print(baseline_df.to_string(index=False))

    # --------------------------------------------------------
    # 7. Secondary analysis: night adopters vs non-adopters
    # --------------------------------------------------------

    print_section("SECONDARY ANALYSIS — NIGHT ADOPTERS VS NON-ADOPTERS")

    adopter_summary = (
        customer_data.groupby("night_adopter")
        .agg(
            assigned_customers=("customer_id", "nunique"),
            mean_pre_day_orders=("pre_day_orders", "mean"),
            mean_post_day_orders=("post_day_orders", "mean"),
            mean_day_order_change=("post_day_orders_change", "mean"),
            mean_pre_day_cm=("pre_day_cm", "mean"),
            mean_post_day_cm=("post_day_cm", "mean"),
            mean_day_cm_change=("post_day_cm_change", "mean"),
        )
        .reset_index()
    )

    adopter_summary["cohort"] = adopter_summary["night_adopter"].map({
        True: "Night adopters",
        False: "Night non-adopters",
    })

    adopter_summary = adopter_summary.drop(columns=["night_adopter"])

    adopter_summary = adopter_summary[
        [
            "cohort",
            "assigned_customers",
            "mean_pre_day_orders",
            "mean_post_day_orders",
            "mean_day_order_change",
            "mean_pre_day_cm",
            "mean_post_day_cm",
            "mean_day_cm_change",
        ]
    ]

    adopter_summary.to_csv(
        OUTPUT_DIR / "night_adopter_descriptive.csv",
        index=False,
    )

    print(adopter_summary.to_string(index=False))

    # --------------------------------------------------------
    # 8. Descriptive daytime share by adopter cohort
    # --------------------------------------------------------

    post_orders = orders.loc[orders["period"].eq("post")].copy()

    post_customer_totals = (
        post_orders.groupby("customer_id")
        .agg(
            total_orders=("order_id", "nunique"),
            daytime_orders=("is_daytime", "sum"),
            night_orders=("is_night", "sum"),
        )
        .reset_index()
    )

    post_customer_totals = customer_data[
        ["customer_id", "night_adopter"]
    ].merge(
        post_customer_totals,
        on="customer_id",
        how="left",
        validate="one_to_one",
    )

    for col in ["total_orders", "daytime_orders", "night_orders"]:
        post_customer_totals[col] = post_customer_totals[col].fillna(0)

    post_customer_totals["daytime_order_share"] = np.where(
        post_customer_totals["total_orders"] > 0,
        post_customer_totals["daytime_orders"]
        / post_customer_totals["total_orders"],
        np.nan,
    )

    share_summary = (
        post_customer_totals.groupby("night_adopter")
        .agg(
            customers=("customer_id", "nunique"),
            mean_daytime_order_share=("daytime_order_share", "mean"),
            mean_daytime_orders=("daytime_orders", "mean"),
            mean_night_orders=("night_orders", "mean"),
            mean_total_orders=("total_orders", "mean"),
        )
        .reset_index()
    )

    share_summary["cohort"] = share_summary["night_adopter"].map({
        True: "Night adopters",
        False: "Night non-adopters",
    })

    share_summary = share_summary.drop(columns=["night_adopter"])

    share_summary.to_csv(
        OUTPUT_DIR / "daytime_share_by_adoption.csv",
        index=False,
    )

    print_section("POST-LAUNCH DAYTIME SHARE BY ADOPTION")
    print(share_summary.to_string(index=False))

    # --------------------------------------------------------
    # 9. Summary and interpretation guardrails
    # --------------------------------------------------------

    summary = {
        "analysis": "Daytime Halo vs Cannibalization",
        "launch_date": str(LAUNCH_DATE.date()),
        "daytime_definition": "04:00–23:59 IST",
        "night_definition": "00:00–03:59 IST",
        "assigned_customers": int(len(customer_data)),
        "night_adopters": int(customer_data["night_adopter"].sum()),
        "night_non_adopters": int((~customer_data["night_adopter"]).sum()),
        "primary_analysis": (
            "Randomized intention-to-treat comparison of assignment groups."
        ),
        "secondary_analysis": (
            "Descriptive comparison of night adopters and non-adopters; "
            "not causal because night adoption is self-selected."
        ),
        "daytime_cm_definition": (
            "Net revenue minus rider cost and ₹7 packaging per order. "
            "Night-store fixed overhead is excluded from daytime orders."
        ),
        "files_created": [
            "daytime_itt_results.csv",
            "daytime_baseline_balance.csv",
            "night_adopter_descriptive.csv",
            "daytime_share_by_adoption.csv",
            "summary.json",
        ],
    }

    with open(OUTPUT_DIR / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print_section("OUTPUT FILES")

    for path in sorted(OUTPUT_DIR.iterdir()):
        if path.is_file():
            print(f"{path.name:38s} {path.stat().st_size:>10,} bytes")

    print_section("INTERPRETATION REMINDERS")
    print("1. Use randomized ITT results as the primary evidence.")
    print("2. The adopter vs non-adopter comparison is descriptive, not causal.")
    print("3. Daytime CM excludes night-store fixed overhead.")
    print("4. Do not call an effect a halo or cannibalization unless its")
    print("   direction and uncertainty support that interpretation.")
    print("\nAnalysis completed successfully.")


if __name__ == "__main__":
    main()
