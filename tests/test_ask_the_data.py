
"""Automated tests for the Zippto Ask the Data feature."""

import unittest
from unittest.mock import patch

import pandas as pd

from src.ask_the_data import (
    answer_question,
    execute_read_only_sql,
    get_demo_questions,
    validate_sql,
)


def make_test_datasets():
    """Create small in-memory datasets for repeatable tests."""

    return {
        "delivered_orders": pd.DataFrame({
            "order_id": ["O1", "O2", "O3"],
            "customer_id": ["C1", "C2", "C1"],
            "city": ["Pune", "Mumbai", "Pune"],
            "gmv": [400.0, 600.0, 500.0],
            "is_night": [True, False, True],
            "is_post_launch": [True, True, True],
            "hour": [0, 14, 2],
        }),
        "customers": pd.DataFrame({
            "customer_id": ["C1", "C2"],
            "city": ["Pune", "Mumbai"],
            "signup_date": ["2026-08-01", "2026-08-02"],
        }),
        "stores": pd.DataFrame({
            "store_id": ["S1"],
            "city": ["Pune"],
            "night_enabled": [True],
        }),
        "assignments": pd.DataFrame({
            "customer_id": ["C1", "C2"],
            "experiment_group": ["free_delivery", "control"],
            "assigned_at": pd.to_datetime([
                "2026-09-01",
                "2026-09-01",
            ]),
        }),
        "rider_costs": pd.DataFrame({
            "hour": list(range(24)),
            "rider_cost_per_order": [58.0] * 4 + [34.0] * 18 + [42.0] * 2,
        }),
    }


class TestSQLValidation(unittest.TestCase):

    def test_normal_select_is_allowed(self):
        sql = validate_sql(
            "SELECT COUNT(*) FROM delivered_orders"
        )
        self.assertIn("COUNT", sql.upper())

    def test_grouped_query_is_allowed(self):
        sql = validate_sql(
            "SELECT city, COUNT(*) "
            "FROM delivered_orders GROUP BY city"
        )
        self.assertIn("GROUP BY", sql.upper())

    def test_case_expression_is_allowed(self):
        sql = validate_sql("""
            SELECT
                CASE WHEN is_night THEN 'Night'
                ELSE 'Day' END AS period
            FROM delivered_orders
        """)
        self.assertTrue(sql)

    def test_dangerous_queries_are_rejected(self):
        blocked_queries = [
            "DROP TABLE delivered_orders",
            "DELETE FROM delivered_orders",
            "UPDATE delivered_orders SET gmv = 0",
            "INSERT INTO delivered_orders VALUES (1)",
            "CREATE TABLE test AS SELECT 1",
            "SELECT * FROM read_parquet('orders.parquet')",
            "SELECT * FROM information_schema.tables",
            "SELECT * FROM main.delivered_orders",
            "SELECT 1; SELECT 2",
            "SELECT * FROM delivered_orders LIMIT 1000",
            "SELECT random() FROM delivered_orders",
            "PRAGMA database_list",
        ]

        for sql in blocked_queries:
            with self.subTest(sql=sql):
                with self.assertRaises(ValueError):
                    validate_sql(sql)

    def test_unknown_table_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_sql("SELECT * FROM secret_table")

    def test_limit_above_maximum_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_sql(
                "SELECT * FROM delivered_orders LIMIT 501"
            )


class TestQueryExecution(unittest.TestCase):

    def setUp(self):
        self.datasets = make_test_datasets()

    def test_all_demo_questions_execute(self):
        questions = get_demo_questions()

        self.assertEqual(len(questions), 5)

        for question in questions:
            with self.subTest(question=question):
                answer = answer_question(
                    question,
                    self.datasets,
                    use_ai=False,
                )

                self.assertIn("result", answer)
                self.assertIn("sql", answer)
                self.assertGreaterEqual(
                    answer["row_count"],
                    1,
                )

    def test_result_row_limit(self):
        result = execute_read_only_sql(
            "SELECT * FROM delivered_orders",
            self.datasets,
            max_rows=2,
        )

        self.assertEqual(len(result), 2)

    def test_invalid_dataset_dictionary_is_rejected(self):
        with self.assertRaises(ValueError):
            execute_read_only_sql(
                "SELECT 1",
                {"delivered_orders": self.datasets["delivered_orders"]},
            )

    def test_invalid_row_limit_is_rejected(self):
        with self.assertRaises(ValueError):
            execute_read_only_sql(
                "SELECT * FROM delivered_orders",
                self.datasets,
                max_rows=501,
            )

    def test_custom_question_uses_offline_fallback(self):
        question = (
            "Which city has the highest number of delivered orders "
            "after launch, and what is its total GMV?"
        )

        answer = answer_question(
            question,
            self.datasets,
            use_ai=False,
        )

        self.assertEqual(answer["mode"], "Offline fallback")
        self.assertEqual(answer["row_count"], 2)

        pune = answer["result"].loc[
            answer["result"]["city"] == "Pune"
        ]

        self.assertEqual(
            int(pune.iloc[0]["delivered_orders"]),
            2,
        )
        self.assertAlmostEqual(
            float(pune.iloc[0]["total_gmv"]),
            900.0,
        )

    def test_ai_usage_limit_triggers_offline_fallback(self):
        question = (
            "Which city has the highest number of delivered orders "
            "after launch, and what is its total GMV?"
        )

        with patch(
            "src.ask_the_data.generate_sql_with_ai",
            side_effect=ValueError(
                "The AI service rate limit or usage limit was reached."
            ),
        ):
            answer = answer_question(
                question,
                self.datasets,
                use_ai=True,
            )

        self.assertEqual(answer["mode"], "Offline fallback")
        self.assertEqual(answer["row_count"], 2)

    def test_unsupported_offline_question_returns_clear_error(self):
        with self.assertRaisesRegex(
            ValueError,
            "not supported by the offline fallback",
        ):
            answer_question(
                "Explain the relationship between weather and demand",
                self.datasets,
                use_ai=False,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
