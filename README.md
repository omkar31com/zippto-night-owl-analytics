<div align="center">

# 🌙 ZIPPTO NIGHT OWL ANALYTICS

### Are Late-Night Orders Making or Losing Money?

**AccioJob India AI Open 2026 — Round 2**
**Data Analyst (Gen AI) | Solo Build Project**

[![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit)](https://streamlit.io/)
[![DuckDB](https://img.shields.io/badge/DuckDB-Analytics-yellow)](https://duckdb.org/)
[![Plotly](https://img.shields.io/badge/Plotly-Visualization-3F4F75)](https://plotly.com/)
[![Status](https://img.shields.io/badge/Project-Completed-success)](#project-highlights)

**[🚀 OPEN LIVE DASHBOARD](https://zippto-night-owl-analytics-3gvazxly62yghmbabsdx7e.streamlit.app/)**

**[📄 VIEW FINAL PROJECT REPORT](https://github.com/omkar31com/zippto-night-owl-analytics/blob/main/reports/submission/zippto_night_owl_final_report.pdf)**

**[💻 VIEW SOURCE CODE](https://github.com/omkar31com/zippto-night-owl-analytics)**

</div>

---

## Table of Contents

- [Executive Overview](#executive-overview)
- [Project Highlights](#project-highlights)
- [Business Context](#business-context)
- [Analytical Architecture](#analytical-architecture)
- [Data Quality and Cleaning](#1-data-quality-and-cleaning--m1)
- [Business Definitions and Unit Economics](#2-business-definitions-and-unit-economics--m2)
- [Business Questions](#3-business-questions--m3)
- [Experiment Analysis](#4-experiment-analysis--m4)
- [Interactive Dashboard](#5-interactive-dashboard--m5)
- [CFO Decision](#6-cfo-decision-m6)
- [AI Judgment](#7-ai-judgment--m7)
- [Bonus Analyses](#bonus-analyses)
- [Ask the Data](#ask-the-data--natural-language-analytics)
- [Technology Stack](#technology-stack)
- [Repository Structure](#repository-structure)
- [Reproducibility and Validation](#reproducibility-and-validation)
- [Run Locally](#run-locally)
- [Security and Configuration](#security-and-configuration)
- [Limitations and Future Improvements](#limitations-and-future-improvements)
- [Final Business Takeaway](#final-business-takeaway)
- [Author](#author)

---

## Executive Overview

Zippto is a 10-minute grocery delivery platform that introduced midnight-to-4 AM delivery across four Indian cities on **28 September 2026**.

To evaluate the commercial potential of this service, a randomized delivery-fee experiment was conducted:

- Approximately half of assigned customers received free delivery.
- The remaining customers formed the control group.
- The analysis evaluates customer behavior, operating costs and contribution margin.

The central business question is:

> **Are late-night orders generating sustainable contribution margin, or are they destroying value despite creating additional demand?**

Zippto Night Owl Analytics brings together data engineering, SQL analysis, unit economics, statistical testing, forecasting and an interactive analytics application to answer this question.

### Executive Recommendation

# CONDITIONAL PIVOT

Night-time demand represents a potential growth opportunity, but higher order frequency does not automatically translate into profitability.

The recommendation is to avoid unconditional expansion and instead evaluate improvements in basket economics, operating efficiency and store-level contribution margin before scaling night operations.

---

## Project Highlights

| Dimension | Project Result |
|---|---|
| Raw order records audited | 340,249 |
| Cleaned order records | 335,647 |
| Delivered order records | 316,981 |
| Customers / experiment assignments | 42,000 |
| Cities analyzed | 4 |
| Stores analyzed | 28 |
| Business questions | 12 |
| Experiment groups | Treatment and control |
| Bonus components | 3 |
| Interactive application | Streamlit |
| Natural-language analytics | Ask the Data |
| Final report | 16-page PDF |

### What This Project Demonstrates

- End-to-end data cleaning and validation.
- Business analysis using SQL and DuckDB.
- Unit economics with variable and fixed operating costs.
- Experiment analysis using statistical methods.
- Interactive dashboard development.
- Time-series forecasting and uncertainty analysis.
- Safe, read-only natural-language-to-SQL functionality.
- Translation of analytical results into business recommendations.

---

## Business Context

| Business Detail | Description |
|---|---|
| Business | Zippto — 10-minute grocery delivery |
| Project | Night Owl Analytics |
| Cities | Bengaluru, Mumbai, Gurugram, Hyderabad |
| Night Delivery Launch | 28 September 2026 |
| Night Window | 00:00–03:59 IST |
| Experiment | Free Delivery vs. Control |
| Dataset Period | 3 August–23 November 2026 |
| Analysis Type | Data Quality, Unit Economics, SQL, A/B Testing and Forecasting |

### Business Objectives

1. Determine whether night orders are profitable.
2. Identify city-wise and hour-wise performance differences.
3. Understand the effect of free delivery on customer behavior.
4. Measure contribution margin per assigned customer.
5. Account for rider costs, packaging and fixed store overhead.
6. Evaluate daytime halo and potential cannibalization.
7. Forecast upcoming night demand.
8. Provide an evidence-based recommendation for business leadership.

---

## Analytical Architecture

The project follows a modular analytics workflow:

```text
             RAW BUSINESS DATA
                    |
                    v
          DATA AUDIT & CLEANING
             Python / Pandas
                    |
                    v
          CLEANED ANALYTICAL DATA
              CSV / Parquet
                    |
          +---------+----------+
          |                    |
          v                    v
     SQL ANALYSIS         STATISTICAL ANALYSIS
       DuckDB              SciPy / Statsmodels
          |                    |
          +---------+----------+
                    |
                    v
             BUSINESS INSIGHTS
                    |
          +---------+----------+
          |         |          |
          v         v          v
       STREAMLIT   FORECAST   PDF REPORT
       DASHBOARD   ANALYSIS   CFO MEMO
          |
          v
       ASK THE DATA
    Validated Read-only SQL
```

### Workflow

1. Audit raw data and supporting business files.
2. Clean and standardize the analytical datasets.
3. Calculate revenue, variable costs and fixed overhead.
4. Answer business questions using reproducible SQL.
5. Evaluate the randomized experiment.
6. Analyze daytime effects and forecast night demand.
7. Publish interactive visualizations and analytical results.
8. Convert the findings into an actionable business recommendation.

---

## 1. Data Quality and Cleaning — M1

The original dataset contained **340,249 raw order rows**.

The audit identified several data-quality issues that needed to be addressed before business analysis.

### Cleaned Dataset Snapshot

| Dataset | Cleaned Rows |
|---|---:|
| Orders | 335,647 |
| Delivered Orders | 316,981 |
| Refunds | 10,005 |
| Cancelled Orders | 8,661 |
| Customers | 42,000 |
| Stores | 28 |
| Riders | 240 |
| Experiment Assignments | 42,000 |

### Data Quality Findings

| Issue | Finding / Treatment |
|---|---|
| Exact Duplicate Rows | 1,133 identified |
| Repeated Order IDs | 7,404 repeated rows across 3,702 groups |
| Conflicting Order Versions | 2,569 groups required conflict-aware resolution |
| Test Orders | 900 excluded |
| Mixed Timezones | 102,224 UTC timestamps normalized to IST |
| City Variations | 13 raw city values standardized into four cities |
| Refund Records | 10,086 raw rows resolved into 10,005 unique refund events |

### Cleaning Principles

- Normalize timestamps to IST before deriving dates and operating-hour classifications.
- Distinguish exact duplicates from repeated order IDs.
- Apply documented conflict-resolution logic to repeated order versions.
- Standardize city values before aggregation.
- Separate refund events from delivered-order records.
- Exclude test and QA records from business metrics.
- Preserve reconciliation outputs to make data transformations auditable.

The business analysis uses cleaned, valid, delivered, deduplicated and non-test orders.

---

## 2. Business Definitions and Unit Economics — M2

### Business Definitions

| Term | Definition |
|---|---|
| Night Order | 00:00:00–03:59:59 IST |
| Day Order | 04:00:00–23:59:59 IST |
| Since Launch | On or after 28 September 2026, 00:00 IST |
| Valid Business Order | Cleaned, delivered, deduplicated, non-test order |
| Treatment Group | `free_delivery` |
| Control Group | `control` |

All timestamps are normalized to IST before applying these definitions.

### Revenue and Cost Model

**Net Revenue**

```text
Net Revenue = 0.22 × (GMV - Discount) + Delivery Fee
```

**Contribution Margin**

```text
Contribution Margin =
    Net Revenue
    - Rider Cost
    - Packaging Cost
    - Allocated Night Store Cost
```

### Cost Assumptions

| Cost Component | Assumption |
|---|---:|
| Gross Margin on Goods | 22% |
| Packaging | ₹7 per order |
| Rider Cost — 00:00–03:59 | ₹58 per order |
| Rider Cost — 04:00–05:59 | ₹42 per order |
| Rider Cost — 06:00–21:59 | ₹34 per order |
| Rider Cost — 22:00–23:59 | ₹42 per order |
| Night Store Overhead | ₹2,300 per night-enabled store per calendar night |

### Critical Fixed-Cost Treatment

Night-store overhead is a fixed store-night cost, not an order-level cost.

It applies to every night-enabled store for every calendar night since launch, including store-nights with zero orders.

The calculation therefore:

1. Identifies night-enabled stores.
2. Generates the calendar of launch nights.
3. Aggregates orders by store and night date.
4. Creates a complete store-night grid.
5. Includes zero-order store-nights.
6. Allocates fixed overhead before calculating contribution margin.

This avoids understating operating costs when a store receives no orders on a particular night.

### Night Operations Snapshot

| Metric | Result |
|---|---:|
| Post-Launch Delivered Orders | 173,726 |
| Night Orders | 29,343 |
| Night Share | 16.89% |
| Night-Enabled Stores | 16 |
| Calendar Nights Analyzed | 57 |
| Store-Nights Evaluated | 912 |
| Total Night Store Overhead | ₹20,97,600 |
| Day Average Order Value | ₹575.30 |
| Night Average Order Value | ₹475.08 |
| Day On-Time Delivery | 66.58% |
| Night On-Time Delivery | 80.31% |

### Key Finding

Night orders have a lower average order value than daytime orders.

Although night delivery demonstrates a higher on-time delivery rate in the analyzed data, operational performance alone does not establish financial sustainability.

The final analysis estimates:

- **Total night contribution margin:** -₹6,68,313
- **Contribution margin per night order:** -₹22.78

Night operations therefore require improvements in unit economics before broader expansion.

---

## 3. Business Questions — M3

The project answers the twelve required business questions using reproducible SQL queries.

The analysis covers:

- Order and revenue performance.
- Customer ordering behavior.
- City-wise performance.
- Hour-wise and day-versus-night comparisons.
- Operational performance.
- Unit economics and contribution margin.

The corresponding SQL queries, answer table and query-level result files are maintained in the repository.

This makes the analysis inspectable and repeatable rather than relying only on dashboard screenshots or manually written conclusions.

---

## 4. Experiment Analysis — M4

The free-delivery experiment evaluates whether removing delivery fees improves customer behavior and creates incremental business value.

### Experiment Assignment

| Group | Assigned Customers |
|---|---:|
| Free Delivery | 21,098 |
| Control | 20,902 |

### Randomization and Baseline Checks

| Check | Result |
|---|---:|
| Sample Ratio Mismatch p-value | 0.3389 |
| Pre-Launch Conversion Balance p-value | 0.00173 |

The SRM test does not indicate a statistically significant assignment-count imbalance.

However, the pre-launch conversion balance test identifies an imbalance that must be considered when interpreting post-launch treatment effects.

### Post-Launch Results

| Metric | Free Delivery | Control |
|---|---:|---:|
| Orders per Assigned User | 4.2006 | 4.0714 |
| Contribution Margin per Assigned User | ₹314.43 | ₹321.89 |

### Key Findings

- Free delivery increased orders per assigned user by approximately 3.17%.
- Treatment customers generated lower contribution margin per assigned user.
- The adjusted contribution-margin effect was **-₹10.06 per assigned user**.
- The adjusted effect had a p-value of **0.0012**.

### Statistical Approach

The experiment analysis includes:

- Sample Ratio Mismatch testing.
- Pre-launch baseline-balance assessment.
- Customer-level outcome comparisons.
- Adjusted treatment-effect estimation.
- Confidence intervals and significance testing.
- Bootstrap and permutation analysis.
- Launch-week analysis across Weeks 1–8.

### Business Interpretation

Free delivery appears to encourage additional ordering activity, but increased order frequency does not necessarily improve profitability.

The experiment should therefore be evaluated using customer-level contribution margin, not order volume alone.

The pre-launch imbalance is an important limitation and is considered in the adjusted analysis.

---

## 5. Interactive Dashboard — M5

The project includes a live Streamlit dashboard for exploring business performance.

<div align="center">

### Explore the Live Application

**[🚀 OPEN ZIPPTO NIGHT OWL DASHBOARD](https://zippto-night-owl-analytics-3gvazxly62yghmbabsdx7e.streamlit.app/)**

</div>

### Dashboard KPIs

- Total Orders
- Gross Merchandise Value
- Average Order Value
- Contribution Margin per Order
- Repeat Customer Rate
- On-Time Delivery Rate

### Interactive Filters

| Filter | Purpose |
|---|---|
| City | Compare individual cities |
| Hour Band | Explore operating-hour performance |
| Week | Analyze trends over time |
| Experiment Group | Compare treatment and control |

### Dashboard Capabilities

- City-wise performance analysis.
- Day versus night comparisons.
- Hourly order trends.
- Contribution-margin analysis.
- Experiment group comparisons.
- Interactive Plotly visualizations.
- Analytical tables and drill-downs.
- CSV data export.

The dashboard makes the analytical findings accessible to stakeholders without requiring them to execute SQL manually.

---

## 6. CFO Decision — M6

The project includes a dedicated one-page CFO decision memo.

# CONDITIONAL PIVOT

### Evidence Behind the Recommendation

1. **Night demand exists:** Night orders account for 16.89% of post-launch delivered orders.
2. **Night unit economics are negative:** Contribution margin is -₹6,68,313 overall, or -₹22.78 per night order.
3. **Free delivery has a profitability trade-off:** Order frequency improves, but adjusted contribution margin per assigned customer decreases by ₹10.06.

### Recommended Business Direction

- Avoid unconditional expansion of night operations.
- Evaluate profitability at store and city level.
- Improve basket economics and operating efficiency.
- Monitor fixed store overhead and rider costs.
- Evaluate promotions using incremental contribution margin.
- Reassess expansion after sustained improvements in unit economics.

**The objective is not simply to increase night orders. It is to make night orders economically sustainable.**

---

## 7. AI Judgment — M7

AI tools were used as development and analytical assistance, not as a substitute for independent verification.

The project documents:

- Where AI assisted with coding and analysis.
- How generated SQL and analytical outputs were checked.
- How calculations were validated against the underlying datasets.
- A concrete example of an AI-generated mistake and how it was identified and corrected.

The goal is transparency, reproducibility and the ability to explain and defend the final analytical decisions.

---

## Bonus Analyses

The project includes three additional components beyond the mandatory M1–M7 requirements.

### Bonus 1 — Daytime Halo vs. Cannibalization

Evaluates whether the experiment groups experienced changes in daytime ordering behavior after the night-service launch.

The analysis uses an adjusted customer-level approach with pre-launch daytime behavior and city effects.

Key findings:

- Adjusted daytime order effect: approximately +0.0366 orders per assigned user; p = 0.130.
- Adjusted daytime contribution-margin effect: approximately +₹6.10 per assigned user; p = 0.0184.

The results suggest a positive daytime contribution-margin effect, but the adjusted daytime order effect is not statistically significant at conventional thresholds.

Descriptive comparisons between night adopters and non-adopters are treated separately from causal experiment estimates.

### Bonus 2 — Four-Week Night Demand Forecast

The forecasting component estimates upcoming night-order demand and contribution-margin trends.

| Forecast Detail | Result |
|---|---:|
| Selected Method | Recent 7-Day Mean |
| Historical Nights | 57 |
| Historical Night Orders | 29,343 |
| Backtest WAPE | 3.29% |
| Forecast Horizon | 28 Days |
| Forecast Night Orders | 12,156 |
| Forecast Contribution Margin | -₹4,30,991 |

The forecast includes an approximate 95% order prediction interval of 11,918–12,377 orders.

The interval is based on pooled historical residuals and should be interpreted as an approximate uncertainty estimate, not a guarantee.

The forecast provides decision support for operational planning while highlighting the financial implications of continuing current night operations.

### Bonus 3 — Ask the Data

A natural-language analytics feature is integrated into the Streamlit dashboard.

It allows users to ask supported business questions and inspect validated SQL results.

Further details are provided in the section below.

---

## Ask the Data — Natural Language Analytics

The dashboard includes an **Ask the Data** assistant that connects business questions with analytical SQL.

### How It Works

1. The user enters a business question.
2. The application processes the question using the available query mode.
3. Generated SQL is validated before execution.
4. Only approved read-only queries are executed.
5. Results are displayed in a structured format.
6. Users can inspect generated SQL and export results.

### Safety and Reliability

- SELECT/WITH-only SQL validation.
- Approved analytical table access.
- SQL parsing and validation using SQLGlot.
- Query row limits.
- Restricted DuckDB execution environment.
- Offline fallback for supported question patterns.
- Automated tests for validation and fallback behavior.

### Offline Fallback

The assistant supports predefined analytical question patterns when an external AI service is unavailable.

This allows supported demonstrations to remain functional without an active AI API connection.

**Limitation:** Offline fallback supports defined question patterns. It does not guarantee that every arbitrary natural-language question can be answered.

---

## Technology Stack

| Technology | Role |
|---|---|
| Python | Data processing and application logic |
| Pandas | Data cleaning and transformation |
| DuckDB | Analytical SQL execution |
| SQL | Reproducible business analysis |
| SciPy | Statistical testing |
| Statsmodels | Statistical analysis |
| Plotly | Interactive visualizations |
| Streamlit | Analytics application |
| SQLGlot | SQL parsing and validation |
| ReportLab | PDF report generation |
| Unittest | Automated testing |
| Git & GitHub | Version control |

---

## Repository Structure

The project is organized into data preparation, analytical modules, dashboard delivery,
experiment evaluation, and reporting components.

```text
zippto-night-owl-analytics/
│
├── app.py
│
├── dashboard/
├── docs/
├── notebooks/
│
├── src/
│   ├── clean_data.py
│   ├── audit_raw_data.py
│   ├── unit_economics.py
│   ├── run_business_questions.py
│   ├── analyze_experiment_impact.py
│   ├── analyze_experiment_randomization.py
│   ├── analyze_daytime_halo.py
│   ├── forecast_night_demand.py
│   └── ask_the_data.py
│
├── tests/
│   └── test_ask_the_data.py
│
├── data/
│   ├── raw/
│   └── clean/
│
├── sql/
│   └── business_questions.sql
│
├── reports/
│   ├── audit/
│   ├── bonus1/
│   ├── bonus2/
│   ├── m2/
│   ├── m3/
│   ├── m4/
│   ├── m6/
│   ├── m7/
│   └── submission/
│       └── zippto_night_owl_final_report.pdf
│
├── requirements.txt
├── .gitignore
└── README.md

---

## Reproducibility and Validation

Reproducibility is a core part of the project.

The analysis is supported by:

- Saved cleaned analytical datasets.
- Reproducible SQL queries for the twelve business questions.
- Exported result tables for major analytical components.
- Audit and reconciliation outputs.
- Statistical experiment result files.
- Forecast outputs and backtesting results.
- Automated tests for the Ask the Data functionality.

### Validation Principles

1. Calculate business metrics from the underlying datasets rather than manually entering conclusions.
2. Check data transformations through row counts and reconciliation outputs.
3. Validate SQL before executing analytical queries.
4. Consider baseline imbalance when interpreting experiment results.
5. Include fixed costs even for zero-order store-nights.
6. Treat forecasts as estimates and document uncertainty.
7. Keep AI-generated outputs subject to independent verification.

### Useful Local Validation Commands

```powershell
python --version
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

---

## Run Locally

### Prerequisites

- Python 3.12 or a compatible version.
- Git.
- pip.

### 1. Clone the Repository

```bash
git clone https://github.com/omkar31com/zippto-night-owl-analytics.git
```

### 2. Open the Project Directory

```bash
cd zippto-night-owl-analytics
```

### 3. Create a Virtual Environment

**Windows PowerShell**

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 4. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Run the Dashboard

```bash
streamlit run app.py
```

The application will usually be available at:

```text
http://localhost:8501
```

### 6. Run Automated Tests

```bash
python -m unittest discover -s tests -v
```

---

## Security and Configuration

The Ask the Data feature can use an external AI API when valid credentials and service availability are configured.

For security:

- Store API credentials in environment variables or Streamlit secrets.
- Never commit API keys or private credentials.
- Do not expose credentials in source code.
- Validate SQL before execution.
- Restrict query access to approved analytical tables.
- Use offline fallback when the external AI service is unavailable.

The application is an analytical decision-support tool, not a production order-management or dispatch system.

---

## Limitations and Future Improvements

A responsible business recommendation should acknowledge the limitations of the analysis.

### Current Analytical Limitations

- Pre-launch treatment-control imbalance can affect experiment interpretation.
- Increased order frequency does not necessarily imply increased profitability.
- Fixed night-store overhead must include zero-order store-nights.
- Results depend on the supplied cost assumptions and cleaned data.
- Forecasts are estimates and are subject to uncertainty.
- Overall averages may conceal differences between cities and individual stores.
- Offline natural-language fallback supports predefined question patterns rather than unrestricted queries.

### Potential Future Improvements

1. **Store-Level Optimization:** Identify stores and operating windows with the strongest potential for positive contribution margin.
2. **Dynamic Operating Decisions:** Evaluate whether night operating hours should vary by demand and store economics.
3. **Basket Economics:** Investigate ways to improve basket value and contribution margin without relying exclusively on discounts.
4. **Forecast Monitoring:** Compare actual demand against forecasts as new operating data becomes available.
5. **Experiment Design:** Improve baseline balance and measurement before running future promotional experiments.
6. **AI Analytics Expansion:** Add more validated question patterns and analytical coverage while preserving read-only execution.

These are potential next steps, not claims that the features are already implemented.

---

## Final Business Takeaway

> **Night-time demand is an opportunity. Profitable demand is the objective.**

The analysis demonstrates why Zippto should not evaluate its night-delivery strategy using order growth or GMV in isolation.

A sustainable strategy requires:

- Stronger basket economics.
- Better delivery-cost control.
- Store-level profitability monitoring.
- Careful promotion evaluation.
- Customer-level contribution-margin measurement.
- Evidence-based expansion decisions.

The recommended direction is a **CONDITIONAL PIVOT**: retain the night-delivery opportunity, but make further expansion dependent on measurable improvements in unit economics.

---

## Author

**Omkar Shelke**

AccioJob India AI Open 2026 — Round 2
Data Analyst (Gen AI) Track

- **GitHub Profile:** [omkar31com](https://github.com/omkar31com)
- **Project Repository:** [Zippto Night Owl Analytics](https://github.com/omkar31com/zippto-night-owl-analytics)
- **Live Dashboard:** [Open Streamlit Dashboard](https://zippto-night-owl-analytics-3gvazxly62yghmbabsdx7e.streamlit.app/)
- **Final Report:** [View 16-Page PDF](https://github.com/omkar31com/zippto-night-owl-analytics/blob/main/reports/submission/zippto_night_owl_final_report.pdf)

---

<div align="center">

**Built with Python · SQL · DuckDB · Pandas · Plotly · Streamlit**

*Turning late-night order data into evidence-based business decisions.*

</div>
