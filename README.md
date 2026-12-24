<div align="center">

# 🌙 ZIPPTO NIGHT OWL ANALYTICS

### Are Late-Night Orders Making or Losing Money?

**AccioJob India AI Open — Round 2**  
**Data Analyst (Gen AI) Track**

[![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit)](https://streamlit.io/)
[![DuckDB](https://img.shields.io/badge/DuckDB-Analytics-yellow)](https://duckdb.org/)
[![Plotly](https://img.shields.io/badge/Plotly-Visualization-3F4F75?logo=plotly)](https://plotly.com/)

**[🚀 LIVE DASHBOARD](https://zippto-night-owl-analytics-3gvazxly62yghmbabsdx7e.streamlit.app/)**  
**[📂 GITHUB REPOSITORY](https://github.com/omkar31com/zippto-night-owl-analytics)**

</div>

---

## 1. Executive Overview

Zippto, a 10-minute grocery delivery platform, introduced midnight-to-4 AM delivery across four cities on **28 September 2026**.

To evaluate the opportunity, a randomized delivery-fee experiment was conducted. Approximately half of assigned customers received free delivery, while the remaining customers formed the control group.

The central business question:

> **Are late-night orders generating sustainable contribution margin, or are they destroying value despite creating additional demand?**

This project analyzes order-level economics, operational performance, data quality, and experiment outcomes to develop an evidence-based business recommendation.

### Executive Recommendation

# CONDITIONAL PIVOT

Night-time demand represents a potential growth opportunity, but demand and order frequency alone are insufficient evidence of profitability.

Zippto should focus on improving unit economics and evaluating expansion at the store and city level before committing to broader night operations.

---

## 2. Business Context

| Business Detail | Description |
|---|---|
| Business | Zippto — 10-minute grocery delivery |
| Analysis | Night Owl Analytics |
| Cities | Bengaluru, Mumbai, Gurugram, Hyderabad |
| Launch Date | 28 September 2026 |
| Night Delivery Window | 00:00–03:59 IST |
| Experiment | Free Delivery vs. Control |
| Dataset Period | 3 August–23 November 2026 |
| Analysis Type | Data Quality, Unit Economics, A/B Testing, Dashboard Analytics |

### Business Objectives

1. Determine whether night orders are profitable.
2. Identify city-wise and hour-wise performance differences.
3. Understand the impact of free delivery on customer behavior.
4. Measure contribution margin per assigned customer.
5. Evaluate operational costs and fixed store overhead.
6. Provide an actionable recommendation for business leadership.

---

## 3. Project Methodology

The analysis follows a structured workflow:

1. **Data Audit:** Inspect source files and identify data-quality issues.
2. **Data Cleaning:** Resolve duplicates, timezone inconsistencies, invalid records, and city-name variations.
3. **Unit Economics:** Calculate net revenue, variable costs, fixed night-store overhead, and contribution margin.
4. **Business Analysis:** Answer the twelve required business questions using reproducible SQL.
5. **Experiment Evaluation:** Assess randomization, customer behavior, and contribution-margin impact.
6. **Dashboard Development:** Build an interactive Streamlit analytics application.
7. **AI Judgment:** Document AI assistance, verification, and limitations.
8. **Business Recommendation:** Translate analytical findings into a CFO-level decision.

---

## 4. Data Quality & Cleaning — M1

The original dataset contained approximately 340,000 order records and multiple supporting business datasets.

The raw order-data audit identified **340,249 rows**.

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

### Data Quality Issues Addressed

| Issue | Finding / Treatment |
|---|---|
| Exact Duplicate Rows | 1,133 exact duplicate rows identified |
| Repeated Order IDs | 7,404 repeated rows across 3,702 order-ID groups |
| Conflicting Order Versions | 2,569 groups required conflict-aware resolution |
| Test Orders | 900 test orders excluded |
| Mixed Timezones | 102,224 UTC rows normalized to IST |
| City Variations | 13 raw city values standardized to four cities |
| Refund Records | 10,086 raw refund rows resolved into 10,005 unique refund events |

### Cleaning Principles

- Normalize timestamps to IST before deriving business dates and hour bands.
- Distinguish exact duplicate rows from repeated order IDs.
- Resolve conflicting order versions using documented deduplication logic.
- Standardize city names before aggregating results.
- Separate refund events from delivered-order records.
- Exclude internal test and QA records from business metrics.

The analysis uses cleaned, valid delivered orders for business questions and unit-economics calculations.

---

## 5. Business Definitions

Consistent definitions are applied throughout the analysis.

| Term | Definition |
|---|---|
| Night Order | Order placed between 00:00:00 and 03:59:59 IST |
| Day Order | Order placed between 04:00:00 and 23:59:59 IST |
| Since Launch | Orders placed on or after 28 September 2026, 00:00 IST |
| Valid Business Order | Cleaned, delivered, deduplicated, non-test order |
| Treatment Group | Customers assigned to `free_delivery` |
| Control Group | Customers assigned to `control` |

All UTC timestamps are converted to IST before applying these definitions.

---

## 6. Unit Economics & Contribution Margin — M2

The central objective of the unit-economics analysis is to understand whether late-night demand creates positive or negative contribution margin.

### Net Revenue Formula

```text
Net Revenue = 0.22 × (GMV − Discount) + Delivery Fee
```

### Contribution Margin Formula

```text
Contribution Margin =
    Net Revenue
    − Rider Cost
    − Packaging Cost
    − Allocated Night Store Cost
```

### Cost Assumptions

| Cost Component | Business Assumption |
|---|---:|
| Gross Margin on Goods | 22% |
| Packaging Cost | ₹7 per order |
| Rider Cost — 00:00–03:59 IST | ₹58 per order |
| Rider Cost — 04:00–05:59 IST | ₹42 per order |
| Rider Cost — 06:00–21:59 IST | ₹34 per order |
| Rider Cost — 22:00–23:59 IST | ₹42 per order |
| Night Store Overhead | ₹2,300 per night-enabled store per calendar night |

### Critical Store-Overhead Treatment

Night-store overhead is a fixed store-night cost, not an order-level cost.

The analysis accounts for every night-enabled store and every calendar night since launch, including nights with zero orders.

The allocation methodology:

1. Identify night-enabled stores.
2. Generate the complete calendar of launch nights.
3. Aggregate orders by store and night date.
4. Create the complete store-night grid.
5. Include zero-order store-nights.
6. Allocate the fixed overhead correctly before calculating contribution margin.

This prevents fixed operating costs from being understated when a store receives no orders on a particular night.

### Night Operations Snapshot

| Metric | Result |
|---|---:|
| Post-Launch Delivered Orders | 173,726 |
| Night Orders | 29,343 |
| Night Share of Delivered Orders | 16.89% |
| Night-Enabled Stores | 16 |
| Calendar Nights Analyzed | 57 |
| Store-Nights Evaluated | 912 |
| Total Night Store Overhead | ₹20,97,600 |
| Day Average Order Value | ₹575.30 |
| Night Average Order Value | ₹475.08 |
| Day On-Time Delivery | 66.58% |
| Night On-Time Delivery | 80.31% |

### Key Finding

Night orders have a lower average order value than day orders.

Although night delivery demonstrates a higher on-time delivery rate in the analyzed data, operational performance alone does not establish financial sustainability.

The contribution-margin analysis indicates that night operations are economically challenging under the supplied cost assumptions.

---

## 7. Twelve Business Questions — M3

The project includes the twelve required business questions, with analytical answers supported by reproducible SQL.

The SQL work is designed to make the analysis transparent and repeatable.

The questions cover business performance, customer behavior, order patterns, city comparisons, operational metrics, and night-delivery economics.

**The corresponding SQL queries and answer table are maintained in the project deliverables.**

---

## 8. Experiment Analysis — M4

The free-delivery experiment evaluates whether removing the delivery fee improves customer behavior and creates incremental business value.

The analysis compares assigned customers in the treatment and control groups.

### Experiment Assignment

| Group | Assigned Customers |
|---|---:|
| Free Delivery | 21,098 |
| Control | 20,902 |

### Randomization Checks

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

### Key Experiment Findings

- Treatment customers generated approximately 3.17% more orders per assigned user.
- Treatment customers had lower contribution margin per assigned user.
- The adjusted contribution-margin difference was **-₹10.06 per assigned user**.
- The adjusted result had a p-value of **0.0012**.

### Business Interpretation

Free delivery appears to encourage additional ordering activity, but increased order frequency does not automatically translate into improved profitability.

The experiment should be evaluated using customer-level contribution margin rather than order volume alone.

The pre-launch imbalance is an important limitation, and the analysis accounts for baseline differences when estimating adjusted effects.

### Statistical Approach

The experiment analysis includes:

- Sample Ratio Mismatch testing.
- Pre-launch baseline-balance assessment.
- Customer-level outcome comparisons.
- Adjusted treatment-effect analysis.
- Confidence-interval and significance evaluation.
- Bootstrap and permutation-based analysis.
- Launch-week analysis to examine novelty effects.

---

## 9. Interactive Dashboard — M5

The project includes a live Streamlit dashboard for interactive business analysis.

<div align="center">

### Explore the Live Dashboard

**[🚀 OPEN ZIPPTO NIGHT OWL ANALYTICS](https://zippto-night-owl-analytics-3gvazxly62yghmbabsdx7e.streamlit.app/)**

</div>

### Dashboard KPIs

- Total Orders
- Gross Merchandise Value (GMV)
- Average Order Value (AOV)
- Contribution Margin per Order
- Repeat Customer Rate
- On-Time Delivery Rate

### Interactive Filters

| Filter | Function |
|---|---|
| City | Compare individual cities |
| Hour Band | Analyze different operating hours |
| Week | Explore performance over time |
| Experiment Group | Compare treatment and control |

### Dashboard Capabilities

- City-wise performance analysis.
- Day versus night comparisons.
- Hourly order trends.
- Contribution-margin analysis.
- Experiment treatment-control comparisons.
- Interactive visualizations.
- Detailed analytical tables.
- CSV data export.

The dashboard is designed to help business stakeholders explore performance without needing to execute SQL manually.

---

## 10. Ask the Data — Natural Language Analytics

The dashboard includes an **Ask the Data** feature that allows users to enter business questions and explore supported analytical datasets.

### How It Works

1. The user enters a business question.
2. The application processes the question using the available query mode.
3. SQL is validated before execution.
4. Approved read-only queries are executed against analytical datasets.
5. Results are displayed in a structured format.
6. Users can inspect the generated SQL and export results.

### Safety & Reliability

- Read-only SQL execution.
- SQL validation before execution.
- Approved dataset access.
- Row limits.
- Offline fallback for supported questions.
- Graceful handling of unavailable AI services.
- Automated tests for query validation and fallback behavior.

### Offline Fallback

The feature supports predefined analytical question patterns when an external AI service is unavailable.

This keeps supported demonstrations functional without requiring an active AI API connection.

**Limitation:** Offline fallback supports defined question patterns. It does not guarantee that every arbitrary natural-language question can be answered.

---

## 11. CFO Decision Memo — M6

The project includes a one-page executive memo with the decision:

# CONDITIONAL PIVOT

The recommendation is based on three broad findings:

1. **Night demand exists:** Night orders account for approximately 16.89% of post-launch delivered orders.
2. **Unit economics require improvement:** Night operations face lower average order values and substantial fixed store-night overhead.
3. **Free delivery has a trade-off:** Order frequency improves, but adjusted contribution margin per assigned customer is lower in the treatment group.

### Recommended Business Direction

- Avoid unconditional expansion of night operations.
- Evaluate profitability at the store and city level.
- Improve basket economics and operating efficiency.
- Monitor fixed overhead and rider costs.
- Evaluate promotions using incremental contribution margin.
- Reassess expansion after measurable unit-economic improvements.

---

## 12. AI Judgment — M7

AI tools were used as development and analytical assistance, not as a substitute for verification.

The project documents:

- Where AI assisted with coding and analysis.
- How generated SQL and analytical outputs were checked.
- How calculations were validated against the underlying datasets.
- A concrete example of an AI-generated mistake and how it was identified and corrected.

The purpose is to maintain transparency and ensure that the final analysis can be explained and defended.

---

## 13. Bonus Analysis

The project also addresses additional analytical opportunities.

### Daytime Halo vs. Cannibalization

Evaluates whether customers associated with night operations change their daytime ordering behavior after launch.

The objective is to distinguish genuinely incremental customer activity from a shift in existing demand.

### Four-Week Night Demand Forecast

Includes a forecasting component to estimate upcoming night-order demand and contribution-margin trends.

Forecasts are decision-support estimates and should not be interpreted as guaranteed future outcomes.

### Ask the Data

An interactive natural-language analytics feature is integrated into the dashboard with read-only query validation and offline fallback support.

---

## 14. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data processing and application logic |
| Pandas | Data cleaning and transformation |
| DuckDB | Analytical SQL execution |
| SQL | Reproducible business analysis |
| SciPy | Statistical testing |
| Statsmodels | Statistical analysis |
| Plotly | Interactive visualizations |
| Streamlit | Analytics dashboard |
| Unittest | Automated testing |
| Git & GitHub | Version control |

---

## 15. Repository Structure

The principal project components are organized as follows:

```text
zippto-night-owl-analytics/
│
├── app.py
│
├── src/
│   └── ask_the_data.py
│
├── tests/
│   └── test_ask_the_data.py
│
├── data/
│   └── clean/
│
├── reports/
│   └── m7/
│       └── ai_judgment.md
│
├── requirements.txt
├── .gitignore
└── README.md
```

The repository also contains the project's analysis scripts, SQL queries, and report deliverables.

Raw source data is excluded from version control where required. The application uses the cleaned analytical datasets.

---

## 16. Run the Project Locally

### Prerequisites

- Python 3.12 or compatible version.
- Git.
- pip.

### Step 1 — Clone the Repository

```bash
git clone https://github.com/omkar31com/zippto-night-owl-analytics.git
```

### Step 2 — Open the Project Directory

```bash
cd zippto-night-owl-analytics
```

### Step 3 — Create a Virtual Environment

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

### Step 4 — Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 5 — Run the Dashboard

```bash
streamlit run app.py
```

The application will usually be available at:

```text
http://localhost:8501
```

### Step 6 — Run Automated Tests

```bash
python -m unittest discover -s tests -v
```

---

## 17. API Configuration & Security

The Ask the Data feature can use an external AI API when valid credentials and service availability are configured.

For security:

- Store API credentials in environment variables or Streamlit secrets.
- Never commit API keys or private credentials.
- Do not expose credentials in source code.
- Use the offline fallback when the external AI service is unavailable.

The application is an analytical decision-support tool, not a production order-management or dispatch system.

---

## 18. Analytical Limitations

The findings should be interpreted with the following considerations:

- Pre-launch treatment-control imbalance can affect experiment interpretation.
- Increased order frequency does not necessarily indicate increased profitability.
- Fixed night-store overhead must include zero-order store-nights.
- Results depend on the supplied cost assumptions and cleaned data.
- Forecasts are estimates, not guarantees.
- Store-level and city-level economics may differ from overall averages.
- Operational expansion should be based on sustained contribution-margin improvement.

---

## 19. Final Business Takeaway

**Night-time demand is an opportunity. Profitable demand is the objective.**

The analysis shows why Zippto should not evaluate its night-delivery strategy using order growth or GMV in isolation.

A sustainable strategy requires:

- Stronger basket economics.
- Better delivery-cost control.
- Store-level profitability monitoring.
- Careful promotion evaluation.
- Customer-level contribution-margin measurement.
- Evidence-based expansion decisions.

The recommended direction is a **CONDITIONAL PIVOT**: retain the night-delivery opportunity, but make further expansion dependent on measurable improvements in unit economics.

---

## 20. Author

**Omkar Shelke**

AccioJob India AI Open — Round 2  
Data Analyst (Gen AI) Track

**Project:** Zippto Night Owl Analytics

- **GitHub:** [omkar31com](https://github.com/omkar31com)
- **Repository:** [Zippto Night Owl Analytics](https://github.com/omkar31com/zippto-night-owl-analytics)
- **Live Dashboard:** [Open Streamlit Dashboard](https://zippto-night-owl-analytics-3gvazxly62yghmbabsdx7e.streamlit.app/)

---

<div align="center">

**Built with Python · SQL · DuckDB · Plotly · Streamlit**

*Turning late-night order data into business decisions.*

</div>