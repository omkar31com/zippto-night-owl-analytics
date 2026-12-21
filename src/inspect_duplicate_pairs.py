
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
# 2. LOAD DATA
# ---------------------------------------------------------

print("Loading orders.csv...", flush=True)

orders = pd.read_csv(ORDERS_FILE)

print(f"Raw rows: {len(orders):,}")


# ---------------------------------------------------------
# 3. NORMALIZE TIMESTAMPS
# ---------------------------------------------------------

def normalize_timestamps(df):
    """Convert all order timestamps into IST."""

    result = pd.Series(
        pd.NaT,
        index=df.index,
        dtype="datetime64[ns]"
    )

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

    app_mask = df["source_system"].eq("app")

    app_ist = pd.to_datetime(
        df.loc[app_mask, "created_at"],
        errors="coerce"
    )

    if isinstance(app_ist.dtype, pd.DatetimeTZDtype):
        app_ist = (
            app_ist
            .dt.tz_convert("Asia/Kolkata")
            .dt.tz_localize(None)
        )

    result.loc[app_mask] = app_ist

    return result


print("\nNormalizing timestamps...", flush=True)

orders["normalized_created_at"] = normalize_timestamps(orders)


# ---------------------------------------------------------
# 4. REMOVE ONLY EXTRA EXACT COPIES
# ---------------------------------------------------------

print("Removing extra exact copies for investigation...", flush=True)

orders = orders.drop_duplicates(keep="first").copy()

print(f"Rows after exact deduplication: {len(orders):,}")


# ---------------------------------------------------------
# 5. SELECT REPEATED ORDER IDS
# ---------------------------------------------------------

repeated_mask = orders["order_id"].duplicated(keep=False)

repeated = orders.loc[repeated_mask].copy()

print(f"Repeated-ID rows: {len(repeated):,}")

print(
    "Unique repeated order IDs:",
    f"{repeated['order_id'].nunique():,}"
)


# ---------------------------------------------------------
# 6. SOURCE SYSTEM COMBINATIONS
# ---------------------------------------------------------

print("\nAnalysing source-system combinations...", flush=True)

source_combinations = (
    repeated.groupby("order_id")["source_system"]
    .agg(
        source_count="nunique",
        source_list=lambda values: " + ".join(
            sorted(set(values.dropna().astype(str)))
        ),
        row_count="size"
    )
    .reset_index()
)

source_pattern_summary = (
    source_combinations
    .groupby(
        ["row_count", "source_count", "source_list"],
        dropna=False
    )
    .size()
    .reset_index(name="order_id_count")
    .sort_values("order_id_count", ascending=False)
)

print("\nSource combination summary:")
print(source_pattern_summary.to_string(index=False))

source_pattern_summary.to_csv(
    AUDIT_DIR / "duplicate_source_pattern_summary.csv",
    index=False
)


# ---------------------------------------------------------
# 7. CITY VARIATIONS
# ---------------------------------------------------------

print("\nAnalysing city variations...", flush=True)

city_combinations = (
    repeated.groupby("order_id")["city"]
    .agg(
        city_count=lambda values: values.nunique(dropna=False),
        city_values=lambda values: " | ".join(
            sorted(set(values.dropna().astype(str)))
        )
    )
    .reset_index()
)

city_variation_summary = (
    city_combinations
    .groupby(
        ["city_count", "city_values"],
        dropna=False
    )
    .size()
    .reset_index(name="order_id_count")
    .sort_values("order_id_count", ascending=False)
)

print("\nMost common city combinations:")
print(city_variation_summary.head(30).to_string(index=False))

print(
    "\nRepeated IDs with city variations:",
    int((city_combinations["city_count"] > 1).sum())
)

city_combinations.to_csv(
    AUDIT_DIR / "duplicate_city_combinations.csv",
    index=False
)


# ---------------------------------------------------------
# 8. CHECK ALL ORIGINAL COLUMNS FOR VARIATIONS
# ---------------------------------------------------------

print("\nChecking every original column for variations...", flush=True)

columns_to_check = [
    column
    for column in repeated.columns
    if column != "order_id"
]

all_field_variations = (
    repeated.groupby("order_id")[columns_to_check]
    .nunique(dropna=False)
)

varying_field_counts = (
    all_field_variations
    .gt(1)
    .sum()
    .sort_values(ascending=False)
    .reset_index()
)

varying_field_counts.columns = [
    "field_name",
    "repeated_ids_with_variation"
]

print("\nFields that vary across repeated IDs:")
print(varying_field_counts.to_string(index=False))

varying_field_counts.to_csv(
    AUDIT_DIR / "all_duplicate_field_variations.csv",
    index=False
)


# ---------------------------------------------------------
# 9. CHECK NORMALIZED TIMESTAMP MATCHING
# ---------------------------------------------------------

print("\nChecking normalized timestamps...", flush=True)

timestamp_variations = (
    repeated.groupby("order_id")["normalized_created_at"]
    .nunique(dropna=False)
)

matching_timestamp_ids = int(
    (timestamp_variations == 1).sum()
)

different_timestamp_ids = int(
    (timestamp_variations > 1).sum()
)

print(
    "Repeated IDs with matching normalized timestamps:",
    f"{matching_timestamp_ids:,}"
)

print(
    "Repeated IDs with different normalized timestamps:",
    f"{different_timestamp_ids:,}"
)


# ---------------------------------------------------------
# 10. CHECK ROW COUNTS PER ORDER ID
# ---------------------------------------------------------

print("\nChecking number of rows per repeated ID...", flush=True)

row_counts = (
    repeated.groupby("order_id")
    .size()
    .value_counts()
    .sort_index()
    .rename_axis("rows_per_order_id")
    .reset_index(name="order_id_count")
)

print(row_counts.to_string(index=False))

row_counts.to_csv(
    AUDIT_DIR / "duplicate_rows_per_order_id.csv",
    index=False
)


# ---------------------------------------------------------
# 11. SAVE SAMPLE DUPLICATE PAIRS
# ---------------------------------------------------------

print("\nSaving sample duplicate pairs...", flush=True)

sample_ids = repeated["order_id"].drop_duplicates().head(25)

sample_pairs = (
    repeated[repeated["order_id"].isin(sample_ids)]
    .sort_values(["order_id", "source_system"])
)

display_columns = [
    "order_id",
    "source_system",
    "created_at",
    "normalized_created_at",
    "city",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "customer_id",
    "store_id",
    "rider_id"
]

print("\nSample repeated records:")
print(sample_pairs[display_columns].to_string(index=False))

sample_pairs.to_csv(
    AUDIT_DIR / "sample_duplicate_pairs.csv",
    index=False
)


# ---------------------------------------------------------
# 12. FINAL SUMMARY
# ---------------------------------------------------------

summary = {
    "repeated_order_id_count": repeated["order_id"].nunique(),
    "repeated_order_rows": len(repeated),
    "repeated_ids_with_multiple_source_systems": int(
        (source_combinations["source_count"] > 1).sum()
    ),
    "repeated_ids_with_city_variations": int(
        (city_combinations["city_count"] > 1).sum()
    ),
    "repeated_ids_with_matching_normalized_timestamps": matching_timestamp_ids,
    "repeated_ids_with_different_normalized_timestamps": different_timestamp_ids,
    "repeated_ids_with_two_rows": int(
        (source_combinations["row_count"] == 2).sum()
    ),
    "repeated_ids_with_more_than_two_rows": int(
        (source_combinations["row_count"] > 2).sum()
    )
}

summary_df = pd.DataFrame(
    list(summary.items()),
    columns=["metric", "value"]
)

summary_df.to_csv(
    AUDIT_DIR / "duplicate_pair_inspection_summary.csv",
    index=False
)

print("\n" + "=" * 60)
print("DUPLICATE PAIR INSPECTION SUMMARY")
print("=" * 60)

for metric, value in summary.items():
    print(f"{metric}: {value:,}")

print("\nAudit files saved in:")
print(AUDIT_DIR)

print("\nInspection completed. No raw data was modified.")
