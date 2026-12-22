# Midnight Metrics — Reproducibility and Independent Validation Report

**Project:** Zippto Night Owl — Are Late-Night Orders Making or Losing Money?  
**Developer:** Janani G  
**Competition:** India AI Open 2026 — Round 2  
**Validation date:** 22 December 2026  
**Verified commit:** `2a003f3`  
**Repository:** https://github.com/Jaan2124/Midnight-Metrics

## 1. Objective

The objective of this validation was to establish whether the analytical pipeline, financial calculations, statistical analysis, forecasting models, automated tests and dashboard could be reproduced from a separate GitHub checkout without relying on the original development environment.

## 2. Independent Environment

| Component | Configuration |
|---|---|
| Operating system | Windows |
| Python | 3.14.4 |
| Pytest | 9.2.0 |
| Repository | Midnight-Metrics-Verification |
| Virtual environment | Newly created |
| Dependencies | Installed from requirements.txt |
| Dependency compatibility | Passed pip check |
| Raw dataset | Copied from the original supplied dataset |
| Processed data | Regenerated independently |
| .env file | Absent |
| GROQ_API_KEY | Not configured |
| Dashboard port | 8502 |

No processed datasets, existing virtual environments or API credentials were copied from the original development environment.

## 3. Analytical Pipeline Reproduction

All six analytical scripts executed successfully.

| Script | Result |
|---|---|
| src/data_cleaning.py | Passed |
| src/unit_economics.py | Passed |
| src/business_questions.py | Passed |
| src/experiment_analysis.py | Passed |
| src/daytime_analysis.py | Passed |
| src/demand_forecasting.py | Passed |

## 4. Reproduced Analytical Results

| Metric | Reproduced value |
|---|---:|
| Raw transaction rows | 340,249 |
| Total duplicates removed | 3,691 |
| Cleaned delivered orders | 316,981 |
| Post-launch delivered orders | 173,726 |
| Post-launch night orders | 29,343 |
| Night order share | 16.89% |
| Night fixed operating costs | INR 2,060,800 |
| Night contribution margin | INR -631,513.43 |
| Day contribution per order | INR 97.17 |
| Night contribution per order | INR -21.52 |
| Worst-performing night city | Hyderabad |
| Hyderabad night CM per order | INR -52.14 |
| Free-delivery demand lift | 14.85% |
| Assigned experiment customers | 42,000 |
| Day-and-night customers | 7,740 |
| Selected forecasting model | Ridge Regression |
| 28-day forecast orders | 13,851 |
| Estimated forecast contribution | INR -355,722.96 |
| Daily night break-even target | 756 orders |

The reproduced results were consistent with the original analytical outputs at the reported precision.

## 5. Automated Regression Testing

| Test module | Tests passed |
|---|---:|
| Data quality | 14 |
| Unit economics | 25 |
| Business questions | 16 |
| SQL execution | 38 |
| Experiment analysis | 24 |
| Experiment profitability | 13 |
| Daytime customer analysis | 23 |
| Demand forecasting | 30 |
| AI chatbot | 26 |
| **Total** | **209** |

### Final Results

| Environment | Passed | Failed | Runtime |
|---|---:|---:|---:|
| Original development environment | 209 | 0 | 13.34 seconds |
| Independent verification environment | 209 | 0 | 17.56 seconds |

The independent regression suite completed without a Groq API key.

## 6. Issues Discovered and Corrective Actions

### Issue 1: Credential Protection Dependency

The initial independent regression run identified a failure when the chatbot received a request containing GROQ_API_KEY.

The original credential-detection expression did not recognize certain underscore-separated credential names. Consequently, the request attempted API initialization instead of returning a local refusal.

**Correction:**

- Extended credential-detection patterns.
- Blocked recognized credential-extraction requests before API initialization.
- Added ten parameterized offline security tests.
- Mocked API initialization to ensure protected requests could not invoke it.

**Corrective commit:** `9eb6538`

The tested credential-extraction requests were subsequently rejected without API initialization.

### Issue 2: SQL Line-Ending Compatibility

A subsequent independent regression run identified a mismatch between SQL text embedded in CSV reports and the standalone SQL file.

Windows CRLF and LF line-ending differences caused a strict string-comparison assertion to fail, despite successful SQL execution and matching analytical results.

**Correction:**

- Normalized line endings before comparing SQL content.
- Preserved the existing SQL execution and numerical assertions.
- Retained strict comparison of the normalized SQL text.

**Corrective commit:** `2a003f3`

The complete independent regression suite subsequently passed all 209 tests.

## 7. Dashboard Smoke Testing

The Streamlit dashboard was launched independently using:

```bash
python -m streamlit run dashboard/app.py --server.port 8502
```

All eight dashboard pages rendered successfully.

| Dashboard page | Status |
|---|---|
| Executive Overview | Passed |
| Profit DNA | Passed |
| City Intelligence | Passed |
| Demand & Operations | Passed |
| Experiment Verdict | Passed |
| Business Decisions | Passed |
| Customer Intelligence | Passed |
| Demand Forecasting | Passed |

### City Filter Verification

The Executive Overview was filtered to Bengaluru for the complete post-launch period.

| Metric | Observed value |
|---|---:|
| Delivered orders | 58,749 |
| Night orders | 10,070 |
| Net GMV | INR 3.21 crore |
| Night contribution per order | INR -1.77 |
| Daily break-even target | 187 orders |

The displayed values were consistent with the corresponding analytical results.

### Date Filter Verification

All four cities were selected for 28 September to 4 October 2026.

| Metric | Observed value |
|---|---:|
| Delivered orders | 21,954 |
| Night orders | 3,946 |
| Night order share | 17.97% |
| Night contribution per order | INR -18.96 |
| Daily break-even target | 795 orders |

The dashboard recalculated its KPIs and charts without visible runtime errors. The displayed night order share was consistent with the displayed order counts.

### Copilot Error Handling

Midnight Copilot opened successfully without API credentials.

When asked why night orders were making a loss, the application returned a controlled API configuration, reports and connectivity error message.

The dashboard remained operational.

## 8. Limitations

- Independent verification was performed on Windows; Linux and macOS were not tested.
- The supplied raw dataset was copied locally rather than downloaded again.
- Live generative AI responses require valid Groq API credentials.
- Credential-protection tests cover recognized request patterns and do not constitute a comprehensive security audit.
- Dashboard testing consisted of page-rendering checks and selected interactive filter tests, not exhaustive UI automation.
- Forecast validation remains limited by the available historical data and the absence of an independent test period.
- Minor visual formatting and error-message improvements remain possible.

## 9. Supporting Evidence

- reports/test_results.txt
- reports/data_quality_audit.json
- reports/unit_economics_audit.json
- reports/business_answers.csv
- reports/experiment_analysis.json
- reports/forecast_summary.json
- reports/forecast_leakage_audit.md
- reports/chatbot_validation_report.md
- tests/
- Git commits 9eb6538 and 2a003f3

## 10. Conclusion

Midnight Metrics successfully reproduced its analytical pipeline in a separate GitHub checkout with a newly installed virtual environment.

All six analytical scripts executed successfully, all 209 automated regression tests passed, and all eight dashboard pages rendered successfully.

Independent testing identified two environment-dependent defects, both of which were corrected and verified through regression testing.

The results provide evidence of reproducibility within the tested Windows environment, analytical consistency and controlled handling of missing AI credentials.