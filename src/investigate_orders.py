"""
Zippto Night Owl — Order-Level Data Quality Investigation
Read-only investigation. Does not modify raw data.
"""

from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "reports" / "audit"
OUT.mkdir(parents=True, exist_ok=True)

orders = pd.read_csv(RAW / "orders.csv", low_memory=False)

# 1. Exact duplicate rows versus repeated order IDs
exact_duplicate_mask = orders.duplicated(keep=False)
repeated_id_mask = orders["order_id"].duplicated(keep=False)

repeated = orders.loc[repeated_id_mask].copy()

group_rows = []

for order_id, group in repeated.groupby("order_id", dropna=False):
    unique_versions = group.drop_duplicates()

    group_rows.append({
        "order_id": str(order_id),
        "row_count": len(group),
        "unique_record_versions": len(unique_versions),
        "has_conflicting_versions": len(unique_versions) > 1,
        "statuses": " | ".join(
            sorted(group["status"].dropna().astype(str).unique())
        ),
        "customers": " | ".join(
            sorted(group["customer_id"].dropna().astype(str).unique())
        ),
        "cities": " | ".join(
            sorted(group["city"].dropna().astype(str).unique())
        ),
        "timestamps": " | ".join(
            sorted(group["created_at"].dropna().astype(str).unique())
        ),
    })

duplicate_groups = pd.DataFrame(group_rows)

duplicate_groups.to_csv(
    OUT / "repeated_order_id_groups.csv",
    index=False
)

# 2. Category distributions
def value_counts_dict(series):
    counts = series.fillna("<MISSING>").astype(str).value_counts()
    return {str(k): int(v) for k, v in counts.items()}


report = {
    "total_rows": int(len(orders)),
    "unique_order_ids": int(orders["order_id"].nunique()),
    "exact_duplicate_rows_keep_false": int(
        orders.duplicated().sum()
    ),
    "rows_part_of_exact_duplicate_groups": int(
        exact_duplicate_mask.sum()
    ),
    "rows_with_repeated_order_ids": int(repeated_id_mask.sum()),
    "unique_repeated_order_ids": int(
        orders.loc[repeated_id_mask, "order_id"].nunique()
    ),
    "repeated_id_groups_with_conflicting_versions": int(
        duplicate_groups["has_conflicting_versions"].sum()
    ),
    "repeated_id_groups_with_only_exact_copies": int(
        (~duplicate_groups["has_conflicting_versions"]).sum()
    ),
    "status_counts": value_counts_dict(orders["status"]),
    "source_system_counts": value_counts_dict(orders["source_system"]),
    "city_values": value_counts_dict(orders["city"]),
    "is_test_counts": value_counts_dict(orders["is_test"]),
}

# 3. Timestamp patterns (classification only; no conversion yet)
timestamps = orders["created_at"].astype("string").str.strip()

report["timestamp_patterns"] = {
    "ends_with_Z": int(timestamps.str.endswith("Z", na=False).sum()),
    "contains_plus_offset": int(
        timestamps.str.contains(r"\+\d{2}:?\d{2}$", regex=True, na=False).sum()
    ),
    "contains_minus_offset": int(
        timestamps.str.contains(r"-\d{2}:?\d{2}$", regex=True, na=False).sum()
    ),
    "no_visible_timezone_suffix": int(
        (
            timestamps.notna()
            & ~timestamps.str.endswith("Z", na=False)
            & ~timestamps.str.contains(
                r"[+-]\d{2}:?\d{2}$", regex=True, na=False
            )
        ).sum()
    ),
    "samples": timestamps.dropna().drop_duplicates().head(10).tolist(),
}

# 4. Refund and negative amount investigation
report["refund_investigation"] = {
    "refunded_status_rows": int(
        orders["status"].astype(str).str.upper().eq("REFUNDED").sum()
    ),
    "negative_gmv_rows": int((orders["gmv"] < 0).sum()),
    "negative_discount_rows": int((orders["discount"] < 0).sum()),
    "negative_delivery_fee_rows": int(
        (orders["delivery_fee"] < 0).sum()
    ),
}

# Identify possible parent/reference columns from the actual schema.
report["possible_parent_reference_columns"] = [
    col for col in orders.columns
    if any(term in col.lower() for term in ["parent", "original", "reference"])
]

# 5. Write the report
with (OUT / "order_investigation.json").open(
    "w", encoding="utf-8"
) as file:
    json.dump(report, file, indent=2, ensure_ascii=False)

print("\nZIPTO NIGHT OWL — ORDER INVESTIGATION")
print("=" * 55)

for key, value in report.items():
    print(f"\n{key}:")
    print(json.dumps(value, indent=2, ensure_ascii=False))

print("\nRepeated order ID groups saved to:")
print(OUT / "repeated_order_id_groups.csv")

print("\nInvestigation saved to:")
print(OUT / "order_investigation.json")

print("\nRAW DATA WAS NOT MODIFIED.")