# Midnight Metrics

### Zippto Night Owl — Are late-night orders making or losing money?

**India AI Open 2026 · Round 2 · Data Analyst (Gen AI)**  
**Developed by Janani G**

[Live interactive dashboard](https://midnight-metrics-v6yvrh7g8u58mndfsuvbg2.streamlit.app/) · [Final report (PDF)](reports/Midnight_Metrics_Final_Report.pdf) · [12 SQL answers](reports/business_answers.csv) · [CFO decision memo](reports/cfo_decision_memo.md)

Midnight Metrics combines reproducible data cleaning, financial analysis, SQL, customer-level experimentation, demand forecasting and evidence-grounded generative AI to evaluate Zippto's late-night delivery business. The interactive dashboard is publicly deployed on Streamlit Community Cloud and was checked on 26 December 2026 without requiring a viewer login.

## Executive decision

**Retain night delivery selectively, improve unit economics and do not expand blanket free delivery under the observed operating model.**

| Business finding | Evidence |
|---|---:|
| Delivered orders — entire cleaned dataset | 316,981 |
| Delivered orders — since launch | 173,726 |
| Night orders — since launch | 29,343 (16.89%) |
| Day contribution per order | ₹97.17 |
| Night contribution per order | −₹21.52 |
| Total night contribution | −₹6,31,513.43 |
| Free-delivery demand lift | +14.85% |
| Estimated incremental combined contribution, excluding shared night fixed costs | −₹1,57,497.20 |
| Night break-even target under unchanged costs | 756 orders/day |

Demand alone is not profitability. Night orders generate positive variable contribution of approximately ₹48.71 per order, but 16 enabled stores incur ₹36,800 of shared night fixed costs per operating day. The free-delivery offer increased night orders per assigned customer while reducing incremental contribution. The proposed strategy is to test targeted fees, minimum basket-value thresholds and city-specific store and rider economics before expansion.

## Requirement coverage

| Brief requirement | Implementation and evidence |
|---|---|
| M1 · Data quality | [Cleaning script](src/data_cleaning.py), [audit](reports/data_quality_audit.json) |
| M2 · Unit economics by city and hour band | [Unit economics](src/unit_economics.py), [hour-band analysis](src/hourly_profitability.py), [city–hour-band report](reports/city_hour_band_profitability.csv), [SQL](sql/hourly_profitability.sql) |
| M3 · Twelve business questions | [Answer table with SQL](reports/business_answers.csv), [readable answers](reports/business_answers.md), [DuckDB queries](sql/business_questions.sql) |
| M4 · Experiment readout | [Intent-to-treat analysis](src/experiment_analysis.py), [enhanced balance, AOV and novelty analysis](src/experiment_enhancements.py), [methodology](reports/experiment_methodology.md) |
| M5 · Dashboard | [Streamlit application](dashboard/app.py), [public dashboard](https://midnight-metrics-v6yvrh7g8u58mndfsuvbg2.streamlit.app/) |
| M6 · CFO memo | [One-page decision memo (page 1 of PDF)](reports/Midnight_Metrics_Final_Report.pdf), [supporting memo](reports/cfo_decision_memo.md) |
| M7 · AI judgment | [Disclosure, validation, errors and corrective actions](reports/ai_judgment.md) |
| Bonus · Customer intelligence | [Daytime customer analysis](reports/daytime_customer_analysis.md) |
| Bonus · Four-week forecast | [Forecast report](reports/demand_forecasting_report.md), [forecast leakage audit](reports/forecast_leakage_audit.md) |
| Bonus · Ask the data | [Midnight Copilot](src/ai_chatbot.py), [chatbot validation](reports/chatbot_validation_report.md) |

## 1. Data quality and analytical definitions

The historical data spans 3 August–22 November 2026. The post-launch study spans 28 September–22 November 2026 (56 days). Night is defined as orders placed from **00:00 up to but excluding 04:00 IST**; all remaining hours are day. Financial metrics are in INR, and the business answers use cleaned delivered orders unless the question explicitly asks about raw records.

| Validation check | Observed count |
|---|---:|
| Raw order rows | 340,249 |
| Exact duplicate rows removed | 1,133 |
| Additional semantic duplicates removed after normalization | 2,558 |
| Total duplicate rows removed | 3,691 |
| Test orders removed | 911 |
| Raw rows stamped in UTC | 102,224 |
| UTC rows converted during cleaning | 101,790 |
| City spellings standardized | 102,007 |
| Cleaned transaction rows | 335,647 |
| Delivered orders | 316,981 |
| Refund rows matched to original orders | 10,005 |
| Cancelled orders | 8,661 |
| Remaining duplicate delivered IDs / unmatched refunds / invalid timestamps | 0 / 0 / 0 |

Refund rows are reconciled to original orders, not counted as additional delivered orders. Net GMV is gross GMV less refunded GMV. The refund rate uses refunded GMV divided by gross GMV, not the percentage of refunded orders. Under the supplied cost sheet, net revenue is `0.22 × (GMV − discount) + delivery fee`; refunds are represented separately in net GMV and do not directly enter this contribution formula.

## 2. Unit economics and profitability

```text
Gross GMV → Net sales after discounts → Gross margin on goods + delivery fees
          → Net revenue − rider and packaging costs → Variable contribution
          → Less allocated night store cost → Contribution margin
```

A complete calendar of 16 night-enabled stores × 56 nights produces 896 store-nights, including provision for zero-order store-nights. Total fixed cost is ₹20,60,800; allocated plus unallocated fixed costs reconcile to this amount. No zero-order store-nights occurred in this dataset. A zero-order cell has undefined per-order metrics, not an artificial zero margin.

| Post-launch measure | Day | Night |
|---|---:|---:|
| Delivered orders | 144,383 | 29,343 |
| Average order value (gross GMV) | ₹575.30 | ₹475.08 |
| Contribution per order | ₹97.17 | −₹21.52 |
| Total contribution | ₹1,40,30,313.76 | −₹6,31,513.43 |
| On-time delivery | 66.58% | 80.31% |
| Refunded GMV rate | 1.81% | 2.72% |

| City | Night orders | Night contribution per order |
|---|---:|---:|
| Bengaluru | 10,070 | −₹1.77 |
| Mumbai | 8,973 | −₹9.41 |
| Gurugram | 5,239 | −₹50.65 |
| Hyderabad | 5,061 | −₹52.14 |

All four cities and all four individual midnight hours have negative historical contribution per order. Bengaluru is closest to break-even. The 04:00–06:00 band contains no delivered orders. The hour-band, city–hour-band, individual-hour and weekday–hour reports reconcile to network-level contribution; their SQL and Python calculations were cross-checked.

## 3. Free-delivery experiment

The analysis retains all **42,000 assigned customers**, including customers with zero orders, using a customer-level intent-to-treat framework. It includes sample ratio mismatch, assignment integrity, baseline balance, city balance, conversion, frequency, AOV, contribution margin and weekly treatment effects.

| Measure | Control | Free delivery |
|---|---:|---:|
| Assigned customers | 20,902 | 21,098 |
| Night orders per assigned customer | 0.650129 | 0.746706 |
| Night conversion | 21.18% | 21.53% |
| Night AOV (ratio of total GMV to orders) | ₹474.54 | ₹475.54 |
| Night variable CM per assigned customer | ₹40.30 | ₹27.82 |
| Total CM per assigned customer, including historical fixed allocations | ₹326.13 | ₹311.97 |

- **Demand:** +0.0966 night orders per assigned customer (relative lift 14.85%; 95% CI for absolute effect: 0.0670–0.1262; p = 1.66 × 10⁻¹⁰).
- **Randomization checks:** no detected sample ratio mismatch at 5% under the assumed 50:50 split (p = 0.3389); measured pre-launch and city standardized differences were small (absolute SMD < 0.10). Balance checks do not prove valid randomization.
- **Conversion and AOV:** no statistically significant night conversion or night AOV differences were detected at 5%; this is not proof of no effects.
- **Profitability:** estimated incremental night variable contribution is −₹2.63 lakh. Estimated combined incremental contribution excluding shared night fixed costs is −₹1.57 lakh (per-assigned-user effect −₹7.47; 95% CI −₹13.77 to −₹1.16).
- **Treatment effect over time:** weekly order lift declined from +36.57% in week 1 to −0.03% in week 8. The customer-level early-versus-late test found a decline of −0.0119 orders per assigned user per week (p = 5.47 × 10⁻⁹). This is evidence of a declining treatment effect, consistent with novelty fading, not proof of a specific behavioral mechanism.

See [experiment methodology](reports/experiment_methodology.md), [statistical tests](reports/experiment_statistical_tests.csv), [AOV tests](reports/experiment_aov_tests.csv), [weekly effects](reports/experiment_weekly_effects.csv) and [novelty effect](reports/experiment_novelty_effect.csv).

## 4. Interactive dashboard

[**Open Midnight Metrics live**](https://midnight-metrics-v6yvrh7g8u58mndfsuvbg2.streamlit.app/)

Eight workspaces support decision-making:

1. **Executive Overview** — orders, gross and net GMV, AOV, contribution, repeat rate and on-time delivery.
2. **Profit DNA** — revenue-to-contribution waterfall and fixed-cost reconciliation.
3. **City Intelligence** — city/hour-band profitability and store drill-down.
4. **Demand & Operations** — hourly demand, delivery metrics and weekday × hour profitability.
5. **Experiment Verdict** — group outcomes, confidence intervals, baseline checks and weekly novelty effects.
6. **Business Decisions** — recommendations and all 12 SQL answers.
7. **Customer Intelligence** — segments and daytime spillover.
8. **Demand Forecasting** — model evaluation, four-week demand forecast and break-even sensitivity scenarios.

Operational pages use city, date range, hour band, experiment week and experiment group filters with a reset control. Full experiment, customer and forecasting outputs retain their documented analytical scopes and are labeled accordingly. **Midnight Copilot** is a floating assistant available on all eight pages. Charts and analytical tables support inspection and relevant CSV export.

## 5. Bonus analyses

### Daytime and cross-period customer intelligence

| Segment (assigned customer population) | Customers |
|---|---:|
| Day only | 28,612 |
| Day and night | 7,740 |
| Night only | 1,228 |
| Inactive | 4,420 |

Among 8,968 customers observed ordering at night, 7,740 also ordered during the day. Segment comparisons are descriptive. The experiment found no statistically significant daytime order or daytime contribution spillover in the tested outcomes; it does not establish that those effects are absent.

### Four-week night demand forecast

Candidate models were evaluated using a chronological 42-day training / 14-day validation split. Recursive prediction uses past information rather than future actual demand; selection uses validation MAE, followed by refitting the selected model on all 56 historical days.

| Model | MAE (orders) | RMSE (orders) | WAPE |
|---|---:|---:|---:|
| Ridge Regression | 13.54 | 21.61 | 2.67% |
| Random Forest | 16.60 | 24.07 | 3.27% |
| Seasonal Naive | 19.36 | 27.33 | 3.81% |

**Selected model: Ridge Regression.** Forecast horizon: 23 November–20 December 2026. Projected orders: **13,851** (approximately 495 per day). At historical cost assumptions, projected contribution is **−₹3,55,722.96**, below the 756 orders/day break-even threshold. These are estimates from the dataset cutoff, not observed results or guaranteed outcomes.

### Midnight Copilot — evidence-grounded GenAI

- Retrieves relevant material from approved CSV, JSON and Markdown analytical reports within a context budget.
- Uses current dashboard aggregates, selected city/date/hour/week/group context and explicit accounting definitions when relevant.
- Answers concise business questions with evidence filenames; deterministic logic handles selected fixed calculations and security refusals.
- Uses Groq for generative responses; it does not execute arbitrary SQL generated by the model, access external websites on behalf of a question, or send raw transaction rows.
- Handles missing or insufficient evidence and basic prompt/credential safeguards. Generated responses remain fallible and should be checked against the analytical source.

## 6. Technology and architecture

| Layer | Tools |
|---|---|
| Engineering | Python 3.14, Pandas, NumPy, PyArrow, Parquet |
| SQL | DuckDB |
| Statistical inference | SciPy |
| ML forecasting | Scikit-learn |
| Dashboard | Streamlit, Plotly |
| Generative AI | Groq API, model availability selection (GPT-OSS-120B preferred when available) |
| Configuration and verification | Python-dotenv, pytest, Git/GitHub |
| Hosting | Streamlit Community Cloud |

```mermaid
flowchart TD
    A[Official Zippto dataset] --> B[Clean and reconcile data]
    B --> C[Processed Parquet tables]
    C --> D[Unit economics and fixed-cost calendar]
    D --> E[DuckDB business questions and hour-band analysis]
    D --> F[Customer-level experiment and weekly effects]
    D --> G[Customer segmentation and spillover]
    D --> H[Chronological demand forecasting]
    E --> I[Verified analytical reports]
    F --> I
    G --> I
    H --> I
    I --> J[Evidence retrieval and Midnight Copilot]
    C --> K[Streamlit dashboard and filters]
    D --> K
    I --> K
    J --> K
    I --> L[Final report and CFO decision memo]
```

## 7. Repository structure

```text
Midnight-Metrics/
|-- .streamlit/config.toml
|-- dashboard/app.py
|-- data/                       # raw and processed files are not tracked
|-- reports/
|   |-- Midnight_Metrics_Final_Report.pdf
|   |-- ai_judgment.md
|   |-- business_answers.csv
|   |-- business_answers.md
|   |-- cfo_decision_memo.md
|   |-- chatbot_validation_report.md
|   |-- experiment_methodology.md
|   |-- forecast_leakage_audit.md
|   |-- reproducibility_report.md
|   |-- test_results.txt
|   `-- generated analytical CSV and JSON reports
|-- sql/
|   |-- business_questions.sql
|   `-- hourly_profitability.sql
|-- src/
|   |-- data_audit.py
|   |-- data_cleaning.py
|   |-- unit_economics.py
|   |-- business_questions.py
|   |-- hourly_profitability.py
|   |-- experiment_analysis.py
|   |-- experiment_enhancements.py
|   |-- daytime_analysis.py
|   |-- demand_forecasting.py
|   `-- ai_chatbot.py
|-- tests/                      # analytical and chatbot regression tests
|-- .gitignore
|-- requirements.txt
`-- README.md
```

## 8. Local installation and reproducibility

### Clone, create the environment and install dependencies

```bash
git clone https://github.com/Jaan2124/Midnight-Metrics.git
cd Midnight-Metrics
python -m venv .venv
```

Windows CMD:

```cmd
.venv\Scripts\activate
```

Linux / macOS:

```bash
source .venv/bin/activate
```

```bash
python -m pip install -r requirements.txt
```

Use Python 3.14 to match the locally tested and deployed environment. Raw and processed data, ZIP archives, virtual environments and secrets are intentionally excluded from version control.

### Prepare the official dataset

Obtain the [official Zippto Night Owl v1.1 archive](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip) supplied for India AI Open Round 2 and extract its files directly into `data/raw/` (not an extra nested subfolder). Required data files are `orders.csv`, `customers.csv`, `stores.csv`, `riders.csv`, `experiment_assignment.csv`, `cost_sheet.json` and `cost_rider_by_hour.csv`.

### Reproduce all analytical reports

Run from the repository root, in order:

```bash
python src/data_cleaning.py
python src/unit_economics.py
python src/business_questions.py
python src/hourly_profitability.py
python src/experiment_analysis.py
python src/experiment_enhancements.py
python src/daytime_analysis.py
python src/demand_forecasting.py
```

The scripts produce the analytical Parquet files and reports used by the app. The tests assume that the full analytical pipeline has been run with the supplied dataset.

### Optional: enable generative responses

Obtain a key from [GroqCloud](https://console.groq.com/keys) and create an ignored `.env` in the project root:

```env
GROQ_API_KEY=your_api_key_here
```

The Groq key is not required for the conventional analytical pipeline and offline tests. Never commit the real key or paste it into public screenshots, documentation or the chatbot.

### Launch and validate

```bash
python -m streamlit run dashboard/app.py
python -m pytest tests/ -q
```

Open `http://localhost:8501`. The standalone analytical assistant can also be started with `python src/ai_chatbot.py`.

For a fresh Streamlit deployment, use branch `main`, entry point `dashboard/app.py`, Python 3.14 and the app's private Secrets configuration for `GROQ_API_KEY`. On startup, the app checks required local data; if absent, it obtains the official archive, extracts only required filenames and runs the data-cleaning and unit-economics scripts. Subsequent loads reuse prepared data. The other verified analytical reports are tracked in the repository. The archive must remain available for a cold deployment.

## 9. Validation, uncertainty and responsible AI

**Latest local result: 349 regression tests passed.** The suite covers data quality, unit economics, business questions, SQL execution and published answers, experiment inference and profitability, hour-band reconciliation, daytime analysis, forecasting and chatbot retrieval/security behavior. An earlier independent fresh-clone run passed 209 tests without a Groq key; details are in the [reproducibility report](reports/reproducibility_report.md). The expanded 349-test suite was subsequently executed locally.

On 26 December 2026, the public dashboard was opened without a viewer login. All eight workspaces rendered, core KPIs matched local outputs, city filtering and reset/navigation behavior were tested, and a representative Copilot question returned the correct historical cost explanation. This is targeted smoke testing, not exhaustive UI or adversarial testing.

Important limitations:

- The intended assignment ratio is assumed 50:50 based on the brief. Assignment dates are verified at day resolution, not within-day timestamps. Randomization checks cannot establish the absence of all confounding.
- Secondary tests and subgroup comparisons are exploratory; interpret multiple comparisons cautiously. Non-significant effects do not prove absence of effects.
- The limited 56-day historical window and single 14-day forecast validation split constrain generalization. Break-even and forecast profitability assume stable variable contribution and fixed costs.
- City and customer segment comparisons are descriptive, not causal; the declining experiment effect is not uniquely attributable to novelty.
- Copilot may generate incorrect interpretations despite evidence retrieval and guardrails. Public API availability and rate limits may affect generative answers.
- Basic secret protection is not a comprehensive security audit. Raw data and API credentials are excluded from version control.

**AI disclosure:** ChatGPT assisted with planning, code, SQL queries, statistical methodology, debugging, documentation, design and validation. The recommendations are based on supplied data, implemented calculations and inspected execution results, not AI suggestions alone. The [AI judgment report](reports/ai_judgment.md) documents specific mistakes and corrective actions, including confusing allocated CM with variable CM in break-even analysis and correcting evidence/metric interpretation.

## Submission links

- **Repository:** https://github.com/Jaan2124/Midnight-Metrics
- **Live dashboard:** https://midnight-metrics-v6yvrh7g8u58mndfsuvbg2.streamlit.app/
- **Report and one-page CFO memo:** [Midnight_Metrics_Final_Report.pdf](reports/Midnight_Metrics_Final_Report.pdf)
- **SQL answer table:** [business_answers.csv](reports/business_answers.csv)

## Author

**Janani G**  
B.Tech — Artificial Intelligence and Data Science  
Panimalar Engineering College, Chennai  
[GitHub: Jaan2124](https://github.com/Jaan2124)

---

**Midnight Metrics — Beyond demand. Into profitability.**
