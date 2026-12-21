"""
Zippto Night Owl — Raw Data Audit
Purpose: Inspect raw source files without changing them.
"""

from pathlib import Path
import json
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
OUTPUT_DIR = PROJECT_ROOT / "reports" / "audit"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def inspect_csv(file_path):
    """Return a structured audit of one CSV file."""
    df = pd.read_csv(file_path, low_memory=False)

    result = {
        "file": file_path.name,
        "file_type": "CSV",
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "columns": list(df.columns),
        "exact_duplicate_rows": int(df.duplicated().sum()),
        "missing_values": {
            col: int(count)
            for col, count in df.isna().sum().items()
            if count > 0
        },
    }

    # Inspect repeated order IDs separately from exact duplicate rows.
    if "order_id" in df.columns:
        repeated = df["order_id"].duplicated(keep=False)
        result["repeated_order_id_rows"] = int(repeated.sum())
        result["unique_order_ids_repeated"] = int(
            df.loc[repeated, "order_id"].nunique()
        )

    # Capture useful category distributions without modifying values.
    for column in [
        "status", "source_system", "city",
        "is_test", "experiment_group", "night_enabled"
    ]:
        if column in df.columns:
            counts = (
                df[column]
                .fillna("<MISSING>")
                .astype(str)
                .value_counts(dropna=False)
            )
            result[f"{column}_counts"] = {
                str(key): int(value)
                for key, value in counts.items()
            }

    # Inspect timestamp patterns. This is not timezone conversion.
    if "created_at" in df.columns:
        timestamps = df["created_at"].astype("string").str.strip()
        result["created_at_utc_suffix_rows"] = int(
            timestamps.str.endswith("Z", na=False).sum()
        )
        result["created_at_sample"] = (
            timestamps.dropna().head(5).tolist()
        )

    return result


def inspect_support_file(file_path):
    """Inspect JSON and Markdown supporting files."""
    if file_path.suffix.lower() == ".json":
        with file_path.open("r", encoding="utf-8") as file:
            content = json.load(file)

        return {
            "file": file_path.name,
            "file_type": "JSON",
            "valid_json": True,
            "top_level_keys": (
                list(content.keys())
                if isinstance(content, dict)
                else None
            ),
            "content": content,
        }

    text = file_path.read_text(encoding="utf-8")
    return {
        "file": file_path.name,
        "file_type": "Markdown",
        "character_count": len(text),
        "line_count": len(text.splitlines()),
        "preview": text[:1000],
    }


def main():
    if not RAW_DIR.exists():
        raise FileNotFoundError(f"Raw data folder not found: {RAW_DIR}")

    audit_results = []

    files = sorted(
        file for file in RAW_DIR.iterdir()
        if file.is_file()
    )

    if not files:
        raise FileNotFoundError("No files found inside data/raw.")

    print("\nZIPTO NIGHT OWL — RAW DATA AUDIT")
    print("=" * 60)

    for file_path in files:
        print(f"\nInspecting: {file_path.name}")

        if file_path.suffix.lower() == ".csv":
            result = inspect_csv(file_path)
            print(f"Rows: {result['row_count']:,}")
            print(f"Columns: {result['column_count']}")
            print(
                "Exact duplicate rows: "
                f"{result['exact_duplicate_rows']:,}"
            )

            if "repeated_order_id_rows" in result:
                print(
                    "Rows with repeated order IDs: "
                    f"{result['repeated_order_id_rows']:,}"
                )

        elif file_path.suffix.lower() in [".json", ".md"]:
            result = inspect_support_file(file_path)
            print(f"Type: {result['file_type']}")

        else:
            print("Skipped: unsupported file type.")
            continue

        audit_results.append(result)

    # Save the detailed audit as JSON.
    json_path = OUTPUT_DIR / "raw_audit_details.json"
    with json_path.open("w", encoding="utf-8") as file:
        json.dump(audit_results, file, indent=2, ensure_ascii=False)

    # Save a compact CSV summary.
    summary_rows = []

    for item in audit_results:
        if item["file_type"] == "CSV":
            summary_rows.append({
                "file": item["file"],
                "rows": item["row_count"],
                "columns": item["column_count"],
                "exact_duplicate_rows": item["exact_duplicate_rows"],
                "repeated_order_id_rows": item.get(
                    "repeated_order_id_rows", ""
                ),
                "columns_list": ", ".join(item["columns"]),
            })

    summary_path = OUTPUT_DIR / "raw_audit_summary.csv"
    pd.DataFrame(summary_rows).to_csv(summary_path, index=False)

    print("\n" + "=" * 60)
    print("AUDIT COMPLETED — RAW FILES WERE NOT MODIFIED")
    print(f"Detailed report: {json_path}")
    print(f"Summary report:  {summary_path}")


if __name__ == "__main__":
    main()