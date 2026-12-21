
"""
Zippto Night Owl - Data Cleaning Pipeline

Reads the original files from data/raw/ and writes cleaned datasets
and audit reports to data/clean/ and reports/audit/.

The raw files are never modified.
"""

from pathlib import Path
import json

import pandas as pd


# ---------------------------------------------------------
# 1. PROJECT PATHS AND BUSINESS DEFINITIONS
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
AUDIT_DIR = PROJECT_ROOT / "reports" / "audit"

LAUNCH_DATE = pd.Timestamp("2026-09-28 00:00:00")

CITY_MAPPING = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}

# Prefer the app representation when the same logical order
# exists in both app and legacy_pos.
SOURCE_PRIORITY = {
    "app": 0,
    "legacy_pos": 1,
}


# ---------------------------------------------------------
# 2. HELPER FUNCTIONS
# ---------------------------------------------------------

def standardize_city(series):
    """Convert known city variations into four standard names."""

    normalized = series.astype("string").str.strip().str.lower()
    standardized = normalized.map(CITY_MAPPING)

    unknown_cities = normalized[
        normalized.notna() & standardized.isna()
    ].unique()

    if len(unknown_cities) > 0:
        raise ValueError(
            f"Unknown city values found: {list(unknown_cities)}"
        )

    return standardized


def make_city_audit(table_name, dataframe):
    """Create a before-and-after city count for one source table."""

    audit = pd.DataFrame({
        "raw_city": dataframe["city"].fillna("<NULL>").astype(str)
    })

    audit["standardized_city"] = standardize_city(
        dataframe["city"]
    ).fillna("<NULL>")

    result = (
        audit.groupby(
            ["raw_city", "standardized_city"],
            dropna=False
        )
        .size()
        .reset_index(name="row_count")
    )

    result.insert(0, "source_table", table_name)

    return result


def add_status_snapshot(stage_name, dataframe):
    """Record row and unique-ID counts for each order status."""

    result = (
        dataframe.groupby("status")
        .agg(
            row_count=("order_id", "size"),
            unique_order_ids=("order_id", "nunique")
        )
        .reset_index()
    )

    result.insert(0, "stage", stage_name)

    return result


def save_parquet(dataframe, filename):
    """Save a dataframe as a Parquet file."""

    output_path = CLEAN_DIR / filename
    dataframe.to_parquet(output_path, index=False)

    print(f"Saved: {output_path.name} ({len(dataframe):,} rows)")


# ---------------------------------------------------------
# 3. CREATE OUTPUT DIRECTORIES
# ---------------------------------------------------------

CLEAN_DIR.mkdir(parents=True, exist_ok=True)
AUDIT_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 65)
print("ZIPPPTO NIGHT OWL - DATA CLEANING PIPELINE")
print("=" * 65)


# ---------------------------------------------------------
# 4. READ ALL SOURCE FILES
# ---------------------------------------------------------

print("\nReading raw files...")

orders_raw = pd.read_csv(RAW_DIR / "orders.csv")
customers = pd.read_csv(RAW_DIR / "customers.csv")
stores = pd.read_csv(RAW_DIR / "stores.csv")
riders = pd.read_csv(RAW_DIR / "riders.csv")
experiment = pd.read_csv(
    RAW_DIR / "experiment_assignment.csv"
)
rider_costs = pd.read_csv(
    RAW_DIR / "cost_rider_by_hour.csv"
)

with open(RAW_DIR / "cost_sheet.json", "r", encoding="utf-8") as file:
    cost_sheet = json.load(file)

print(f"Raw order rows: {len(orders_raw):,}")


# ---------------------------------------------------------
# 5. CITY STANDARDIZATION AUDIT
# ---------------------------------------------------------

print("\nAuditing city names...")

city_audits = []

city_sources = {
    "orders": orders_raw,
    "customers": customers,
    "stores": stores,
    "riders": riders,
}

for table_name, dataframe in city_sources.items():
    city_audits.append(
        make_city_audit(table_name, dataframe)
    )

city_audit = pd.concat(city_audits, ignore_index=True)

city_audit.to_csv(
    AUDIT_DIR / "city_standardization_audit.csv",
    index=False
)

print("City standardization audit saved.")


# ---------------------------------------------------------
# 6. REMOVE EXACT DUPLICATE ROWS
# ---------------------------------------------------------

print("\nRemoving exact duplicate rows...")

raw_row_count = len(orders_raw)

orders = orders_raw.drop_duplicates().copy()

exact_duplicates_removed = raw_row_count - len(orders)

print(f"Raw rows: {raw_row_count:,}")
print(f"Exact duplicate rows removed: {exact_duplicates_removed:,}")
print(f"Rows after exact deduplication: {len(orders):,}")


# ---------------------------------------------------------
# 7. NORMALIZE TIMESTAMPS TO IST
# ---------------------------------------------------------

print("\nNormalizing timestamps to IST...")

unknown_sources = set(orders["source_system"].dropna()) - set(
    SOURCE_PRIORITY
)

if unknown_sources:
    raise ValueError(
        f"Unknown source systems: {unknown_sources}"
    )

orders["created_at_ist"] = pd.NaT

app_mask = orders["source_system"] == "app"
legacy_mask = orders["source_system"] == "legacy_pos"

# App timestamps are already in IST.
orders.loc[app_mask, "created_at_ist"] = pd.to_datetime(
    orders.loc[app_mask, "created_at"],
    errors="coerce"
)

# Legacy POS timestamps are UTC and must be converted to IST.
legacy_utc = pd.to_datetime(
    orders.loc[legacy_mask, "created_at"],
    errors="coerce",
    utc=True
)

orders.loc[legacy_mask, "created_at_ist"] = (
    legacy_utc.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
)

invalid_timestamps = orders["created_at_ist"].isna().sum()

if invalid_timestamps > 0:
    raise ValueError(
        f"{invalid_timestamps} timestamps could not be normalized."
    )

utc_stamped_raw_rows = (
    orders_raw["created_at"]
    .astype("string")
    .str.endswith("Z", na=False)
    .sum()
)

print(f"App rows: {app_mask.sum():,}")
print(f"Legacy POS rows: {legacy_mask.sum():,}")
print(f"Invalid normalized timestamps: {invalid_timestamps:,}")


# ---------------------------------------------------------
# 8. STANDARDIZE ORDER CITY VALUES
# ---------------------------------------------------------

print("\nStandardizing order city names...")

orders["city_raw"] = orders["city"]

orders["city"] = standardize_city(orders["city"])

print(
    "Standardized cities:",
    sorted(orders["city"].dropna().unique().tolist())
)


# ---------------------------------------------------------
# 9. VERIFY REPEATED ORDER IDS BEFORE DEDUPLICATION
# ---------------------------------------------------------

print("\nVerifying repeated order IDs...")

business_fields = [
    "customer_id",
    "store_id",
    "rider_id",
    "city",
    "created_at_ist",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test",
]

repeated_mask = orders["order_id"].duplicated(keep=False)

repeated_orders = orders.loc[repeated_mask].copy()

if not repeated_orders.empty:

    variation_counts = (
        repeated_orders.groupby("order_id")[business_fields]
        .nunique(dropna=False)
    )

    conflicting_ids = variation_counts[
        variation_counts.max(axis=1) > 1
    ]

    if not conflicting_ids.empty:
        conflicting_ids.to_csv(
            AUDIT_DIR / "unresolved_order_id_conflicts.csv"
        )

        raise ValueError(
            f"{len(conflicting_ids)} order IDs have conflicting "
            "business fields. Review unresolved_order_id_conflicts.csv."
        )

print(
    f"Repeated order IDs verified: "
    f"{repeated_orders['order_id'].nunique():,}"
)
print("No conflicting business fields found.")


# ---------------------------------------------------------
# 10. DEDUPLICATE LOGICAL ORDERS
# ---------------------------------------------------------

print("\nDeduplicating logical orders...")

orders["source_priority"] = (
    orders["source_system"].map(SOURCE_PRIORITY)
)

orders = orders.sort_values(
    ["order_id", "source_priority"],
    kind="mergesort"
)

orders_unique = orders.drop_duplicates(
    subset=["order_id"],
    keep="first"
).copy()

logical_duplicate_rows_removed = (
    len(orders) - len(orders_unique)
)

orders_unique = orders_unique.drop(
    columns=["source_priority"]
)

if orders_unique["order_id"].duplicated().any():
    raise ValueError("Duplicate order IDs remain after cleaning.")

print(
    f"Logical duplicate representations removed: "
    f"{logical_duplicate_rows_removed:,}"
)
print(f"Unique logical orders: {len(orders_unique):,}")


# ---------------------------------------------------------
# 11. DERIVE TIME-BASED COLUMNS
# ---------------------------------------------------------

print("\nCreating time-based columns...")

orders_unique["order_date"] = (
    orders_unique["created_at_ist"].dt.normalize()
)

orders_unique["hour"] = (
    orders_unique["created_at_ist"].dt.hour
)

orders_unique["is_night"] = (
    orders_unique["hour"].isin([0, 1, 2, 3])
)

orders_unique["is_post_launch"] = (
    orders_unique["created_at_ist"] >= LAUNCH_DATE
)


# ---------------------------------------------------------
# 12. EXCLUDE TEST / QA ORDERS
# ---------------------------------------------------------

print("\nExcluding test and QA orders...")

test_orders = orders_unique[
    orders_unique["is_test"] == True
].copy()

orders_clean = orders_unique[
    orders_unique["is_test"] == False
].copy()

test_orders_excluded = len(test_orders)

print(f"Unique test/QA orders excluded: {test_orders_excluded:,}")
print(f"Non-test orders retained: {len(orders_clean):,}")


# ---------------------------------------------------------
# 13. CREATE DELIVERED, REFUND AND CANCELLED DATASETS
# ---------------------------------------------------------

print("\nSeparating order statuses...")

delivered_orders = orders_clean[
    orders_clean["status"] == "DELIVERED"
].copy()

refunds_clean = orders_clean[
    orders_clean["status"] == "REFUNDED"
].copy()

cancelled_orders = orders_clean[
    orders_clean["status"] == "CANCELLED"
].copy()

# Link every refund ID to its original delivered order.
refunds_clean["parent_order_id"] = (
    refunds_clean["order_id"]
    .str.replace(r"-R$", "", regex=True)
)

delivered_order_ids = set(
    delivered_orders["order_id"]
)

refunds_clean["parent_order_found"] = (
    refunds_clean["parent_order_id"].isin(
        delivered_order_ids
    )
)

unmatched_refunds = refunds_clean[
    ~refunds_clean["parent_order_found"]
]

if len(unmatched_refunds) > 0:
    unmatched_refunds.to_csv(
        AUDIT_DIR / "unmatched_clean_refunds.csv",
        index=False
    )

    raise ValueError(
        f"{len(unmatched_refunds)} refunds have no delivered parent."
    )

if (refunds_clean["gmv"] >= 0).any():
    raise ValueError(
        "Some refund records do not have negative GMV."
    )

print(f"Delivered orders: {len(delivered_orders):,}")
print(f"Unique refund events: {len(refunds_clean):,}")
print(f"Cancelled orders: {len(cancelled_orders):,}")
print(
    f"Refunds successfully linked: "
    f"{refunds_clean['parent_order_found'].sum():,}"
)


# ---------------------------------------------------------
# 14. CLEAN DIMENSION AND EXPERIMENT TABLES
# ---------------------------------------------------------

print("\nCleaning dimension and experiment tables...")

customers["city"] = standardize_city(customers["city"])
stores["city"] = standardize_city(stores["city"])
riders["city"] = standardize_city(riders["city"])

dimension_tables = {
    "customers": (customers, "customer_id"),
    "stores": (stores, "store_id"),
    "riders": (riders, "rider_id"),
    "experiment assignments": (experiment, "customer_id"),
}

for table_name, (dataframe, key_column) in dimension_tables.items():

    if dataframe[key_column].duplicated().any():
        raise ValueError(
            f"Duplicate {key_column} values in {table_name}."
        )

experiment["assigned_at"] = pd.to_datetime(
    experiment["assigned_at"],
    errors="coerce"
)

if experiment["assigned_at"].isna().any():
    raise ValueError("Invalid experiment assignment dates.")

# Verify that every non-test order has matching dimension records.
if not orders_clean["customer_id"].isin(
    customers["customer_id"]
).all():
    raise ValueError("Some cleaned orders have unknown customers.")

if not orders_clean["store_id"].isin(
    stores["store_id"]
).all():
    raise ValueError("Some cleaned orders have unknown stores.")

if not orders_clean["rider_id"].isin(
    riders["rider_id"]
).all():
    raise ValueError("Some cleaned orders have unknown riders.")


# ---------------------------------------------------------
# 15. SAVE CLEANED DATASETS
# ---------------------------------------------------------

print("\nSaving cleaned datasets...")

save_parquet(orders_clean, "orders_clean.parquet")
save_parquet(delivered_orders, "delivered_orders.parquet")
save_parquet(refunds_clean, "refunds_clean.parquet")
save_parquet(cancelled_orders, "cancelled_orders.parquet")

save_parquet(customers, "customers_clean.parquet")
save_parquet(stores, "stores_clean.parquet")
save_parquet(riders, "riders_clean.parquet")
save_parquet(experiment, "experiment_assignment_clean.parquet")
save_parquet(rider_costs, "cost_rider_by_hour.parquet")


# ---------------------------------------------------------
# 16. CREATE BEFORE-AND-AFTER RECONCILIATION
# ---------------------------------------------------------

print("\nCreating reconciliation reports...")

status_reports = [
    add_status_snapshot("raw", orders_raw),
    add_status_snapshot("after_exact_dedup", orders),
    add_status_snapshot("after_logical_dedup", orders_unique),
    add_status_snapshot("after_test_exclusion", orders_clean),
]

status_reconciliation = pd.concat(
    status_reports,
    ignore_index=True
)

status_reconciliation.to_csv(
    AUDIT_DIR / "status_reconciliation.csv",
    index=False
)

reconciliation = [
    ("raw_order_rows", raw_row_count),
    ("exact_duplicate_rows_removed", exact_duplicates_removed),
    ("rows_after_exact_dedup", len(orders)),
    ("logical_duplicate_rows_removed", logical_duplicate_rows_removed),
    ("unique_logical_orders_before_test_filter", len(orders_unique)),
    ("unique_test_orders_excluded", test_orders_excluded),
    ("clean_non_test_order_rows", len(orders_clean)),
    ("delivered_orders", len(delivered_orders)),
    ("unique_refund_events", len(refunds_clean)),
    ("cancelled_orders", len(cancelled_orders)),
    ("refunds_linked_to_delivered_parent", len(refunds_clean)),
    ("unmatched_refunds", len(unmatched_refunds)),
    ("raw_utc_timestamp_rows", int(utc_stamped_raw_rows)),
    ("invalid_normalized_timestamps", int(invalid_timestamps)),
]

reconciliation_df = pd.DataFrame(
    reconciliation,
    columns=["metric", "value"]
)

reconciliation_df.to_csv(
    AUDIT_DIR / "data_quality_reconciliation.csv",
    index=False
)


# ---------------------------------------------------------
# 17. SAVE CLEANING SUMMARY
# ---------------------------------------------------------

summary = {
    "raw_order_rows": int(raw_row_count),
    "exact_duplicate_rows_removed": int(exact_duplicates_removed),
    "logical_duplicate_rows_removed": int(
        logical_duplicate_rows_removed
    ),
    "unique_logical_orders": int(len(orders_unique)),
    "test_orders_excluded": int(test_orders_excluded),
    "clean_non_test_orders": int(len(orders_clean)),
    "delivered_orders": int(len(delivered_orders)),
    "unique_refund_events": int(len(refunds_clean)),
    "cancelled_orders": int(len(cancelled_orders)),
    "refunds_linked": int(len(refunds_clean)),
    "unmatched_refunds": int(len(unmatched_refunds)),
    "raw_utc_timestamp_rows": int(utc_stamped_raw_rows),
    "invalid_timestamps": int(invalid_timestamps),
    "launch_date_ist": str(LAUNCH_DATE),
    "cost_sheet": cost_sheet,
}

with open(
    AUDIT_DIR / "cleaning_summary.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(summary, file, indent=4, default=str)


# ---------------------------------------------------------
# 18. FINAL VALIDATION
# ---------------------------------------------------------

assert orders_clean["order_id"].is_unique
assert delivered_orders["order_id"].is_unique
assert refunds_clean["order_id"].is_unique
assert len(unmatched_refunds) == 0
assert not orders_clean["is_test"].any()

print("\n" + "=" * 65)
print("DATA CLEANING COMPLETED SUCCESSFULLY")
print("=" * 65)

print(f"Clean orders: {len(orders_clean):,}")
print(f"Delivered orders: {len(delivered_orders):,}")
print(f"Unique refunds: {len(refunds_clean):,}")
print(f"Cancelled orders: {len(cancelled_orders):,}")
print(f"Test orders excluded: {test_orders_excluded:,}")

print("\nAudit reports saved in:")
print(AUDIT_DIR)

print("\nCleaned datasets saved in:")
print(CLEAN_DIR)

print("\nOriginal raw files were not modified.")
