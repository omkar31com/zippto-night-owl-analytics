# Bonus 2 — Four-week night demand and contribution-margin forecast

## Forecast scope

- Historical launch calendar: 2026-09-28 to 2026-11-23 (57 nights).
- Forecast window: 2026-11-24 to 2026-12-21 (28 days).
- Historical night orders: 29,343.
- Zero-order nights retained: 1.

## Model selection and backtesting

Two transparent baselines were compared using expanding-window 7-day rolling-origin backtests:
- Weekday seasonal mean using up to the four most recent observations for each weekday.
- Recent 7-day mean.

Selected model: **recent_7_day_mean**.
- Backtest MAE: 16.78 orders/day.
- Backtest RMSE: 21.64 orders/day.
- Backtest WAPE: 3.29%.
- Backtest folds: 4.

## Four-week forecast

- Forecast night orders: 12,156.
- Approximate 95% interval for total orders: 11,918 to 12,377.
- Forecast contribution margin: ₹-430,991.
- Approximate 95% interval for total contribution margin: ₹-442,748 to ₹-420,114.

## Unit-economics assumptions

- Recent 28-day variable CM/order: ₹49.31.
- Night-enabled stores assumed: 16.
- Fixed night-store overhead assumed: ₹36,800/night.
- Variable CM/order is calculated as net revenue less rider cost and ₹7 packaging.
- Total CM subtracts fixed night-store overhead separately.

## Limitations

- Only 57 launch-calendar nights are available.
- Backtesting evaluates 7-day horizons, while the displayed forecast spans 28 days.
- The forecast assumes the recent 28-day variable contribution margin per order persists.
- The forecast assumes 16 night-enabled stores continue operating every forecast night.
- The model does not explicitly model promotions, weather, holidays, capacity, or structural changes.
- Prediction intervals use 28 pooled daily forecast errors from four 7-day rolling-origin folds; this small sample limits tail estimation.
- Daily residuals are resampled independently, so serial correlation is not preserved and 28-day interval coverage is not calibrated.
- Prediction intervals are approximate and should not be interpreted as guaranteed bounds.

Daily intervals are approximate marginal intervals from pooled, mean-centered daily forecast errors. The cumulative 28-day interval is calculated from simulated 28-day totals, not by summing daily bounds. Because daily errors are sampled independently, serial correlation is not preserved and the cumulative interval is not formally calibrated. Treat this as a planning scenario, not evidence that the current night model will become profitable.

## Reproducibility

- Script: `src/forecast_night_demand.py`
- Daily history: `reports/bonus2/night_daily_history.csv`
- Backtest metrics: `reports/bonus2/backtest_metrics.csv`
- Daily forecast: `reports/bonus2/forecast_daily.csv`
- Summary: `reports/bonus2/forecast_summary.json`
