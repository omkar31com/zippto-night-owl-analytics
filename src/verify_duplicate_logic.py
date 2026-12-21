
from pathlib import Path

import pandas as pd


# ---------------------------------------------------------
# 1. PROJECT PATHS
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

ORDERS_FILE = PROJECT_ROOT / "data" / "raw" / "orders.csv"

AUDIT_DIR = PROJECT_ROOT / "reports" / "audit"
AUDIT_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------
# 2. LOAD RAW ORDERS
# ---------------------------------------------------------

print("Loading orders.csv...", flush=True)

orders = pd.read_csv(ORDERS_FILE)

print(f"Raw rows loaded: {len(orders):,}", flush=True)


# ---------------------------------------------------------
# 3. BASIC SOURCE AND STATUS CHECKS
# ---------------------------------------------------------

print("\nSource system counts:")
print(orders["source_system"].value_counts(dropna=False))

print("\nStatus counts:")
print(orders["status"].value_counts(dropna=False))

print("\nStatus by source system:")
print(
    pd.crosstab(
        orders["source_system"],
        orders["status"],
        dropna=False
    )
)


# ---------------------------------------------------------
# 4. NORMALIZE TIMESTAMPS INTO IST
# ---------------------------------------------------------

def normalize_timestamps(df):
    """
    Convert timestamps into a common IST representation.

    Rules:
    - legacy_pos timestamps are stored in UTC.
    - app timestamps are already stored in IST.
    - Return timezone-naive timestamps representing IST.
    """

    result = pd.Series(
        pd.NaT,
        index=df.index,
        dtype="datetime64[ns]"
    )

    # Legacy POS: UTC to IST
    legacy_mask = df["source_system"].eq("legacy_pos")

    legacy_utc = pd.to_datetime(
        df.loc[legacy_mask, "created_at"],
        utc=True,
        errors="coerce"
    )

    result.loc[legacy_mask] = (
        legacy_utc
        .dt.tz_convert("Asia/Kolkata")
        .dt.tz_localize(None)
    )

    # App: timestamps are already IST
    app_mask = df["source_system"].eq("app")

    app_ist = pd.to_datetime(
        df.loc[app_mask, "created_at"],
        errors="coerce"
    )

    # Safely handle timezone-aware values if any are encountered.
    if isinstance(app_ist.dtype, pd.DatetimeTZDtype):
        app_ist = (
            app_ist
            .dt.tz_convert("Asia/Kolkata")
            .dt.tz_localize(None)
        )

    result.loc[app_mask] = app_ist

    return result


print("\nNormalizing timestamps into IST...", flush=True)

orders["normalized_created_at"] = normalize_timestamps(orders)

invalid_timestamp_rows = int(
    orders["normalized_created_at"].isna().sum()
)

print("Timestamp normalization completed.", flush=True)

print(
    f"Invalid or missing normalized timestamps: "
    f"{invalid_timestamp_rows:,}"
)


# ---------------------------------------------------------
# 5. CHECK TIMESTAMP NORMALIZATION EXAMPLES
# ---------------------------------------------------------

timestamp_examples = orders[
    [
        "order_id",
        "source_system",
        "created_at",
        "normalized_created_at"
    ]
].head(20)

print("\nTimestamp normalization examples:")
print(timestamp_examples.to_string(index=False))

timestamp_examples.to_csv(
    AUDIT_DIR / "timestamp_normalization_examples.csv",
    index=False
)


# ---------------------------------------------------------
# 6. EXACT DUPLICATE INVESTIGATION
# ---------------------------------------------------------

print("\nInvestigating exact duplicate rows...", flush=True)

raw_row_count = len(orders)

exact_duplicate_extra_rows = int(
    orders.duplicated(keep="first").sum()
)

rows_in_exact_duplicate_groups = int(
    orders.duplicated(keep=False).sum()
)

orders_without_exact_duplicates = orders.drop_duplicates(
    keep="first"
).copy()

rows_after_exact_deduplication = len(
    orders_without_exact_duplicates
)

print(f"Raw rows: {raw_row_count:,}")

print(
    f"Extra exact duplicate rows: "
    f"{exact_duplicate_extra_rows:,}"
)

print(
    f"Rows belonging to exact duplicate groups: "
    f"{rows_in_exact_duplicate_groups:,}"
)

print(
    f"Rows after removing extra exact copies: "
    f"{rows_after_exact_deduplication:,}"
)


# ---------------------------------------------------------
# 7. REPEATED ORDER ID INVESTIGATION
# ---------------------------------------------------------

print("\nInvestigating repeated order IDs...", flush=True)

repeated_mask = orders_without_exact_duplicates[
    "order_id"
].duplicated(keep=False)

repeated_orders = orders_without_exact_duplicates[
    repeated_mask
].copy()

repeated_order_id_groups = (
    repeated_orders
    .groupby("order_id")
    .size()
    .reset_index(name="rows_for_order_id")
)

print(
    f"Rows with repeated order IDs after exact-copy removal: "
    f"{len(repeated_orders):,}"
)

print(
    f"Unique repeated order IDs after exact-copy removal: "
    f"{repeated_order_id_groups['order_id'].nunique():,}"
)


# ---------------------------------------------------------
# 8. CHECK WHETHER REPEATED IDS HAVE MATCHING BUSINESS DATA
# ---------------------------------------------------------

print(
    "\nComparing repeated records across business fields...",
    flush=True
)

# These fields can legitimately differ between source-system
# representations:
#
# city:
#   City spelling variations exist in the dataset.
#
# source_system:
#   The same order may appear in app and legacy_pos.
#
# created_at:
#   One source may store UTC while the other stores IST.
#
# We compare normalized_created_at instead of created_at.

business_fields = [
    "customer_id",
    "store_id",
    "rider_id",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test",
    "normalized_created_at"
]

# Check that all expected fields are present.
missing_fields = [
    column
    for column in business_fields
    if column not in repeated_orders.columns
]

if missing_fields:
    raise ValueError(
        f"Missing expected columns: {missing_fields}"
    )

# Count distinct values for every business field within each order ID.
field_variations = (
    repeated_orders
    .groupby("order_id")[business_fields]
    .nunique(dropna=False)
)

# A repeated order ID is conflicting if at least one business
# field has more than one distinct value.
conflict_mask = field_variations.gt(1).any(axis=1)

conflicting_order_ids = field_variations[
    conflict_mask
].copy()

matching_order_ids = field_variations[
    ~conflict_mask
].copy()

print(
    f"Repeated IDs with matching business fields: "
    f"{len(matching_order_ids):,}"
)

print(
    f"Repeated IDs with conflicting business fields: "
    f"{len(conflicting_order_ids):,}"
)


# ---------------------------------------------------------
# 9. SAVE DETAILED REPEATED ORDER RECORDS
# ---------------------------------------------------------

print("\nSaving investigation files...", flush=True)

repeated_orders.to_csv(
    AUDIT_DIR / "repeated_order_records_after_exact_dedup.csv",
    index=False
)

repeated_order_id_groups.to_csv(
    AUDIT_DIR / "repeated_order_id_group_sizes.csv",
    index=False
)

field_variations.to_csv(
    AUDIT_DIR / "repeated_order_field_variations.csv"
)

conflicting_order_ids.to_csv(
    AUDIT_DIR / "conflicting_order_ids.csv"
)

matching_order_ids.to_csv(
    AUDIT_DIR / "matching_order_ids.csv"
)


# ---------------------------------------------------------
# 10. IDENTIFY WHICH FIELDS ARE CAUSING CONFLICTS
# ---------------------------------------------------------

if len(conflicting_order_ids) > 0:

    conflict_field_counts = (
        conflicting_order_ids
        .gt(1)
        .sum()
        .sort_values(ascending=False)
        .reset_index()
    )

    conflict_field_counts.columns = [
        "field_name",
        "conflicting_order_id_count"
    ]

else:

    conflict_field_counts = pd.DataFrame(
        columns=[
            "field_name",
            "conflicting_order_id_count"
        ]
    )

print("\nConflicting fields:")
print(conflict_field_counts.to_string(index=False))

conflict_field_counts.to_csv(
    AUDIT_DIR / "conflict_field_summary.csv",
    index=False
)


# ---------------------------------------------------------
# 11. SAVE SAMPLE CONFLICTING RECORDS
# ---------------------------------------------------------

if len(conflicting_order_ids) > 0:

    sample_conflict_ids = (
        conflicting_order_ids
        .head(20)
        .index
        .tolist()
    )

    sample_conflicts = repeated_orders[
        repeated_orders["order_id"].isin(sample_conflict_ids)
    ].sort_values("order_id")

    print("\nSample conflicting records:")
    print(sample_conflicts.to_string(index=False))

    sample_conflicts.to_csv(
        AUDIT_DIR / "sample_conflicting_order_records.csv",
        index=False
    )

else:

    print(
        "\nNo business-field conflicts were found "
        "among repeated order IDs."
    )


# ---------------------------------------------------------
# 12. CITY VARIATION CHECK FOR REPEATED ORDER IDS
# ---------------------------------------------------------

print("\nChecking city variations in repeated order IDs...")

if len(repeated_orders) > 0:

    city_variations = (
        repeated_orders
        .groupby("order_id")["city"]
        .nunique(dropna=False)
    )

    order_ids_with_city_variations = city_variations[
        city_variations > 1
    ]

    print(
        "Repeated order IDs with different city values: "
        f"{len(order_ids_with_city_variations):,}"
    )

    city_variations[
        city_variations > 1
    ].to_csv(
        AUDIT_DIR / "repeated_order_city_variations.csv"
    )

else:

    print("No repeated order IDs found.")


# ---------------------------------------------------------
# 13. FINAL INVESTIGATION SUMMARY
# ---------------------------------------------------------

summary = {
    "raw_rows": raw_row_count,
    "exact_duplicate_extra_rows": exact_duplicate_extra_rows,
    "rows_in_exact_duplicate_groups": rows_in_exact_duplicate_groups,
    "rows_after_exact_deduplication": rows_after_exact_deduplication,
    "invalid_normalized_timestamps": invalid_timestamp_rows,
    "rows_with_repeated_order_ids_after_exact_dedup": len(repeated_orders),
    "unique_repeated_order_ids_after_exact_dedup": len(repeated_order_id_groups),
    "repeated_ids_with_matching_business_fields": len(matching_order_ids),
    "repeated_ids_with_conflicting_business_fields": len(conflicting_order_ids),
    "repeated_ids_with_city_variations": (
        int((city_variations > 1).sum())
        if len(repeated_orders) > 0
        else 0
    )
}

summary_df = pd.DataFrame(
    list(summary.items()),
    columns=["metric", "value"]
)

summary_df.to_csv(
    AUDIT_DIR / "duplicate_logic_summary.csv",
    index=False
)

print("\n" + "=" * 60)
print("DUPLICATE INVESTIGATION SUMMARY")
print("=" * 60)

for metric, value in summary.items():
    print(f"{metric}: {value:,}")

print("\nInvestigation files saved in:")
print(AUDIT_DIR)

print("\nIMPORTANT:")
print(
    "No repeated order IDs have been automatically deleted. "
    "We will decide the final deduplication rule only after "
    "reviewing the business-field comparison results."
)

print("\nDuplicate investigation completed successfully.")
