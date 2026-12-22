
from pathlib import Path

import pandas as pd


# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"

LAUNCH_DATE = pd.Timestamp("2026-09-28")


# ---------------------------------------------------------
# LOAD CLEANED DATA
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


# ---------------------------------------------------------
# BASIC DATASET INFORMATION
# ---------------------------------------------------------

print("=" * 75)
print("ZIPPTO NIGHT OWL — M4 EXPERIMENT DATA INSPECTION")
print("=" * 75)

datasets = {
    "Experiment assignments": assignments,
    "Customers": customers,
    "Delivered orders": orders,
}

for name, df in datasets.items():
    print(f"\n{name}")
    print("-" * 50)
    print("Rows:", len(df))
    print("Columns:", list(df.columns))


# ---------------------------------------------------------
# EXPERIMENT ASSIGNMENT VALIDATION
# ---------------------------------------------------------

print("\n" + "=" * 75)
print("1. EXPERIMENT ASSIGNMENT VALIDATION")
print("=" * 75)

print("\nExperiment group counts:")

print(
    assignments["experiment_group"]
    .value_counts(dropna=False)
    .to_string()
)

print("\nAssignment checks:")

print("Total assignment rows:", len(assignments))
print(
    "Unique assigned customers:",
    assignments["customer_id"].nunique()
)
print(
    "Duplicate customer assignments:",
    assignments["customer_id"].duplicated().sum()
)
print(
    "Missing customer IDs:",
    assignments["customer_id"].isna().sum()
)
print(
    "Missing experiment groups:",
    assignments["experiment_group"].isna().sum()
)

print("\nAssignment group percentages:")

group_summary = (
    assignments["experiment_group"]
    .value_counts(normalize=True)
    .mul(100)
    .round(3)
)

print(group_summary.to_string())


# ---------------------------------------------------------
# ASSIGNMENT DATE VALIDATION
# ---------------------------------------------------------

print("\n" + "=" * 75)
print("2. ASSIGNMENT DATE VALIDATION")
print("=" * 75)

assignments["assigned_at"] = pd.to_datetime(
    assignments["assigned_at"],
    errors="coerce"
)

print("Earliest assignment:", assignments["assigned_at"].min())
print("Latest assignment:", assignments["assigned_at"].max())
print(
    "Invalid assignment timestamps:",
    assignments["assigned_at"].isna().sum()
)


# ---------------------------------------------------------
# CUSTOMER JOIN VALIDATION
# ---------------------------------------------------------

print("\n" + "=" * 75)
print("3. CUSTOMER JOIN VALIDATION")
print("=" * 75)

print("Customer rows:", len(customers))
print("Unique customer IDs:", customers["customer_id"].nunique())

assignment_customer_check = assignments[
    ["customer_id", "experiment_group"]
].merge(
    customers[["customer_id"]],
    on="customer_id",
    how="left",
    indicator=True
)

print(
    "Assigned customers found in customer table:",
    (assignment_customer_check["_merge"] == "both").sum()
)

print(
    "Assigned customers missing from customer table:",
    (assignment_customer_check["_merge"] == "left_only").sum()
)


# ---------------------------------------------------------
# DELIVERED ORDER DATE COVERAGE
# ---------------------------------------------------------

print("\n" + "=" * 75)
print("4. DELIVERED ORDER DATE COVERAGE")
print("=" * 75)

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"],
    errors="coerce"
)

orders["order_date"] = pd.to_datetime(
    orders["order_date"],
    errors="coerce"
)

print("Total cleaned delivered orders:", len(orders))
print("Earliest order date:", orders["order_date"].min())
print("Latest order date:", orders["order_date"].max())

prelaunch_orders = orders[
    orders["order_date"] < LAUNCH_DATE
]

postlaunch_orders = orders[
    orders["order_date"] >= LAUNCH_DATE
]

print("\nPre-launch delivered orders:", len(prelaunch_orders))
print("Post-launch delivered orders:", len(postlaunch_orders))

print(
    "Unique pre-launch customers:",
    prelaunch_orders["customer_id"].nunique()
)

print(
    "Unique post-launch customers:",
    postlaunch_orders["customer_id"].nunique()
)


# ---------------------------------------------------------
# EXPERIMENT GROUP ORDER JOIN
# ---------------------------------------------------------

print("\n" + "=" * 75)
print("5. ORDER JOIN WITH EXPERIMENT GROUPS")
print("=" * 75)

order_group_check = postlaunch_orders.merge(
    assignments[["customer_id", "experiment_group"]],
    on="customer_id",
    how="left",
    indicator=True
)

print("Post-launch delivered orders:", len(order_group_check))

print(
    "Orders belonging to assigned customers:",
    (order_group_check["_merge"] == "both").sum()
)

print(
    "Orders without an experiment assignment:",
    (order_group_check["_merge"] == "left_only").sum()
)

print("\nPost-launch orders by experiment group:")

print(
    order_group_check[
        order_group_check["_merge"] == "both"
    ]["experiment_group"]
    .value_counts(dropna=False)
    .to_string()
)


# ---------------------------------------------------------
# FINAL SUMMARY
# ---------------------------------------------------------

print("\n" + "=" * 75)
print("M4.1 DATA INSPECTION COMPLETED")
print("=" * 75)

print("No experiment metrics have been calculated yet.")
print("This script only validates source data and joins.")
