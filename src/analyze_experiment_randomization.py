
from pathlib import Path

import pandas as pd
from scipy.stats import chisquare, chi2_contingency, ttest_ind


# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
OUTPUT_DIR = PROJECT_ROOT / "reports" / "m4"

LAUNCH_DATE = pd.Timestamp("2026-09-28")
ALPHA = 0.05


# ---------------------------------------------------------
# LOAD DATA
# ---------------------------------------------------------

assignments = pd.read_parquet(
    CLEAN_DIR / "experiment_assignment_clean.parquet"
)

customers = pd.read_parquet(
    CLEAN_DIR / "customers_clean.parquet"
)

orders = pd.read_parquet(
    CLEAN_DIR / "delivered_orders.parquet"
)

orders["order_date"] = pd.to_datetime(
    orders["order_date"]
)

# Only orders before the experiment launch are used
prelaunch_orders = orders[
    orders["order_date"] < LAUNCH_DATE
].copy()


# ---------------------------------------------------------
# HELPER: RECORD TEST RESULTS
# ---------------------------------------------------------

results = []


def add_result(
    test_name,
    metric,
    group_1_value,
    group_2_value,
    statistic,
    p_value,
    interpretation
):
    results.append({
        "test_name": test_name,
        "metric": metric,
        "free_delivery_value": group_1_value,
        "control_value": group_2_value,
        "test_statistic": statistic,
        "p_value": p_value,
        "alpha": ALPHA,
        "significant_at_5pct": p_value < ALPHA,
        "interpretation": interpretation
    })


# ---------------------------------------------------------
# 1. SAMPLE RATIO MISMATCH (SRM)
# ---------------------------------------------------------

print("=" * 75)
print("ZIPPTO NIGHT OWL — M4.2 RANDOMIZATION ANALYSIS")
print("=" * 75)

group_counts = (
    assignments["experiment_group"]
    .value_counts()
)

free_count = int(group_counts.get("free_delivery", 0))
control_count = int(group_counts.get("control", 0))

total_assigned = free_count + control_count

expected_counts = [
    total_assigned / 2,
    total_assigned / 2
]

observed_counts = [
    free_count,
    control_count
]

srm_stat, srm_p = chisquare(
    f_obs=observed_counts,
    f_exp=expected_counts
)

srm_interpretation = (
    "No statistically significant sample ratio mismatch detected."
    if srm_p >= ALPHA
    else
    "Statistically significant sample ratio mismatch detected."
)

add_result(
    "SRM chi-square",
    "50:50 assignment",
    free_count,
    control_count,
    srm_stat,
    srm_p,
    srm_interpretation
)

print("\n1. SAMPLE RATIO MISMATCH")
print("-" * 55)
print("Free-delivery users:", free_count)
print("Control users:", control_count)
print("Expected users per group:", total_assigned / 2)
print("Chi-square statistic:", round(srm_stat, 6))
print("P-value:", f"{srm_p:.8f}")
print("Result:", srm_interpretation)


# ---------------------------------------------------------
# 2. CUSTOMER-LEVEL PRE-LAUNCH ORDER METRICS
# ---------------------------------------------------------

prelaunch_customer_metrics = (
    prelaunch_orders
    .groupby("customer_id")
    .agg(
        prelaunch_order_count=("order_id", "count"),
        prelaunch_total_gmv=("gmv", "sum"),
        prelaunch_aov=("gmv", "mean")
    )
    .reset_index()
)

baseline = assignments.merge(
    customers[["customer_id", "city"]],
    on="customer_id",
    how="left",
    validate="one_to_one"
)

baseline = baseline.merge(
    prelaunch_customer_metrics,
    on="customer_id",
    how="left",
    validate="one_to_one"
)

baseline["prelaunch_order_count"] = (
    baseline["prelaunch_order_count"].fillna(0)
)

baseline["prelaunch_total_gmv"] = (
    baseline["prelaunch_total_gmv"].fillna(0)
)

baseline["prelaunch_conversion"] = (
    baseline["prelaunch_order_count"] > 0
).astype(int)


free = baseline[
    baseline["experiment_group"] == "free_delivery"
].copy()

control = baseline[
    baseline["experiment_group"] == "control"
].copy()


# ---------------------------------------------------------
# 3. PRE-LAUNCH CONVERSION BALANCE
# ---------------------------------------------------------

conversion_table = pd.crosstab(
    baseline["experiment_group"],
    baseline["prelaunch_conversion"]
).reindex(
    index=["free_delivery", "control"],
    columns=[0, 1],
    fill_value=0
)

conversion_stat, conversion_p, _, _ = chi2_contingency(
    conversion_table,
    correction=False
)

free_conversion = free["prelaunch_conversion"].mean()
control_conversion = control["prelaunch_conversion"].mean()

conversion_interpretation = (
    "No statistically significant pre-launch conversion imbalance."
    if conversion_p >= ALPHA
    else
    "Statistically significant pre-launch conversion imbalance."
)

add_result(
    "Chi-square test",
    "Pre-launch customer conversion rate",
    free_conversion,
    control_conversion,
    conversion_stat,
    conversion_p,
    conversion_interpretation
)


# ---------------------------------------------------------
# 4. PRE-LAUNCH ORDER FREQUENCY BALANCE
# ---------------------------------------------------------

frequency_stat, frequency_p = ttest_ind(
    free["prelaunch_order_count"],
    control["prelaunch_order_count"],
    equal_var=False
)

free_frequency = free["prelaunch_order_count"].mean()
control_frequency = control["prelaunch_order_count"].mean()

frequency_interpretation = (
    "No statistically significant pre-launch order-frequency imbalance."
    if frequency_p >= ALPHA
    else
    "Statistically significant pre-launch order-frequency imbalance."
)

add_result(
    "Welch t-test",
    "Pre-launch orders per assigned customer",
    free_frequency,
    control_frequency,
    frequency_stat,
    frequency_p,
    frequency_interpretation
)


# ---------------------------------------------------------
# 5. PRE-LAUNCH AOV BALANCE
# ---------------------------------------------------------

free_purchasers = free.loc[
    free["prelaunch_order_count"] > 0,
    "prelaunch_aov"
].dropna()

control_purchasers = control.loc[
    control["prelaunch_order_count"] > 0,
    "prelaunch_aov"
].dropna()

aov_stat, aov_p = ttest_ind(
    free_purchasers,
    control_purchasers,
    equal_var=False
)

free_aov = free_purchasers.mean()
control_aov = control_purchasers.mean()

aov_interpretation = (
    "No statistically significant pre-launch AOV imbalance."
    if aov_p >= ALPHA
    else
    "Statistically significant pre-launch AOV imbalance."
)

add_result(
    "Welch t-test",
    "Pre-launch AOV among purchasing customers",
    free_aov,
    control_aov,
    aov_stat,
    aov_p,
    aov_interpretation
)


# ---------------------------------------------------------
# 6. CUSTOMER CITY DISTRIBUTION BALANCE
# ---------------------------------------------------------

city_table = pd.crosstab(
    baseline["city"],
    baseline["experiment_group"]
).reindex(
    columns=["free_delivery", "control"],
    fill_value=0
)

city_stat, city_p, _, _ = chi2_contingency(
    city_table
)

city_interpretation = (
    "No statistically significant city-distribution imbalance."
    if city_p >= ALPHA
    else
    "Statistically significant city-distribution imbalance."
)

add_result(
    "Chi-square test",
    "Customer city distribution",
    "See city contingency table",
    "See city contingency table",
    city_stat,
    city_p,
    city_interpretation
)


# ---------------------------------------------------------
# 7. PRINT BASELINE METRICS
# ---------------------------------------------------------

print("\n2. PRE-LAUNCH CUSTOMER BALANCE")
print("-" * 55)

print("\nPre-launch conversion rate:")
print(f"Free delivery: {free_conversion:.4%}")
print(f"Control:       {control_conversion:.4%}")
print(f"P-value:       {conversion_p:.8f}")

print("\nPre-launch orders per assigned customer:")
print(f"Free delivery: {free_frequency:.6f}")
print(f"Control:       {control_frequency:.6f}")
print(f"P-value:       {frequency_p:.8f}")

print("\nPre-launch AOV among purchasing customers:")
print(f"Free delivery: Rs. {free_aov:.2f}")
print(f"Control:       Rs. {control_aov:.2f}")
print(f"P-value:       {aov_p:.8f}")

print("\nCustomer city distribution:")
print(city_table.to_string())
print(f"Chi-square statistic: {city_stat:.6f}")
print(f"P-value: {city_p:.8f}")


# ---------------------------------------------------------
# 8. SAVE RESULTS
# ---------------------------------------------------------

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

results_df = pd.DataFrame(results)

output_file = OUTPUT_DIR / "m4_randomization_balance.csv"

results_df.to_csv(output_file, index=False)


# ---------------------------------------------------------
# FINAL SUMMARY
# ---------------------------------------------------------

print("\n" + "=" * 75)
print("M4.2 RANDOMIZATION ANALYSIS COMPLETED")
print("=" * 75)

print("\nStatistical test summary:")
print(
    results_df[
        ["test_name", "metric", "p_value", "significant_at_5pct"]
    ].to_string(index=False)
)

print("\nSaved:", output_file.relative_to(PROJECT_ROOT))
print("\nInterpretation uses a 5% significance level.")
