# M7 — AI JUDGMENT AND VERIFICATION

## 1. How AI Helped

AI was used as a development and analytical assistant throughout the Zippto Night Owl project.

- **Data quality:** Helped structure Python-based auditing and cleaning workflows for duplicate orders, timezone normalization, city standardization, refunds and test-order exclusion.
- **SQL and business analysis:** Assisted in writing reproducible SQL queries for the 12 business questions and calculating contribution margin.
- **Experiment analysis:** Assisted with randomization checks, baseline balance testing, confidence intervals, significance testing, adjusted models and novelty analysis.
- **Dashboard development:** Helped build the interactive Streamlit dashboard with business KPIs, filters, visualizations and order-level drill-down.
- **Business communication:** Assisted in preparing the CFO memo and communicating the financial implications of the analysis.

## 2. How AI Outputs Were Verified

AI-generated code and analytical suggestions were not accepted without validation.

- Ran Python scripts and SQL queries against the actual cleaned project datasets.
- Reconciled raw, deduplicated, cleaned and excluded row counts.
- Checked financial calculations against the specified business cost sheet.
- Verified that fixed night-store overhead included zero-order store-nights.
- Compared experiment outputs with the underlying group-level counts and statistical results.
- Manually tested dashboard filters, KPI values, charts and drill-down functionality.
- Validated the generated CFO PDF through text extraction and a one-page check.

## 3. One Concrete AI Mistake and Its Correction

**Mistake:** An initial M3 calendar-based analysis approach used delivered orders to establish the date range. This omitted 23 November 2026 because the date contained refund records but no delivered orders.

**How it was detected:** The resulting calendar coverage did not match the complete post-launch analysis period. Inspection of the cleaned order data showed that 23 November still contained records and had to be included in the calendar-based overhead calculation.

**Correction:** The date spine was changed to use `orders_clean` rather than `delivered_orders`. The full 57-calendar-night period was then included, with the night-store overhead calculated using the required store-by-night grid, including zero-order store-nights.

**Impact:** The corrected analysis produced the complete night-overhead calculation and the corresponding contribution-margin results. This prevented an incomplete calendar period from understating the required fixed-cost allocation.

## 4. Final Reflection

AI accelerated implementation and helped explore analytical approaches, but reliable results depended on independent checks against the actual data, business rules and observed outputs. The project decisions were based on verified calculations rather than accepting AI-generated answers without review.
