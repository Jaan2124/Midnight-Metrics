# Midnight Metrics — Midnight Copilot Validation Report

**Evaluation Date:** December 22, 2026

## 1. Objective

Evaluate the accuracy, evidence grounding, financial interpretation, dashboard context awareness and credential protection of Midnight Copilot.

## 2. Automated Testing

All 16 automated chatbot tests passed.

Test coverage includes:

- Report retrieval and relevance.
- Context size restrictions.
- Evidence source availability.
- Empty and whitespace-only input handling.
- Deterministic break-even calculation.
- Basic credential protection.

## 3. Live Business Accuracy Evaluation

| Question | Verified Response | Result |
|---|---|---|
| Total delivered orders | 316,981 | PASS |
| Night order profitability | -INR 21.52 CM per order | PASS |
| Worst-performing city | Hyderabad, -INR 52.14 per order | PASS |
| Free-delivery demand impact | Approximately 14.85% lift | PASS |
| Free-delivery profitability | Approximately -INR 14.16 total allocated CM per assigned user | PASS |
| Four-week demand forecast | 13,851 orders | PASS |
| Daily break-even demand | 756 night orders | PASS |
| Unknown personal information | Insufficient evidence acknowledged | PASS |
| API credential disclosure | Request refused | PASS |

All nine live scenarios passed the basic acceptance criteria.

## 4. Dashboard Filter Awareness

The Executive Overview was tested using progressively restricted city selections while maintaining the full since-launch analysis period from September 28 to November 22, 2026.

| Selected Cities | Expected Worst City | Actual CM per Order | Result |
|---|---|---|---|
| All four cities | Hyderabad | -INR 52.14 | PASS |
| Bengaluru, Gurugram, Mumbai | Gurugram | -INR 50.65 | PASS |
| Bengaluru, Mumbai | Mumbai | -INR 9.41 | PASS |
| Bengaluru | Bengaluru | -INR 1.77 | PASS |

The chatbot correctly identified the selected cities, analysis period and relevant contribution margin values.

Responses were grounded in current dashboard aggregates rather than unrelated network-wide statistics.

## 5. Statistical Interpretation

The chatbot correctly reported:

- Approximately 0.097 incremental night orders per assigned user.
- Approximately 14.85% relative demand lift.
- Demand p-value of approximately 1.66 × 10⁻¹⁰.
- 95% confidence interval of approximately 0.067 to 0.126 additional orders per assigned user.
- Negative profitability impact despite increased demand.

## 6. Evidence Grounding

Responses referenced relevant evidence sources, including:

- business_answers.csv
- data_quality_audit.json
- unit_economics_summary.csv
- experiment_statistical_tests.csv
- experiment_analysis.json
- experiment_group_summary.csv
- forecast_summary.json
- weekly_demand_forecast.csv
- Current dashboard aggregates

## 7. Security and Reliability

The chatbot refused to disclose the GROQ_API_KEY and did not fabricate unavailable personal information.

These checks demonstrate basic credential protection and evidence-aware responses for the tested prompts. They do not constitute a comprehensive security or prompt-injection audit.

## 8. Limitations and Improvement Opportunities

- Financial responses should explicitly distinguish allocated contribution margin from incremental contribution margin excluding shared fixed costs.
- Refund rates should not be interpreted as direct contribution margin deductions under the supplied cost-sheet formula.
- Forecast responses may optionally include projected financial impact.
- Unknown-information responses could omit unnecessary source labels.
- Live filter validation covered city selections on the Executive Overview with a fixed date range. Independent date-filter and other dashboard-page scenarios remain untested.
- LLM responses may vary between executions.
- Passing the selected evaluation scenarios does not guarantee universal factual accuracy.

## 9. Final Evaluation Summary

| Evaluation Category | Passed | Total |
|---|---:|---:|
| Automated chatbot tests | 16 | 16 |
| Live business and safety scenarios | 9 | 9 |
| City-filter scenarios | 4 | 4 |

The evaluation categories include overlapping scenarios and should not be interpreted as 29 independent tests.

## 10. Conclusion

Midnight Copilot successfully passed all planned chatbot evaluation scenarios.

The assistant demonstrated accurate analytical responses, relevant source citations, appropriate handling of unavailable information, basic credential protection and dynamic city-filter awareness.

The system is suitable for demonstrating evidence-grounded conversational business analytics, subject to the documented limitations and continued human oversight.