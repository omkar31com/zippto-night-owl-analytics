
from pathlib import Path

import pandas as pd


# =========================================================
# 1. PROJECT PATHS
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = PROJECT_ROOT / "data" / "raw"
AUDIT_DIR = PROJECT_ROOT / "reports" / "audit"

AUDIT_DIR.mkdir(parents=True, exist_ok=True)

ORDERS_FILE = RAW_DIR / "orders.csv"


# =========================================================
# 2. CITY STANDARDIZATION RULES FOR INVESTIGATION
# =========================================================

CITY_MAPPING = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",

    "mumbai": "Mumbai",
    "bombay": "Mumbai",

    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",

    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}


def normalize_city(value):
    """
    Standardize known city aliases.

    Unknown values are returned in trimmed title case.
    Missing values remain missing.
    """

    if pd.isna(value):
        return pd.NA

    cleaned = str(value).strip().lower()

    if cleaned == "":
        return pd.NA

    return CITY_MAPPING.get(cleaned, cleaned.title())


# =========================================================
# 3. AUDIT CITY VALUES IN ALL SUPPORTING FILES
# =========================================================

print("=" * 65)
print("CITY STANDARDIZATION INVESTIGATION")
print("=" * 65)

city_files = {
    "orders": "orders.csv",
    "customers": "customers.csv",
    "stores": "stores.csv",
    "riders": "riders.csv"
}

city_audit_results = []

for table_name, file_name in city_files.items():

    file_path = RAW_DIR / file_name

    if not file_path.exists():
        print(f"\nFile not found: {file_name}")
        continue

    print(f"\nReading {file_name}...", flush=True)

    df = pd.read_csv(file_path)

    if "city" not in df.columns:
        print("No city column found.")
        continue

    raw_city = df["city"].astype("string")

    standardized_city = raw_city.apply(normalize_city)

    city_details = pd.DataFrame({
        "raw_city": raw_city,
        "standardized_city": standardized_city
    })

    city_counts = (
        city_details
        .groupby(
            ["raw_city", "standardized_city"],
            dropna=False
        )
        .size()
        .reset_index(name="row_count")
        .sort_values("row_count", ascending=False)
    )

    city_counts.insert(0, "source_table", table_name)

    city_audit_results.append(city_counts)

    print(f"Rows: {len(df):,}")
    print(
        "Unique raw city values:",
        raw_city.nunique(dropna=False)
    )
    print(
        "Unique standardized city values:",
        standardized_city.nunique(dropna=False)
    )

    print("\nRaw to standardized city mapping:")
    print(city_counts.to_string(index=False))


if city_audit_results:

    all_city_audit = pd.concat(
        city_audit_results,
        ignore_index=True
    )

    all_city_audit.to_csv(
        AUDIT_DIR / "city_standardization_audit.csv",
        index=False
    )

    print("\nCity audit saved.")


# =========================================================
# 4. LOAD ORDERS FOR REFUND INVESTIGATION
# =========================================================

print("\n" + "=" * 65)
print("REFUND LINKAGE INVESTIGATION")
print("=" * 65)

orders = pd.read_csv(ORDERS_FILE)

print(f"\nRaw order rows: {len(orders):,}")


# =========================================================
# 5. BASIC REFUND COUNTS
# =========================================================

status_counts = (
    orders["status"]
    .value_counts(dropna=False)
    .rename_axis("status")
    .reset_index(name="row_count")
)

print("\nStatus counts:")
print(status_counts.to_string(index=False))

status_counts.to_csv(
    AUDIT_DIR / "refund_status_counts.csv",
    index=False
)


# =========================================================
# 6. SEPARATE REFUND AND DELIVERED RECORDS
# =========================================================

refunds = orders[
    orders["status"].eq("REFUNDED")
].copy()

delivered = orders[
    orders["status"].eq("DELIVERED")
].copy()

# Remove exact copies for investigation.
# We are not yet applying the final repeated-order-ID rule.

refunds = refunds.drop_duplicates().copy()
delivered = delivered.drop_duplicates().copy()

print(f"\nRefund rows after exact-copy removal: {len(refunds):,}")
print(f"Delivered rows after exact-copy removal: {len(delivered):,}")

print(
    "Unique refund order IDs:",
    f"{refunds['order_id'].nunique():,}"
)

print(
    "Unique delivered order IDs:",
    f"{delivered['order_id'].nunique():,}"
)


# =========================================================
# 7. REFUND AMOUNT CHECKS
# =========================================================

refund_amount_summary = {
    "refund_rows": len(refunds),
    "negative_gmv_rows": int((refunds["gmv"] < 0).sum()),
    "zero_gmv_rows": int((refunds["gmv"] == 0).sum()),
    "positive_gmv_rows": int((refunds["gmv"] > 0).sum()),
    "total_refund_gmv_signed": float(refunds["gmv"].sum()),
    "total_refunded_gmv_absolute": float(
        refunds["gmv"].abs().sum()
    ),
    "refund_rows_with_negative_discount": int(
        (refunds["discount"] < 0).sum()
    ),
    "refund_rows_with_negative_delivery_fee": int(
        (refunds["delivery_fee"] < 0).sum()
    )
}

print("\nRefund amount summary:")

for metric, value in refund_amount_summary.items():
    print(f"{metric}: {value:,.2f}")


refund_amount_df = pd.DataFrame(
    list(refund_amount_summary.items()),
    columns=["metric", "value"]
)

refund_amount_df.to_csv(
    AUDIT_DIR / "refund_amount_summary.csv",
    index=False
)


# =========================================================
# 8. INVESTIGATE REFUND ORDER ID FORMATS
# =========================================================

refunds["order_id"] = refunds["order_id"].astype("string")

delivered_ids = set(
    delivered["order_id"].dropna().astype(str)
)

refunds["refund_order_id"] = refunds["order_id"].astype(str)

# Some IDs may use a -R suffix.
# This is only a candidate parent ID, not an assumed rule.

refunds["candidate_parent_id"] = (
    refunds["refund_order_id"]
    .str.replace(r"-R$", "", regex=True)
)

refunds["has_R_suffix"] = (
    refunds["refund_order_id"].str.endswith("-R")
)

refunds["exact_id_matches_delivered"] = (
    refunds["refund_order_id"].isin(delivered_ids)
)

refunds["candidate_parent_matches_delivered"] = (
    refunds["candidate_parent_id"].isin(delivered_ids)
)


# =========================================================
# 9. REFUND LINKAGE CLASSIFICATION
# =========================================================

def classify_refund_link(row):

    if row["exact_id_matches_delivered"]:
        return "Exact order ID matches delivered order"

    if row["candidate_parent_matches_delivered"]:
        return "Removing -R suffix matches delivered order"

    return "No delivered parent match found"


refunds["linkage_result"] = refunds.apply(
    classify_refund_link,
    axis=1
)

linkage_summary = (
    refunds["linkage_result"]
    .value_counts(dropna=False)
    .rename_axis("linkage_result")
    .reset_index(name="refund_row_count")
)

print("\nRefund linkage summary:")
print(linkage_summary.to_string(index=False))

linkage_summary.to_csv(
    AUDIT_DIR / "refund_linkage_summary.csv",
    index=False
)


# =========================================================
# 10. REFUND ID FORMAT SUMMARY
# =========================================================

refund_id_format_summary = pd.DataFrame({
    "metric": [
        "Refund rows with -R suffix",
        "Refund rows without -R suffix",
        "Refund rows matching delivered ID exactly",
        "Refund rows whose candidate parent matches delivered ID",
        "Unique refund IDs",
        "Unique candidate parent IDs"
    ],
    "value": [
        int(refunds["has_R_suffix"].sum()),
        int((~refunds["has_R_suffix"]).sum()),
        int(refunds["exact_id_matches_delivered"].sum()),
        int(refunds["candidate_parent_matches_delivered"].sum()),
        int(refunds["refund_order_id"].nunique()),
        int(refunds["candidate_parent_id"].nunique())
    ]
})

print("\nRefund ID format summary:")
print(refund_id_format_summary.to_string(index=False))

refund_id_format_summary.to_csv(
    AUDIT_DIR / "refund_id_format_summary.csv",
    index=False
)


# =========================================================
# 11. CHECK REFUND PARENT MATCHES AND AMOUNTS
# =========================================================

delivered_parent_data = (
    delivered[
        [
            "order_id",
            "customer_id",
            "store_id",
            "city",
            "gmv",
            "discount",
            "delivery_fee"
        ]
    ]
    .drop_duplicates(subset=["order_id"])
    .copy()
)

delivered_parent_data["order_id"] = (
    delivered_parent_data["order_id"].astype("string")
)

# Join using the candidate parent ID.
# Unmatched records remain visible for investigation.

refund_parent_check = refunds.merge(
    delivered_parent_data,
    left_on="candidate_parent_id",
    right_on="order_id",
    how="left",
    suffixes=("_refund", "_parent"),
    indicator=True
)

refund_parent_check["parent_found"] = (
    refund_parent_check["_merge"].eq("both")
)

print("\nParent matching results:")

print(
    refund_parent_check["_merge"]
    .value_counts(dropna=False)
    .to_string()
)

refund_parent_check.to_csv(
    AUDIT_DIR / "refund_parent_matching_details.csv",
    index=False
)


# =========================================================
# 12. DISPLAY REFUND EXAMPLES
# =========================================================

print("\nSample refund records:")

refund_display_columns = [
    "order_id",
    "customer_id",
    "store_id",
    "city",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "has_R_suffix",
    "candidate_parent_id",
    "linkage_result"
]

print(
    refunds[refund_display_columns]
    .head(30)
    .to_string(index=False)
)

refunds[refund_display_columns].to_csv(
    AUDIT_DIR / "sample_refund_records.csv",
    index=False
)


# =========================================================
# 13. DISPLAY UNMATCHED REFUND EXAMPLES
# =========================================================

unmatched_refunds = refunds[
    ~refunds["candidate_parent_matches_delivered"]
].copy()

print("\nRefunds without a candidate delivered parent match:")

print(
    unmatched_refunds[refund_display_columns]
    .head(30)
    .to_string(index=False)
)

unmatched_refunds.to_csv(
    AUDIT_DIR / "unmatched_refund_records.csv",
    index=False
)


# =========================================================
# 14. FINAL INVESTIGATION SUMMARY
# =========================================================

summary = {
    "raw_order_rows": len(orders),
    "refund_rows_after_exact_dedup": len(refunds),
    "delivered_rows_after_exact_dedup": len(delivered),
    "unique_refund_order_ids": refunds["order_id"].nunique(),
    "refund_rows_with_R_suffix": int(
        refunds["has_R_suffix"].sum()
    ),
    "refund_rows_matching_delivered_id_exactly": int(
        refunds["exact_id_matches_delivered"].sum()
    ),
    "refund_rows_with_candidate_parent_match": int(
        refunds["candidate_parent_matches_delivered"].sum()
    ),
    "refund_rows_without_candidate_parent_match": len(
        unmatched_refunds
    ),
    "refund_rows_with_negative_gmv": int(
        (refunds["gmv"] < 0).sum()
    ),
    "total_refunded_gmv_absolute": float(
        refunds["gmv"].abs().sum()
    )
}

summary_df = pd.DataFrame(
    list(summary.items()),
    columns=["metric", "value"]
)

summary_df.to_csv(
    AUDIT_DIR / "city_refund_investigation_summary.csv",
    index=False
)

print("\n" + "=" * 65)
print("CITY AND REFUND INVESTIGATION SUMMARY")
print("=" * 65)

for metric, value in summary.items():
    print(f"{metric}: {value:,}")

print("\nInvestigation files saved in:")
print(AUDIT_DIR)

print("\nNo raw files were modified.")
print("Investigation completed successfully.")
