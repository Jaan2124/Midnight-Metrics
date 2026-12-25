# AI Judgment and Responsible AI Usage

**Project:** Midnight Metrics — Zippto Night Owl  
**Participant:** Janani G  
**Competition:** India AI Open 2026 — Round 2

## 1. AI Usage Disclosure

ChatGPT was used throughout this project as an AI-assisted development and analytical reasoning tool.

AI assistance included:

- Project architecture and Python data-cleaning implementation.
- DuckDB SQL query generation.
- Financial modelling and unit economics.
- Customer-level experiment analysis and statistical inference.
- Machine learning demand forecasting.
- Streamlit dashboard and evidence-grounded chatbot development.
- Automated testing, debugging and documentation.

Generated code was executed locally against the supplied dataset. Analytical findings were evaluated using calculated results rather than accepting AI-generated interpretations as evidence.

## 2. Critical Analytical Decisions

| Decision | Analytical judgment |
|---|---|
| Duplicate removal | Normalize timestamps and city names before detecting semantic duplicates. Removed 3,691 duplicates. |
| Time-zone conversion | Convert UTC timestamps to IST before classifying night orders. |
| Refund reconciliation | Link refund records to original orders rather than count them as delivered transactions. All 10,005 refund records matched. |
| Fixed-cost allocation | Construct the complete store-night calendar, including potential zero-order nights. Accounted for ₹20,60,800 across 896 store-nights. |
| Experiment analysis | Include all 42,000 assigned customers, including customers placing zero orders, using intent-to-treat analysis. |
| Financial interpretation | Distinguish incremental variable contribution from allocated contribution after shared fixed costs. |
| Statistical inference | Evaluate effect sizes, confidence intervals, practical significance and uncertainty alongside p-values. |
| Novelty effects | Evaluate weekly treatment effects instead of assuming the overall demand lift remains constant. |

## 3. Where AI Was Wrong — A Verified Example

During chatbot validation, the generative AI model incorrectly stated that the number of night orders required to break even could not be determined from the available evidence.

It confused negative contribution margin after fixed costs with positive variable contribution before fixed costs.

This interpretation was incorrect.

### Independent verification

- Daily night fixed costs: ₹36,800.
- Variable contribution per night order: ₹48.7096265.
- Break-even formula: Ceiling of daily fixed costs divided by variable contribution per order.
- Correct result: **756 night orders per day.**

### Corrective action

The chatbot was modified to retrieve the verified break-even result directly from `forecast_summary.json` instead of relying on generative interpretation.

The corrected response was subsequently tested and returned the correct result.

**Lesson:** A plausible AI-generated explanation can still be financially incorrect. Critical numerical conclusions should rely on deterministic calculations and verified evidence.

## 4. Additional AI Errors and Corrections

| Identified issue | Corrective action |
|---|---|
| API context exceeded token limits | Introduced selective report retrieval and a context budget. |
| Confidence intervals incorrectly interpreted as percentages | Added explicit statistical interpretation instructions and prioritized statistical evidence. |
| Credential-protection pattern missed a request containing underscores | Strengthened credential detection and added offline security regression tests. |
| SQL verification failed because of Windows line endings | Normalized line endings without changing SQL semantics. |

## 5. Verification and Reproducibility

| Validation check | Observed result |
|---|---:|
| Raw transaction rows | 340,249 |
| Exact duplicates removed | 1,133 |
| Semantic duplicates removed | 2,558 |
| Test orders removed | 911 |
| Cleaned transactions | 335,647 |
| Delivered orders | 316,981 |
| Unmatched refunds | 0 |
| Invalid timestamps remaining | 0 |
| Business SQL questions verified | 12 |
| Assigned experiment customers | 42,000 |
| Latest automated test suite | 349 passed |

An earlier project version was independently reconstructed from a fresh GitHub clone, where all 209 tests passed without an API key.

Subsequent enhancements added 56 hour-band profitability tests and 84 experiment-analysis tests.

The latest dashboard-enhancement version passed all 349 automated tests locally before being merged into the main branch.

Automated test success does not establish that every possible dashboard interaction, generative response or deployment environment is correct.

## 6. Analytical Limitations

- The sample ratio mismatch test assumes an intended 50:50 assignment ratio.
- Assignment dates were verified, but randomization checks cannot prove the absence of all bias.
- Small baseline differences remain despite practical balance.
- Secondary experiment comparisons are exploratory; multiplicity remains relevant, although a Bonferroni correction was examined for weekly variable-margin comparisons.
- Observed repeat purchasing does not establish causal long-term retention.
- Forecast accuracy is based on a limited historical validation period and does not guarantee future performance.
- Break-even scenarios assume stable costs, contribution margins and operating capacity.
- City-level comparisons are descriptive rather than causal.

## 7. Responsible GenAI and Data Handling

The Midnight Copilot chatbot uses analytical reports and filtered dashboard aggregates as evidence.

The implementation includes:

- Source references for analytical responses.
- Deterministic retrieval for critical financial metrics.
- Credential-protection rules and regression tests.
- Rejection of unsupported personal-information requests.
- Explicit differentiation between historical observations and forecasts.

Raw and processed datasets, virtual environments and secret files are excluded from version control. API credentials must not be committed to the public repository.

Keyword-based retrieval can omit relevant information, and AI responses may still contain errors. Successful credential-protection tests do not establish comprehensive prompt-injection resistance.

Public dashboard functionality requires separate deployment verification.

## 8. Supporting Evidence

- `reports/data_quality_audit.json`
- `reports/unit_economics_audit.json`
- `reports/business_answers.csv`
- `reports/experiment_statistical_tests.csv`
- `reports/experiment_novelty_effect.csv`
- `reports/chatbot_validation_report.md`
- `reports/forecast_leakage_audit.md`
- `reports/reproducibility_report.md`
- `tests/`
- `sql/`

## 9. Conclusion

AI accelerated development, but its suggestions were not treated as independent evidence.

The final recommendation is grounded in reproducible calculations, statistical analysis, observed execution results and explicitly documented assumptions.

**The guiding principle of Midnight Metrics is to prioritize verifiable evidence and sustainable contribution over attractive but misleading growth metrics.**

*Prepared by Janani G — Midnight Metrics*