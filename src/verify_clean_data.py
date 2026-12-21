import duckdb

connection = duckdb.connect()

files = [
    "orders_clean",
    "delivered_orders",
    "refunds_clean",
    "cancelled_orders",
    "customers_clean",
    "stores_clean",
    "riders_clean",
    "experiment_assignment_clean",
]

print("\nCLEANED DATA ROW COUNTS")
print("-" * 45)

for file_name in files:
    file_path = f"data/clean/{file_name}.parquet"
    count = connection.execute(
        "SELECT COUNT(*) FROM read_parquet(?)",
        [file_path]
    ).fetchone()[0]

    print(f"{file_name}: {count:,}")

connection.close()
