import json
import re
from pathlib import Path

import duckdb
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SQL_FILE = PROJECT_ROOT / "sql" / "business_questions.sql"
OUTPUT_DIR = PROJECT_ROOT / "reports" / "m3"

QUESTIONS = {
    1: "How many delivered orders are there after cleaning (all 16 weeks)?",
    2: "What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.",
    3: "What share of orders since launch are night orders (%)?",
    4: "What is the average order value (GMV) of night orders and of day orders since launch?",
    5: "What is the on-time % (delivered within the promised minutes) for night and for day orders since launch?",
    6: "What is the contribution margin per order for night and for day orders since launch?",
    7: "Which city has the most negative contribution margin per night order?",
    8: "What is the night repeat rate: of customers with at least one night order since launch, what % placed 2 or more?",
    9: "What is the refund rate (refunded GMV as % of GMV) for night and for day orders since launch?",
    10: "How many duplicate order rows did you remove?",
    11: "How many raw rows have timestamps stamped in UTC?",
    12: "How many night orders per assigned user did the free-delivery group and the control group place since launch, and what is the % lift?",
}


def main():
    if not SQL_FILE.exists():
        raise FileNotFoundError(f"SQL file not found: {SQL_FILE}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    sql_text = SQL_FILE.read_text(encoding="utf-8-sig")

    # Remove full-line SQL comments.
    sql_text = re.sub(r"(?m)^\s*--.*(?:\n|$)", "", sql_text)

    statements = [
        statement.strip()
        for statement in sql_text.split(";")
        if statement.strip()
    ]

    connection = duckdb.connect()
    question_results = []
    question_number = 0

    print("=" * 72)
    print("ZIPPTO NIGHT OWL — M3 BUSINESS QUESTIONS")
    print("=" * 72)

    try:
        for statement in statements:

            # Execute every statement, including temporary view creation.
            cursor = connection.execute(statement)

            # Only SELECT and WITH statements count as business answers.
            is_query = bool(
                re.match(r"^(SELECT|WITH)\b", statement, flags=re.IGNORECASE)
            )

            if not is_query:
                continue

            question_number += 1

            if question_number not in QUESTIONS:
                raise ValueError(
                    "The SQL file contains more than 12 business queries."
                )

            result_df = cursor.fetchdf()

            output_file = OUTPUT_DIR / f"q{question_number:02d}_result.csv"
            result_df.to_csv(output_file, index=False)

            result_json = result_df.to_json(
                orient="records",
                force_ascii=False
            )

            question_results.append({
                "question_number": question_number,
                "question": QUESTIONS[question_number],
                "result_rows": len(result_df),
                "result_json": result_json,
            })

            print()
            print("-" * 72)
            print(f"QUESTION {question_number}")
            print(QUESTIONS[question_number])
            print("-" * 72)

            if result_df.empty:
                print("WARNING: Query returned no rows.")
            else:
                print(result_df.to_string(index=False))

            print(f"\nSaved: {output_file.relative_to(PROJECT_ROOT)}")

        if question_number != 12:
            raise ValueError(
                f"Expected 12 business queries, but executed "
                f"{question_number}. Check the SQL file."
            )

        summary_df = pd.DataFrame(question_results)

        summary_file = OUTPUT_DIR / "m3_answers.csv"
        summary_df.to_csv(summary_file, index=False)

        json_file = OUTPUT_DIR / "m3_answers.json"
        json_file.write_text(
            json.dumps(question_results, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )

        print()
        print("=" * 72)
        print("M3 EXECUTION COMPLETED")
        print("=" * 72)
        print(f"Business questions executed: {question_number}")
        print(f"Results folder: {OUTPUT_DIR.relative_to(PROJECT_ROOT)}")
        print(f"Answer summary: {summary_file.relative_to(PROJECT_ROOT)}")
        print(f"JSON results: {json_file.relative_to(PROJECT_ROOT)}")

    finally:
        connection.close()


if __name__ == "__main__":
    main()
