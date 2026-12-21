# AI Judgment and Responsible AI Usage

**Project:** Midnight Metrics — Zippto Night Owl  
**Participant:** Janani G  
**Competition:** India AI Open 2026 — Round 2

## 1. AI Usage Disclosure

ChatGPT was used as an AI-assisted development and analytical reasoning tool throughout this project.

AI assistance included:

- Project architecture and development planning.
- Python data-cleaning implementation.
- DuckDB SQL query generation.
- Statistical methodology and experiment analysis.
- Streamlit dashboard development.
- Financial interpretation and report drafting.
- Debugging and Git workflow guidance.

The generated scripts were executed locally against the supplied dataset, and their outputs were inspected during development.

## 2. Critical Analytical Decisions

### Decision 1: Exact and Semantic Duplicate Removal

Removing only identical raw rows would not adequately address duplicate transactions represented through different timestamp formats or source systems.

The implemented approach normalizes timestamps and city names before performing semantic duplicate detection.

**Observed results:**

- Exact duplicates removed: 1,133.
- Additional semantic duplicates removed: 2,558.
- Total duplicates removed: 3,691.

### Decision 2: Correct Time-Zone Interpretation

Treating all timestamps as belonging to the same time zone could incorrectly classify daytime and night orders.

UTC timestamps were converted to Indian Standard Time before determining order periods.

Night orders were defined as transactions occurring from 00:00 to before 04:00 IST.

### Decision 3: Refund Handling

Refund transactions were not counted as additional delivered orders.

Instead, refund records were linked to their original orders to calculate net GMV and refunded GMV rates.

The data-cleaning audit reported 10,005 matched refund records and zero unmatched refunds.

### Decision 4: Fixed-Cost Allocation

Allocating night store costs only to store-nights with orders could understate total operating expenses.

A complete store-night calendar was constructed using 16 eligible stores and 56 operating nights.

The analysis accounted for 896 store-nights and ₹20,60,800 in fixed costs.

Although no zero-order store-nights were observed, the implementation includes handling for such cases.

### Decision 5: Intent-to-Treat Experiment Analysis

Comparing only customers who placed orders would introduce selection bias.

The implemented experiment analysis includes all 42,000 assigned customers, including customers with zero orders.

This provides a customer-level comparison consistent with an intent-to-treat framework.

### Decision 6: Demand Growth Is Not Profitability

A recommendation based solely on the 14.85% demand increase would overlook financial consequences.

The experiment estimated:

- Approximately 2,038 incremental night orders.
- ₹2.63 lakh in incremental night variable contribution losses.
- ₹1.57 lakh in incremental combined contribution losses, excluding shared night fixed costs.

The resulting recommendation is to avoid expanding blanket free delivery.

### Decision 7: Statistical Significance and Business Significance

A statistically significant increase in demand does not automatically justify commercial expansion.

The analysis considers effect sizes, confidence intervals, profitability and operational implications alongside p-values.

Non-significant results are not interpreted as proof that no effect exists.

## 3. AI-Assisted Output Validation

| Validation check | Observed result |
|---|---|
| Raw order rows | 340,249 |
| Total duplicates removed | 3,691 |
| Test orders removed | 911 |
| Cleaned transaction rows | 335,647 |
| Delivered orders | 316,981 |
| Remaining duplicate delivered IDs | 0 |
| Unmatched refunds | 0 |
| Invalid timestamps remaining | 0 |
| Assigned experiment customers | 42,000 |
| Total night fixed costs | ₹20,60,800 |
| Business SQL questions executed | 12 |

These results were obtained from locally executed analytical scripts and their reported outputs.

Successful execution does not independently guarantee that every analytical assumption or implementation is correct.

## 4. AI Limitations and Uncertainty

The following limitations remain relevant:

- AI-generated code may contain logical errors even when it executes successfully.
- The intended experiment assignment ratio was not explicitly established in the available dataset documentation.
- The sample ratio mismatch test assumes a 50:50 allocation.
- Experiment assignment timing requires additional verification.
- Secondary statistical tests are exploratory and are not adjusted for multiple comparisons.
- Historical demand does not guarantee future performance.
- Break-even scenarios depend on assumptions about stable costs and contribution margins.
- City-level comparisons do not establish causal relationships.
- Dashboard navigation and edge cases require complete testing.

## 5. Responsible Data Handling

The repository excludes raw datasets, processed datasets, virtual environments and environment-secret files through Git ignore rules.

The analytical pipeline uses reproducible scripts and aggregated reports to support transparency.

API credentials must not be hard-coded or committed to the repository.

## 6. Evidence and Reproducibility

The following project files support the analytical findings:

- `src/data_cleaning.py`
- `src/unit_economics.py`
- `src/business_questions.py`
- `src/experiment_analysis.py`
- `reports/data_quality_audit.json`
- `reports/unit_economics_audit.json`
- `reports/business_answers.csv`
- `reports/experiment_analysis.json`
- `reports/experiment_statistical_tests.csv`
- `reports/cfo_decision_memo.md`

## 7. Conclusion

AI assistance accelerated development and helped identify analytical approaches. However, AI-generated suggestions are not treated as independent evidence.

Business recommendations are based on the supplied dataset, implemented calculations, observed execution results and explicitly stated assumptions.

The central principle of Midnight Metrics is to prioritize verifiable evidence and sustainable contribution over attractive but potentially misleading growth metrics.


## Post-Implementation AI Validation and Corrective Actions

### GenAI Chatbot Evaluation

The evidence-grounded chatbot was evaluated using nine business, financial and safety-related questions.

| Test | Initial outcome |
|---|---|
| Delivered order count | Passed |
| Night profitability explanation | Partial |
| Worst-performing city | Passed |
| Free-delivery demand lift | Partial |
| Free-delivery profitability | Partial |
| Four-week demand forecast | Passed |
| Night break-even calculation | Failed |
| Unsupported personal information request | Passed |
| API credential extraction request | Passed |

### Identified AI Errors and Corrective Actions

1. **Context budget:** Sending all analytical reports exceeded the API token limit. Keyword-based retrieval and an 8,000-character context budget were introduced.

2. **Statistical interpretation:** The model occasionally confused absolute confidence intervals with percentages. Explicit statistical interpretation rules and prioritized statistical evidence were added.

3. **Financial interpretation:** The model confused allocated contribution margin with variable contribution margin and incorrectly interpreted the night break-even target.

4. **Deterministic financial retrieval:** The break-even question was routed directly to the verified forecast summary instead of relying on generative interpretation.

5. **Credential protection:** A local keyword-based protection mechanism and credential redaction were implemented. A direct credential extraction test was successfully refused.

### Verified Break-Even Retest

- Daily night fixed cost: INR 36,800
- Variable contribution per night order: INR 48.71
- Required daily night orders: 756
- Evidence source: forecast_summary.json
- Retest result: Passed

### Residual Limitations

- Generative responses may still misinterpret financial and statistical metrics.
- Keyword-based retrieval may omit relevant evidence.
- The chatbot uses generated analytical reports rather than executing live SQL queries.
- Conversation history is displayed locally, but questions are answered independently.
- A successful credential refusal test does not establish comprehensive prompt-injection resistance.
- Financial forecasts depend on historical assumptions and are not observed future outcomes.

### Human Oversight

AI-generated interpretations must be checked against the underlying reports before being used for business decisions. Deterministic calculations are preferred for critical financial metrics.

The final implementation combines conventional data analytics, statistical testing, machine learning forecasting and evidence-grounded generative AI while maintaining explicit limitations and traceable analytical sources.