"""
Zippto Night Owl — Ask the Data

A read-only natural-language-to-SQL helper.
Only approved cleaned datasets can be queried.
Every SQL query is validated before DuckDB executes it.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

import duckdb
import pandas as pd
import sqlglot
from sqlglot import exp


# ---------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------

APPROVED_TABLES = {
    "delivered_orders",
    "customers",
    "stores",
    "assignments",
    "rider_costs",
}

MAX_RESULT_ROWS = 500

ALLOWED_FUNCTIONS = {
    "CASE",
    "IF",
    "COUNT",
    "SUM",
    "AVG",
    "MIN",
    "MAX",
    "ROUND",
    "COALESCE",
    "NULLIF",
    "LOWER",
    "UPPER",
    "TRIM",
    "LENGTH",
    "ABS",
    "CEIL",
    "FLOOR",
    "DATE_TRUNC",
    "DATE_PART",
    "YEAR",
    "MONTH",
    "DAY",
    "HOUR",
    "STRFTIME",
}


# ---------------------------------------------------------------------
# DEMO QUESTIONS
# ---------------------------------------------------------------------

DEMO_QUESTIONS = [
    "How many delivered orders are in the dataset?",
    "Compare day and night order volume and average GMV.",
    "Show delivered orders and GMV by city.",
    "Compare post-launch orders by experiment group.",
    "Show night orders by hour.",
]


DEMO_SQL = {
    DEMO_QUESTIONS[0]: """
        SELECT
            COUNT(*) AS delivered_orders
        FROM delivered_orders
    """,

    DEMO_QUESTIONS[1]: """
        SELECT
            CASE
                WHEN is_night THEN 'Night'
                ELSE 'Day'
            END AS period,
            COUNT(*) AS order_count,
            ROUND(AVG(gmv), 2) AS average_gmv
        FROM delivered_orders
        GROUP BY period
        ORDER BY period
    """,

    DEMO_QUESTIONS[2]: """
        SELECT
            city,
            COUNT(*) AS order_count,
            ROUND(SUM(gmv), 2) AS total_gmv,
            ROUND(AVG(gmv), 2) AS average_gmv
        FROM delivered_orders
        GROUP BY city
        ORDER BY total_gmv DESC
    """,

    DEMO_QUESTIONS[3]: """
        SELECT
            a.experiment_group,
            COUNT(*) AS order_count,
            ROUND(AVG(o.gmv), 2) AS average_gmv
        FROM delivered_orders AS o
        INNER JOIN assignments AS a
            ON o.customer_id = a.customer_id
        WHERE o.is_post_launch = TRUE
        GROUP BY a.experiment_group
        ORDER BY order_count DESC
    """,

    DEMO_QUESTIONS[4]: """
        SELECT
            hour,
            COUNT(*) AS night_orders
        FROM delivered_orders
        WHERE is_night = TRUE
        GROUP BY hour
        ORDER BY hour
    """,
}


# ---------------------------------------------------------------------
# SQL VALIDATION
# ---------------------------------------------------------------------

def validate_sql(sql: str) -> str:
    """
    Validate a SQL query before execution.

    Rules:
    - Exactly one SQL statement.
    - SELECT / WITH queries only.
    - Only approved tables.
    - No schema-qualified table access.
    - No unknown or unsafe functions.
    - No excessive LIMIT values.
    """

    if not isinstance(sql, str) or not sql.strip():
        raise ValueError("Please provide a SQL query.")

    try:
        statements = sqlglot.parse(sql, read="duckdb")
    except Exception as error:
        raise ValueError(f"SQL parsing failed: {error}") from error

    if len(statements) != 1 or statements[0] is None:
        raise ValueError("Only one SQL statement is allowed.")

    tree = statements[0]

    # Only query expressions are accepted.
    if not isinstance(tree, exp.Query):
        raise ValueError("Only read-only SELECT queries are allowed.")

    # Collect CTE names so they can be used as query sources.
    cte_names = {
        cte.alias_or_name.casefold()
        for cte in tree.find_all(exp.CTE)
        if cte.alias_or_name
    }

    # Every physical table must be approved.
    for table in tree.find_all(exp.Table):
        table_name = table.name.casefold()

        if table.db or table.catalog:
            raise ValueError(
                "Schema-qualified or catalog-qualified tables are not allowed."
            )

        if table_name not in APPROVED_TABLES and table_name not in cte_names:
            raise ValueError(
                f"Table '{table.name}' is not approved for querying."
            )

    # Only explicitly approved functions are permitted.
    for function in tree.find_all(exp.Func):
        function_name = function.sql_name().upper()

        if function_name not in ALLOWED_FUNCTIONS:
            raise ValueError(
                f"Function '{function_name}' is not allowed."
            )

    # Reject LIMIT values that exceed the configured maximum.
    for limit in tree.find_all(exp.Limit):
        limit_value = limit.expression

        if not isinstance(limit_value, exp.Literal):
            raise ValueError("LIMIT must be a numeric constant.")

        if limit_value.is_string:
            raise ValueError("LIMIT must be a numeric constant.")

        try:
            requested_limit = int(limit_value.this)
        except (TypeError, ValueError):
            raise ValueError("LIMIT must be a valid integer.")

        if requested_limit < 1 or requested_limit > MAX_RESULT_ROWS:
            raise ValueError(
                f"LIMIT must be between 1 and {MAX_RESULT_ROWS}."
            )

    # Return normalized DuckDB SQL.
    return tree.sql(dialect="duckdb")


# ---------------------------------------------------------------------
# READ-ONLY QUERY EXECUTION
# ---------------------------------------------------------------------

def execute_read_only_sql(
    sql: str,
    datasets: dict[str, pd.DataFrame],
    max_rows: int = MAX_RESULT_ROWS,
) -> pd.DataFrame:
    """
    Execute validated SQL against approved in-memory dataframes.

    The caller cannot provide file paths or register additional tables.
    Results are always capped.
    """

    if not isinstance(datasets, dict):
        raise ValueError("Datasets must be supplied as a dictionary.")

    if max_rows < 1 or max_rows > MAX_RESULT_ROWS:
        raise ValueError(
            f"max_rows must be between 1 and {MAX_RESULT_ROWS}."
        )

    supplied_tables = {name.casefold() for name in datasets}

    if supplied_tables != APPROVED_TABLES:
        raise ValueError(
            "The dataset dictionary must contain exactly the five "
            "approved tables."
        )

    for name, dataframe in datasets.items():
        if name.casefold() not in APPROVED_TABLES:
            raise ValueError(f"Dataset '{name}' is not approved.")

        if not isinstance(dataframe, pd.DataFrame):
            raise ValueError(f"Dataset '{name}' must be a DataFrame.")

    validated_sql = validate_sql(sql)

    connection = duckdb.connect(database=":memory:")

    try:
        # Restrict DuckDB resource usage.
        connection.execute("SET threads = 1")
        connection.execute("SET memory_limit = '512MB'")
        connection.execute("SET enable_external_access = false")

        # Register only the approved in-memory dataframes.
        for name in APPROVED_TABLES:
            dataframe = datasets[name]
            connection.register(name, dataframe)

        # Apply a final result cap, even when the query has no LIMIT.
        safe_sql = (
            f"SELECT * FROM ({validated_sql}) AS safe_result "
            f"LIMIT {max_rows}"
        )

        result = connection.execute(safe_sql).fetchdf()

        return result

    except Exception as error:
        raise ValueError(
            f"Query could not be executed: {error}"
        ) from error

    finally:
        connection.close()


# ---------------------------------------------------------------------
# OPTIONAL AI SQL GENERATION
# ---------------------------------------------------------------------

def generate_sql_with_ai(question: str) -> str:
    """
    Generate DuckDB SQL using the OpenAI Responses API.

    Reads the API key from:
    1. Local environment variables.
    2. Streamlit Cloud Secrets.

    Generated SQL is untrusted and must pass validate_sql().
    """

    # 1. Read the key from the local environment first.
    api_key = os.getenv("OPENAI_API_KEY")

    # 2. If unavailable, try Streamlit Cloud Secrets.
    if not api_key:
        try:
            import streamlit as st
            api_key = st.secrets.get("OPENAI_API_KEY")
        except Exception:
            api_key = None

    if not isinstance(api_key, str) or not api_key.strip():
        raise ValueError(
            "AI SQL is not configured. "
            "Use a built-in demo question or configure OPENAI_API_KEY "
            "in your deployment secrets."
        )

    api_key = api_key.strip()

    if not question or not question.strip():
        raise ValueError("Please enter a question.")

    schema_description = """
    Approved tables and columns:

    delivered_orders:
        order_id, customer_id, store_id, rider_id, city,
        status, gmv, discount, delivery_fee, promised_minutes,
        delivered_minutes, is_test, created_at_ist, order_date,
        hour, is_night, is_post_launch

    customers:
        customer_id, city, signup_date

    stores:
        store_id, city, night_enabled

    assignments:
        customer_id, experiment_group, assigned_at

    rider_costs:
        hour, rider_cost_per_order

    Business definitions:
        Night means hours 00:00-03:59 IST.
        Day means hours 04:00-23:59 IST.
        Use is_night for night/day comparisons.
        Use is_post_launch = TRUE for post-launch analysis.
        delivered_orders contains delivered orders only.
    """

    instructions = f"""
    You are a SQL analyst for the Zippto Night Owl project.

    Convert the user's question into one DuckDB SELECT query.

    Rules:
    - Use only the five approved tables listed below.
    - Use only columns listed in the schema.
    - Never generate INSERT, UPDATE, DELETE, DROP, CREATE,
      ALTER, COPY, ATTACH, INSTALL, LOAD, or file-reading SQL.
    - Never use file paths or external data sources.
    - Do not use multiple statements.
    - Do not use SELECT INTO.
    - Return SQL only, without Markdown fences or explanations.
    - Add a LIMIT of at most {MAX_RESULT_ROWS}.

    {schema_description}
    """

    payload = {
        "model": "gpt-4.1-mini",
        "instructions": instructions,
        "input": question.strip(),
    }

    request = urllib.request.Request(
        "https://api.openai.com/v1/responses",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            response_data = json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as error:
        if error.code == 401:
            message = "The API key was rejected. Check your deployment secrets."
        elif error.code == 429:
            message = "The AI service rate limit or usage limit was reached."
        else:
            message = f"The AI service returned HTTP {error.code}."

        raise ValueError(message) from error

    except urllib.error.URLError as error:
        raise ValueError(
            "Could not connect to the AI service. Check the connection."
        ) from error

    except Exception as error:
        raise ValueError(
            "The AI SQL request could not be completed."
        ) from error

    output_parts = []

    for item in response_data.get("output", []):
        for content in item.get("content", []):
            if content.get("type") == "output_text":
                output_parts.append(content.get("text", ""))

    generated_sql = "\n".join(output_parts).strip()

    if not generated_sql:
        raise ValueError("The AI did not return a SQL query.")

    # Never execute generated SQL without validation.
    return validate_sql(generated_sql)


def generate_sql_without_ai(question: str) -> str:
    """
    Generate safe SQL for a limited set of common business questions.

    This deterministic fallback does not call an external AI service.
    Unsupported questions receive a clear error.
    """

    q = question.casefold().strip()
    limit = MAX_RESULT_ROWS

    # Orders and GMV by city.
    if "city" in q and ("gmv" in q or "revenue" in q):
        return f"""
            SELECT
                city,
                COUNT(*) AS delivered_orders,
                ROUND(SUM(gmv), 2) AS total_gmv
            FROM delivered_orders
            WHERE is_post_launch = TRUE
            GROUP BY city
            ORDER BY total_gmv DESC
            LIMIT {limit}
        """

    if "city" in q and ("order" in q or "highest" in q or "most" in q):
        return f"""
            SELECT
                city,
                COUNT(*) AS delivered_orders
            FROM delivered_orders
            WHERE is_post_launch = TRUE
            GROUP BY city
            ORDER BY delivered_orders DESC
            LIMIT {limit}
        """

    # Average GMV by city.
    if "city" in q and ("average" in q or "avg" in q):
        return f"""
            SELECT
                city,
                ROUND(AVG(gmv), 2) AS average_gmv
            FROM delivered_orders
            WHERE is_post_launch = TRUE
            GROUP BY city
            ORDER BY average_gmv DESC
            LIMIT {limit}
        """

    # Orders by hour.
    if "hour" in q:
        return f"""
            SELECT
                hour,
                COUNT(*) AS delivered_orders,
                ROUND(AVG(gmv), 2) AS average_gmv
            FROM delivered_orders
            WHERE is_post_launch = TRUE
            GROUP BY hour
            ORDER BY hour
            LIMIT {limit}
        """

    # Day versus night comparison.
    if "day" in q and "night" in q:
        return f"""
            SELECT
                CASE
                    WHEN is_night = TRUE THEN 'Night'
                    ELSE 'Day'
                END AS period,
                COUNT(*) AS delivered_orders,
                ROUND(AVG(gmv), 2) AS average_gmv,
                ROUND(SUM(gmv), 2) AS total_gmv
            FROM delivered_orders
            WHERE is_post_launch = TRUE
            GROUP BY period
            ORDER BY period
            LIMIT {limit}
        """

    # Night order count.
    if "night" in q and ("how many" in q or "count" in q or "orders" in q):
        return f"""
            SELECT
                COUNT(*) AS night_delivered_orders
            FROM delivered_orders
            WHERE is_post_launch = TRUE
              AND is_night = TRUE
            LIMIT {limit}
        """

    # Experiment group comparison.
    if "experiment" in q or "free_delivery" in q or "control" in q:
        return f"""
            SELECT
                a.experiment_group,
                COUNT(d.order_id) AS delivered_orders,
                ROUND(SUM(d.gmv), 2) AS total_gmv
            FROM assignments AS a
            LEFT JOIN delivered_orders AS d
                ON a.customer_id = d.customer_id
               AND d.is_post_launch = TRUE
            GROUP BY a.experiment_group
            ORDER BY delivered_orders DESC
            LIMIT {limit}
        """

    raise ValueError(
        "This question is not supported by the offline fallback yet. "
        "Try asking about orders, GMV, cities, hours, day versus night, "
        "or experiment groups."
    )


# ---------------------------------------------------------------------
# QUESTION HANDLING
# ---------------------------------------------------------------------

def get_demo_questions() -> list[str]:
    """Return the built-in demo questions."""

    return DEMO_QUESTIONS.copy()


def get_demo_sql(question: str) -> str:
    """Return SQL for an exact built-in demo question."""

    if question not in DEMO_SQL:
        raise ValueError("This is not one of the built-in demo questions.")

    return DEMO_SQL[question].strip()


def answer_question(
    question: str,
    datasets: dict[str, pd.DataFrame],
    use_ai: bool = True,
) -> dict[str, Any]:
    """
    Convert a question into SQL and execute it safely.

    Built-in demos always work without an API key.
    Custom questions use AI when enabled and available.
    Otherwise, they use the offline rule-based fallback.
    """

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Please enter a question.")

    question = question.strip()

    if question in DEMO_SQL:
        sql = get_demo_sql(question)
        mode = "Built-in demo"

    elif use_ai:
        try:
            sql = generate_sql_with_ai(question)
            mode = "AI-generated SQL"

        except ValueError as error:
            error_message = str(error)

            service_unavailable = (
                "OPENAI_API_KEY" in error_message
                or "API key was rejected" in error_message
                or "rate limit or usage limit" in error_message
                or "AI service returned HTTP" in error_message
                or "connect to the AI service" in error_message
            )

            if not service_unavailable:
                raise

            sql = generate_sql_without_ai(question)
            mode = "Offline fallback"

    else:
        sql = generate_sql_without_ai(question)
        mode = "Offline fallback"

    validated_sql = validate_sql(sql)

    result = execute_read_only_sql(
        validated_sql,
        datasets,
        max_rows=MAX_RESULT_ROWS,
    )

    return {
        "question": question,
        "sql": validated_sql,
        "mode": mode,
        "result": result,
        "row_count": len(result),
    }