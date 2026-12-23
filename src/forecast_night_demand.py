"""
Bonus 2 — Four-week night demand and contribution-margin forecast.

Run from the repository root:
    python src/forecast_night_demand.py

Inputs:
    data/clean/delivered_orders.parquet
    data/clean/cost_rider_by_hour.parquet

Outputs:
    reports/bonus2/night_daily_history.csv
    reports/bonus2/forecast_daily.csv
    reports/bonus2/backtest_metrics.csv
    reports/bonus2/forecast_summary.json
    reports/bonus2/forecast_findings.md

Forecast design:
- Uses the 57-night launch calendar (2026-09-28 through 2026-11-23).
- Keeps zero-order nights in the time series.
- Compares a weekday seasonal mean with a trailing 7-day mean.
- Selects the model using expanding-window, 7-day rolling-origin backtests.
- Uses pooled, mean-centered daily forecast errors from the selected model's
  7-day rolling-origin backtests for approximate 95% order prediction intervals.
- Forecasts contribution margin using recent variable CM/order and separately
  deducts the assumed fixed night-store overhead.
"""

from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "clean"
OUTPUT_DIR = ROOT / "reports" / "bonus2"

LAUNCH_START = pd.Timestamp("2026-09-28")
LAUNCH_END = pd.Timestamp("2026-11-23")
FORECAST_DAYS = 28
NIGHT_START_HOUR = 0
NIGHT_END_HOUR = 3
PACKAGING_COST = 7.0
NIGHT_STORE_COST_PER_STORE_NIGHT = 2300.0
NIGHT_ENABLED_STORES = 16
BACKTEST_MIN_TRAIN_DAYS = 28
BACKTEST_HORIZON = 7
BACKTEST_STEP = 7
BOOTSTRAP_ITERATIONS = 5000
RANDOM_SEED = 20261224


def load_inputs() -> tuple[pd.DataFrame, pd.DataFrame]:
    orders_path = DATA_DIR / "delivered_orders.parquet"
    rider_path = DATA_DIR / "cost_rider_by_hour.parquet"

    if not orders_path.exists():
        raise FileNotFoundError(f"Missing input: {orders_path}")
    if not rider_path.exists():
        raise FileNotFoundError(f"Missing input: {rider_path}")

    orders = pd.read_parquet(orders_path)
    rider_costs = pd.read_parquet(rider_path)

    required_orders = {
        "order_id", "order_date", "hour", "is_night", "is_post_launch",
        "gmv", "discount", "delivery_fee",
    }
    missing = required_orders - set(orders.columns)
    if missing:
        raise ValueError(f"Orders file is missing columns: {sorted(missing)}")

    required_rider = {"hour", "rider_cost_per_order"}
    missing_rider = required_rider - set(rider_costs.columns)
    if missing_rider:
        raise ValueError(f"Rider-cost file is missing columns: {sorted(missing_rider)}")

    return orders, rider_costs


def build_history(orders: pd.DataFrame, rider_costs: pd.DataFrame) -> pd.DataFrame:
    data = orders.copy()
    data["order_date"] = pd.to_datetime(data["order_date"]).dt.normalize()
    data["hour"] = pd.to_numeric(data["hour"], errors="raise").astype(int)

    # Restrict to the observed post-launch night window.
    night = data.loc[
        data["is_post_launch"].astype(bool)
        & data["is_night"].astype(bool)
        & data["order_date"].between(LAUNCH_START, LAUNCH_END)
        & data["hour"].between(NIGHT_START_HOUR, NIGHT_END_HOUR)
    ].copy()

    night = night.merge(
        rider_costs[["hour", "rider_cost_per_order"]],
        on="hour",
        how="left",
        validate="many_to_one",
    )
    if night["rider_cost_per_order"].isna().any():
        missing_hours = sorted(night.loc[
            night["rider_cost_per_order"].isna(), "hour"
        ].unique().tolist())
        raise ValueError(f"Missing rider costs for night hours: {missing_hours}")

    night["net_revenue"] = (
        0.22 * (night["gmv"].astype(float) - night["discount"].astype(float))
        + night["delivery_fee"].astype(float)
    )
    night["variable_cm"] = (
        night["net_revenue"]
        - night["rider_cost_per_order"].astype(float)
        - PACKAGING_COST
    )

    daily = (
        night.groupby("order_date", as_index=False)
        .agg(
            night_orders=("order_id", "nunique"),
            net_revenue=("net_revenue", "sum"),
            rider_cost=("rider_cost_per_order", "sum"),
            packaging_cost=("order_id", lambda s: len(s) * PACKAGING_COST),
            variable_cm=("variable_cm", "sum"),
        )
    )

    calendar = pd.DataFrame({
        "order_date": pd.date_range(LAUNCH_START, LAUNCH_END, freq="D")
    })
    history = calendar.merge(daily, on="order_date", how="left")
    numeric_cols = [
        "night_orders", "net_revenue", "rider_cost",
        "packaging_cost", "variable_cm",
    ]
    history[numeric_cols] = history[numeric_cols].fillna(0.0)
    history["fixed_night_overhead"] = (
        NIGHT_ENABLED_STORES * NIGHT_STORE_COST_PER_STORE_NIGHT
    )
    history["total_cm"] = (
        history["variable_cm"] - history["fixed_night_overhead"]
    )
    history["weekday"] = history["order_date"].dt.day_name()
    history["weekday_num"] = history["order_date"].dt.day_of_week
    return history


def seasonal_weekday_forecast(train: np.ndarray, future_weekdays: np.ndarray) -> np.ndarray:
    """Mean of the most recent up-to-four observations for each weekday."""
    train_weekdays = np.arange(len(train)) % 7
    overall = float(np.mean(train[-min(14, len(train)):]))
    predictions = []
    for weekday in future_weekdays:
        values = train[(train_weekdays == weekday)]
        values = values[-4:]
        predictions.append(float(np.mean(values)) if len(values) else overall)
    return np.asarray(predictions, dtype=float)


def recent_mean_forecast(train: np.ndarray, horizon: int) -> np.ndarray:
    """Flat forecast using the most recent seven-day mean."""
    level = float(np.mean(train[-min(7, len(train)):]))
    return np.full(horizon, level, dtype=float)


def make_backtest(history: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    values = history["night_orders"].to_numpy(dtype=float)
    rows = []

    last_origin = len(values) - BACKTEST_HORIZON
    for origin in range(
        BACKTEST_MIN_TRAIN_DAYS,
        last_origin + 1,
        BACKTEST_STEP,
    ):
        train = values[:origin]
        actual = values[origin:origin + BACKTEST_HORIZON]
        future_weekdays = np.arange(origin, origin + len(actual)) % 7

        forecasts = {
            "weekday_seasonal_mean": seasonal_weekday_forecast(
                train, future_weekdays
            ),
            "recent_7_day_mean": recent_mean_forecast(train, len(actual)),
        }

        for model_name, predicted in forecasts.items():
            for step, (actual_value, forecast_value) in enumerate(
                zip(actual, predicted), start=1
            ):
                rows.append({
                    "model": model_name,
                    "origin_date": history.iloc[origin - 1]["order_date"].date().isoformat(),
                    "target_date": history.iloc[origin + step - 1]["order_date"].date().isoformat(),
                    "horizon_day": step,
                    "actual_orders": float(actual_value),
                    "forecast_orders": float(max(0.0, forecast_value)),
                    "error": float(actual_value - forecast_value),
                    "absolute_error": float(abs(actual_value - forecast_value)),
                    "squared_error": float((actual_value - forecast_value) ** 2),
                })

    detail = pd.DataFrame(rows)
    if detail.empty:
        raise ValueError("Not enough observations to run the configured backtest.")

    metrics = (
        detail.groupby("model", as_index=False)
        .agg(
            observations=("actual_orders", "size"),
            mae=("absolute_error", "mean"),
            rmse=("squared_error", lambda x: float(np.sqrt(np.mean(x)))),
            actual_orders=("actual_orders", "sum"),
            forecast_orders=("forecast_orders", "sum"),
        )
    )
    metrics["wape"] = (
        detail.groupby("model").apply(
            lambda g: g["absolute_error"].sum() / max(g["actual_orders"].sum(), 1.0),
            include_groups=False,
        ).to_numpy()
    )
    metrics = metrics.sort_values(["wape", "mae"]).reset_index(drop=True)
    return detail, metrics


def build_forecast(
    history: pd.DataFrame,
    backtest_detail: pd.DataFrame,
    metrics: pd.DataFrame,
) -> tuple[pd.DataFrame, dict]:
    model_name = str(metrics.iloc[0]["model"])
    values = history["night_orders"].to_numpy(dtype=float)
    future_dates = pd.date_range(
        LAUNCH_END + pd.Timedelta(days=1),
        periods=FORECAST_DAYS,
        freq="D",
    )
    future_weekdays = future_dates.day_of_week.to_numpy()

    if model_name == "weekday_seasonal_mean":
        point = seasonal_weekday_forecast(values, future_weekdays)
    else:
        point = recent_mean_forecast(values, FORECAST_DAYS)

    point = np.maximum(point, 0.0)

    # Pool daily forecast errors from the selected model's four 7-day
    # rolling-origin backtest folds. The sample is too small for reliable
    # weekday-specific residual tails. Centering removes average backtest
    # bias while retaining empirical spread; intervals remain approximate.
    selected = backtest_detail.loc[backtest_detail["model"] == model_name].copy()
    pooled_residuals = selected["error"].to_numpy(dtype=float)
    if len(pooled_residuals) < 8:
        raise ValueError(
            "At least eight selected-model backtest residuals are required "
            "for the empirical prediction interval."
        )
    pooled_residuals = pooled_residuals - pooled_residuals.mean()

    rng = np.random.default_rng(RANDOM_SEED)
    simulations = np.zeros((BOOTSTRAP_ITERATIONS, FORECAST_DAYS), dtype=float)

    # Independent daily resampling is a transparent approximation. It does
    # not preserve serial correlation, so the 28-day interval is not calibrated.
    for day_index in range(FORECAST_DAYS):
        sampled = rng.choice(
            pooled_residuals,
            size=BOOTSTRAP_ITERATIONS,
            replace=True,
        )
        simulations[:, day_index] = np.maximum(
            0.0,
            point[day_index] + sampled,
        )

    lower = np.quantile(simulations, 0.025, axis=0)
    upper = np.quantile(simulations, 0.975, axis=0)
    # Aggregate intervals are calculated from simulated 28-day totals,
    # not by summing each day's marginal lower/upper limits.
    simulated_total_orders = simulations.sum(axis=1)

    # Recent variable CM/order; fixed store overhead is kept separate.
    recent = history.tail(28)
    recent_orders = float(recent["night_orders"].sum())
    variable_cm_per_order = (
        float(recent["variable_cm"].sum()) / recent_orders
        if recent_orders > 0 else 0.0
    )
    fixed_overhead_per_night = (
        NIGHT_ENABLED_STORES * NIGHT_STORE_COST_PER_STORE_NIGHT
    )

    simulated_total_cm = (
        simulated_total_orders * variable_cm_per_order
        - FORECAST_DAYS * fixed_overhead_per_night
    )

    forecast = pd.DataFrame({
        "forecast_date": future_dates,
        "weekday": future_dates.day_name(),
        "forecast_night_orders": point,
        "orders_pi95_lower": lower,
        "orders_pi95_upper": upper,
        "variable_cm_per_order_assumption": variable_cm_per_order,
        "forecast_variable_cm": point * variable_cm_per_order,
        "fixed_night_overhead_assumption": fixed_overhead_per_night,
        "forecast_total_cm": (
            point * variable_cm_per_order - fixed_overhead_per_night
        ),
        "total_cm_pi95_lower": (
            lower * variable_cm_per_order - fixed_overhead_per_night
        ),
        "total_cm_pi95_upper": (
            upper * variable_cm_per_order - fixed_overhead_per_night
        ),
    })

    summary = {
        "forecast_origin_date": LAUNCH_END.date().isoformat(),
        "forecast_start": future_dates.min().date().isoformat(),
        "forecast_end": future_dates.max().date().isoformat(),
        "forecast_interpretation": (
            "Historical out-of-sample 28-day projection from the dataset cutoff "
            "of 2026-11-23; not a forecast issued on the current calendar date."
        ),
        "forecast_days": FORECAST_DAYS,
        "selected_order_model": model_name,
        "backtest_horizon_days": BACKTEST_HORIZON,
        "backtest_folds": int(selected["origin_date"].nunique()),
        "backtest_mae": float(metrics.iloc[0]["mae"]),
        "backtest_rmse": float(metrics.iloc[0]["rmse"]),
        "backtest_wape": float(metrics.iloc[0]["wape"]),
        "historical_nights": int(len(history)),
        "historical_night_orders": int(history["night_orders"].sum()),
        "zero_order_nights": int((history["night_orders"] == 0).sum()),
        "recent_28_day_variable_cm_per_order": variable_cm_per_order,
        "night_enabled_stores_assumed": NIGHT_ENABLED_STORES,
        "fixed_overhead_per_night_assumed": fixed_overhead_per_night,
        "forecast_total_orders": float(forecast["forecast_night_orders"].sum()),
        "forecast_total_orders_pi95_lower": float(np.quantile(simulated_total_orders, 0.025)),
        "forecast_total_orders_pi95_upper": float(np.quantile(simulated_total_orders, 0.975)),
        "forecast_total_cm": float(forecast["forecast_total_cm"].sum()),
        "forecast_total_cm_pi95_lower": float(np.quantile(simulated_total_cm, 0.025)),
        "forecast_total_cm_pi95_upper": float(np.quantile(simulated_total_cm, 0.975)),
        "interval_method": (
            "Approximate pooled, mean-centered empirical residual bootstrap from "
            "selected-model expanding-window 7-day backtests. Daily residuals are "
            "resampled independently; serial correlation is not preserved, so "
            "the 28-day interval is not formally calibrated."
        ),
        "bootstrap_iterations": BOOTSTRAP_ITERATIONS,
        "bootstrap_seed": RANDOM_SEED,
        "bootstrap_residual_count": int(len(pooled_residuals)),
        "limitations": [
            "Only 57 launch-calendar nights are available.",
            "Backtesting evaluates 7-day horizons, while the displayed forecast spans 28 days.",
            "The forecast assumes the recent 28-day variable contribution margin per order persists.",
            "The forecast assumes 16 night-enabled stores continue operating every forecast night.",
            "The model does not explicitly model promotions, weather, holidays, capacity, or structural changes.",
            "Prediction intervals use 28 pooled daily forecast errors from four 7-day rolling-origin folds; this small sample limits tail estimation.",
            "Daily residuals are resampled independently, so serial correlation is not preserved and 28-day interval coverage is not calibrated.",
            "Prediction intervals are approximate and should not be interpreted as guaranteed bounds.",
        ],
    }
    return forecast, summary


def write_findings(
    history: pd.DataFrame,
    metrics: pd.DataFrame,
    summary: dict,
) -> None:
    best = metrics.iloc[0]
    lines = [
        "# Bonus 2 — Four-week night demand and contribution-margin forecast",
        "",
        "## Forecast scope",
        "",
        f"- Historical launch calendar: {LAUNCH_START.date()} to {LAUNCH_END.date()} (57 nights).",
        f"- Forecast window: {summary['forecast_start']} to {summary['forecast_end']} (28 days).",
        f"- Historical night orders: {int(history['night_orders'].sum()):,}.",
        f"- Zero-order nights retained: {int((history['night_orders'] == 0).sum())}.",
        "",
        "## Model selection and backtesting",
        "",
        "Two transparent baselines were compared using expanding-window 7-day rolling-origin backtests:",
        "- Weekday seasonal mean using up to the four most recent observations for each weekday.",
        "- Recent 7-day mean.",
        "",
        f"Selected model: **{summary['selected_order_model']}**.",
        f"- Backtest MAE: {summary['backtest_mae']:.2f} orders/day.",
        f"- Backtest RMSE: {summary['backtest_rmse']:.2f} orders/day.",
        f"- Backtest WAPE: {summary['backtest_wape']:.2%}.",
        f"- Backtest folds: {summary['backtest_folds']}.",
        "",
        "## Four-week forecast",
        "",
        f"- Forecast night orders: {summary['forecast_total_orders']:,.0f}.",
        f"- Approximate 95% interval for total orders: "
        f"{summary['forecast_total_orders_pi95_lower']:,.0f} to "
        f"{summary['forecast_total_orders_pi95_upper']:,.0f}.",
        f"- Forecast contribution margin: ₹{summary['forecast_total_cm']:,.0f}.",
        f"- Approximate 95% interval for total contribution margin: "
        f"₹{summary['forecast_total_cm_pi95_lower']:,.0f} to "
        f"₹{summary['forecast_total_cm_pi95_upper']:,.0f}.",
        "",
        "## Unit-economics assumptions",
        "",
        f"- Recent 28-day variable CM/order: ₹{summary['recent_28_day_variable_cm_per_order']:.2f}.",
        f"- Night-enabled stores assumed: {summary['night_enabled_stores_assumed']}.",
        f"- Fixed night-store overhead assumed: ₹{summary['fixed_overhead_per_night_assumed']:,.0f}/night.",
        "- Variable CM/order is calculated as net revenue less rider cost and ₹7 packaging.",
        "- Total CM subtracts fixed night-store overhead separately.",
        "",
        "## Limitations",
        "",
    ]
    lines.extend(f"- {item}" for item in summary["limitations"])
    lines += [
        "",
        "Daily intervals are approximate marginal intervals from pooled, mean-centered daily forecast errors. "
        "The cumulative 28-day interval is calculated from simulated 28-day totals, not by summing daily bounds. "
        "Because daily errors are sampled independently, serial correlation is not preserved and the cumulative interval is not formally calibrated. "
        "Treat this as a planning scenario, not evidence that the current night model will become profitable.",
        "",
        "## Reproducibility",
        "",
        "- Script: `src/forecast_night_demand.py`",
        "- Daily history: `reports/bonus2/night_daily_history.csv`",
        "- Backtest metrics: `reports/bonus2/backtest_metrics.csv`",
        "- Daily forecast: `reports/bonus2/forecast_daily.csv`",
        "- Summary: `reports/bonus2/forecast_summary.json`",
    ]
    (OUTPUT_DIR / "forecast_findings.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    orders, rider_costs = load_inputs()
    history = build_history(orders, rider_costs)

    if len(history) != 57:
        raise ValueError(
            f"Expected 57 launch nights, found {len(history)}. "
            "Check the launch date boundaries before forecasting."
        )

    backtest_detail, metrics = make_backtest(history)
    forecast, summary = build_forecast(history, backtest_detail, metrics)

    history.to_csv(OUTPUT_DIR / "night_daily_history.csv", index=False)
    backtest_detail.to_csv(OUTPUT_DIR / "backtest_detail.csv", index=False)
    metrics.to_csv(OUTPUT_DIR / "backtest_metrics.csv", index=False)
    forecast.to_csv(OUTPUT_DIR / "forecast_daily.csv", index=False)
    (OUTPUT_DIR / "forecast_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    write_findings(history, metrics, summary)

    print("\nBONUS 2 FORECAST COMPLETE")
    print(f"Historical nights: {len(history)}")
    print(f"Historical night orders: {int(history['night_orders'].sum()):,}")
    print(f"Zero-order nights: {int((history['night_orders'] == 0).sum())}")
    print("\nBACKTEST METRICS")
    print(metrics.to_string(index=False))
    print("\nFORECAST SUMMARY")
    for key, value in summary.items():
        if not isinstance(value, list):
            print(f"{key}: {value}")
    print("\nFORECAST DAILY PREVIEW")
    print(forecast.head(7).to_string(index=False))
    print(f"\nOutputs written to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
