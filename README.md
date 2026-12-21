# 🌙 Midnight Metrics

### Zippto Night Owl — Are Late-Night Orders Making or Losing Money?

**India AI Open 2026 | Round 2 | Data Analyst — GenAI**

Developed by **Janani G**

---

## Project Overview

Midnight Metrics is an end-to-end business intelligence and AI-powered analytical platform designed to evaluate the financial sustainability of Zippto's late-night delivery operations.

The project combines data engineering, SQL analytics, unit economics, statistical experimentation, machine learning forecasting and generative AI to deliver evidence-based business recommendations.

**Central business question:** Should Zippto expand, optimize or reconsider its late-night delivery strategy?

## Key Business Findings

| Metric | Result |
|---|---:|
| Raw order records | 340,249 |
| Cleaned delivered orders | 316,981 |
| Post-launch delivered orders | 173,726 |
| Post-launch night orders | 29,343 |
| Night order share | 16.89% |
| Day contribution per order | ₹97.17 |
| Night contribution per order | −₹21.52 |
| Total night contribution | −₹6,31,513 |
| Free-delivery demand lift | 14.85% |
| Incremental total contribution from treatment, excluding shared night fixed costs | −₹1,57,497 |
| Daily night break-even target | 756 orders |

### Executive Recommendation

**Do not expand blanket free delivery under the existing cost structure.**

Although free delivery increases night demand, the experiment indicates negative incremental contribution. Zippto should evaluate targeted promotions, minimum basket-value requirements, city-specific pricing and operating-cost optimization before expanding night operations.

## Core Modules

| Module | Implementation |
|---|---|
| M1 — Data Quality | Duplicate removal, timestamp normalization, city standardization and refund reconciliation |
| M2 — Unit Economics | Revenue, variable costs, fixed-cost allocation and contribution margin |
| M3 — Business Analytics | Twelve business questions answered using DuckDB SQL |
| M4 — Experiment Analysis | Customer-level intent-to-treat analysis, hypothesis testing and confidence intervals |
| M5 — Dashboard | Interactive Streamlit and Plotly visualizations |
| M6 — CFO Decision Memo | Financial recommendations and break-even strategy |
| M7 — AI Judgment | AI usage disclosure, validation, corrective actions and limitations |

## Bonus Features

### 1. Customer Intelligence

Analyzes daytime customer behaviour, cross-period purchasing patterns and experiment spillover effects.

| Customer segment | Customers |
|---|---:|
| Day Only | 28,612 |
| Day and Night | 7,740 |
| Night Only | 1,228 |
| Inactive | 4,420 |

The analysis found no statistically significant daytime spillover effects in the tested metrics. This does not establish that such effects are absent.

### 2. Four-Week Demand Forecasting

Three forecasting approaches were evaluated using chronological validation.

| Model | MAE | RMSE | WAPE |
|---|---:|---:|---:|
| Ridge Regression | 13.54 | 21.61 | 2.67% |
| Random Forest | 16.60 | 24.07 | 3.27% |
| Seasonal Naive | 19.36 | 27.33 | 3.81% |

**Selected model:** Ridge Regression

- Forecast horizon: 28 days following the dataset cutoff.
- Forecast night orders: 13,851.
- Estimated contribution: −₹3,55,723.
- Daily break-even target: 756 night orders.

Forecasts are conditional estimates, not observed outcomes.

### 3. Ask Your Data AI

An evidence-grounded GenAI chatbot that answers business questions using generated analytical reports.

Features:

- Groq API integration.
- 18 analytical evidence sources.
- Keyword-based relevance retrieval.
- Context-budget optimization.
- Financial and statistical interpretation guardrails.
- Deterministic break-even retrieval.
- Source filename citations.
- Basic credential protection.

The chatbot retrieves analytical reports rather than executing live SQL queries. Generative interpretations require verification against the underlying evidence.

## Technology Stack

| Layer | Technology |
|---|---|
| Programming | Python |
| Data processing | Pandas, NumPy, PyArrow |
| SQL analytics | DuckDB |
| Statistical analysis | SciPy |
| Machine learning | Scikit-learn |
| Dashboard | Streamlit |
| Visualization | Plotly |
| Generative AI | Groq, GPT-OSS-120B |
| Configuration | Python-dotenv |
| Version control | Git, GitHub |

## System Architecture

```mermaid
flowchart TD
    A[Raw Zippto Dataset] --> B[Data Cleaning and Validation]
    B --> C[Processed Parquet Data]
    C --> D[Unit Economics]
    D --> E[DuckDB Business Analytics]
    D --> F[Experiment Analysis]
    D --> G[Customer Intelligence]
    D --> H[Demand Forecasting]
    E --> I[Analytical Reports]
    F --> I
    G --> I
    H --> I
    I --> J[Evidence-Grounded GenAI Chatbot]
    D --> K[Streamlit Dashboard]
    I --> K
    J --> K
    I --> L[CFO Decision Memo]
```

## Dashboard Pages

1. Executive Overview
2. Unit Economics
3. City Intelligence
4. Demand & Operations
5. Experiment Analysis
6. Business Decisions
7. Customer Intelligence
8. Demand Forecasting
9. Ask Your Data AI

Historical dashboard filters apply to the relevant operational pages. Experiment, forecast and customer intelligence reports use their explicitly defined analytical scopes.

## Repository Structure

```text
Midnight-Metrics/
├── .streamlit/
│   └── config.toml
├── dashboard/
│   └── app.py
├── data/
│   ├── raw/
│   └── processed/
├── reports/
│   ├── ai_judgment.md
│   ├── business_answers.csv
│   ├── business_answers.md
│   ├── cfo_decision_memo.md
│   ├── daytime_customer_analysis.md
│   ├── demand_forecasting_report.md
│   └── Analytical CSV and JSON reports
├── sql/
│   └── business_questions.sql
├── src/
│   ├── ai_chatbot.py
│   ├── business_questions.py
│   ├── data_audit.py
│   ├── data_cleaning.py
│   ├── daytime_analysis.py
│   ├── demand_forecasting.py
│   ├── experiment_analysis.py
│   └── unit_economics.py
├── .gitignore
├── requirements.txt
└── README.md
```

Raw and processed data directories are excluded from version control and must be populated locally.

## Installation and Reproduction

### 1. Clone the repository

```bash
git clone https://github.com/Jaan2124/Midnight-Metrics.git
cd Midnight-Metrics
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate on Windows CMD:

```cmd
.venv\Scripts\activate
```

Activate on Linux or macOS:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Prepare the dataset

Obtain the official Zippto Night Owl v1.1 dataset supplied for India AI Open Round 2.

Extract the dataset into `data/raw/`.

Required analytical inputs:

- orders.csv
- customers.csv
- stores.csv
- riders.csv
- experiment_assignment.csv
- cost_sheet.json
- cost_rider_by_hour.csv

The dataset documentation and questions.md provide the analytical definitions.

### 5. Execute the analytical pipeline

Run the following commands sequentially:

```bash
python src/data_cleaning.py
python src/unit_economics.py
python src/business_questions.py
python src/experiment_analysis.py
python src/daytime_analysis.py
python src/demand_forecasting.py
```

These scripts generate processed datasets and analytical reports.

### 6. Configure the GenAI chatbot

Obtain a Groq API key from:

https://console.groq.com/keys

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_api_key_here
```

Never commit or publicly disclose the actual API key.

The API key is required for generative chatbot responses, not the conventional analytical pipeline.

### 7. Launch the dashboard

```bash
streamlit run dashboard/app.py
```

Open:

http://localhost:8501

### 8. Run the standalone chatbot

```bash
python src/ai_chatbot.py
```

Example questions:

- How many delivered orders are in the dataset?
- Which city has the worst night contribution margin per order?
- Did free delivery improve profitability?
- What is the four-week demand forecast?
- How many night orders per day are needed to break even?

## Analytical Definitions

- Night: 00:00 to before 04:00 IST.
- Day: All remaining hours.
- Historical dataset: 3 August to 22 November 2026.
- Night launch: 28 September 2026.
- Net revenue: 22% of (GMV − discount) + delivery fee.
- Contribution margin: Net revenue minus applicable operating costs.
- Refund rate: Refunded GMV divided by gross GMV.

## Evidence and Documentation

- [Data Quality Audit](reports/data_quality_audit.json)
- [Unit Economics Summary](reports/unit_economics_summary.csv)
- [Business Questions and Answers](reports/business_answers.md)
- [DuckDB SQL Queries](sql/business_questions.sql)
- [Experiment Analysis](reports/experiment_analysis.json)
- [Statistical Test Results](reports/experiment_statistical_tests.csv)
- [CFO Decision Memo](reports/cfo_decision_memo.md)
- [AI Judgment and Responsible AI Usage](reports/ai_judgment.md)
- [Daytime Customer Analysis](reports/daytime_customer_analysis.md)
- [Demand Forecasting Report](reports/demand_forecasting_report.md)

## Validation and Limitations

The analytical scripts were executed locally, and their reported outputs were inspected.

Validation included duplicate detection, refund reconciliation, experiment population checks, fixed-cost reconciliation, chronological forecast validation and representative chatbot tests.

Important limitations:

- The experiment allocation ratio assumes a 50:50 split.
- Secondary statistical tests are exploratory.
- Forecast evaluation uses a limited historical period and a single chronological validation split.
- Break-even calculations assume stable fixed costs and variable contribution.
- Generative AI may misinterpret analytical metrics.
- Basic credential protection does not establish comprehensive security.
- Complete end-to-end and edge-case testing remains part of final validation.

## Responsible AI Disclosure

ChatGPT assisted with development planning, code generation, SQL, statistical methodology, debugging, dashboard implementation and documentation.

Analytical recommendations are based on the supplied dataset, implemented calculations and observed execution results rather than unsupported AI-generated claims.

Detailed AI errors, corrective actions and residual limitations are documented in the AI Judgment report.

## Author

**Janani G**

B.Tech — Artificial Intelligence and Data Science

Panimalar Engineering College, Chennai

GitHub: [Jaan2124](https://github.com/Jaan2124)

---

**Midnight Metrics — Turning late-night demand into measurable business decisions.**