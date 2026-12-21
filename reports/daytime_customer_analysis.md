# Bonus 1 — Daytime Customer Behaviour Analysis

**Project:** Midnight Metrics  
**Analyst:** Janani G  
**Analysis period:** 28 September – 22 November 2026

## 1. Objective

Evaluate customer purchasing behaviour across daytime and nighttime operations, quantify cross-period customer profitability and investigate potential daytime spillover effects from the night free-delivery experiment.

## 2. Methodology

All 42,000 assigned customers were included in the analysis, including customers without delivered orders.

Customers were classified into four mutually exclusive segments:

- Day Only
- Night Only
- Day and Night
- Inactive

Customer-level aggregation, contribution margin analysis and Welch's independent-samples t-tests were used.

## 3. Customer Segmentation Results

| Segment | Customers | Population share | Total contribution |
|---|---:|---:|---:|
| Day Only | 28,612 | 68.12% | ₹1,10,36,060.49 |
| Day and Night | 7,740 | 18.43% | ₹24,54,650.51 |
| Night Only | 1,228 | 2.92% | −₹91,910.66 |
| Inactive | 4,420 | 10.52% | ₹0 |

Of the 8,968 active night customers, 7,740 also purchased during daytime hours, representing approximately 86.31%.

## 4. Cross-Period Customer Value

Customers purchasing during both periods generated:

- 30,842 daytime orders.
- 25,330 nighttime orders.
- ₹29,94,253.27 in daytime contribution.
- ₹5,39,602.76 in nighttime contribution losses.
- ₹24,54,650.51 in combined positive contribution.

These customers contribute approximately 21.34% of total daytime contribution.

Their combined profitability supports evaluating targeted operational changes instead of immediately discontinuing the entire night delivery network.

However, these descriptive findings do not establish that night service causes daytime purchasing or that removing night service would eliminate daytime contribution.

## 5. Daytime Experiment Spillover

| Metric | Control | Free delivery | P-value |
|---|---:|---:|---:|
| Day orders per assigned customer | 3.4213 | 3.4539 | 0.275170 |
| Day GMV per assigned customer | ₹1,963.94 | ₹1,991.34 | 0.125911 |
| Day CM per assigned customer | ₹331.54 | ₹336.55 | 0.106199 |
| Day conversion | 86.53% | 86.57% | 0.904857 |
| Day repeat share | 69.41% | 69.42% | 0.992029 |

None of the five exploratory daytime metrics achieved statistical significance at the 5% level.

The observed positive differences do not provide sufficient evidence that the free-delivery promotion creates additional daytime customer value.

## 6. City-Level Performance

| City | Day orders | Day contribution | CM per order |
|---|---:|---:|---:|
| Bengaluru | 48,679 | ₹47,21,095.36 | ₹96.98 |
| Mumbai | 44,353 | ₹43,08,567.26 | ₹97.14 |
| Gurugram | 25,770 | ₹25,15,802.12 | ₹97.63 |
| Hyderabad | 25,581 | ₹24,84,849.01 | ₹97.14 |

Daytime operations remain contribution-positive across all four cities.

## 7. Business Recommendations

1. Protect the customer experience of profitable cross-period customers.
2. Avoid blanket night free-delivery expansion.
3. Test targeted promotions using pre-experiment customer behaviour.
4. Introduce minimum basket-value requirements for promotional eligibility.
5. Evaluate store-level night operating efficiency before reducing service coverage.
6. Measure incremental total contribution rather than order volume alone.

## 8. Limitations

- Customer segments are based on observed post-launch behaviour.
- Segment membership is descriptive and may itself be influenced by the experiment.
- The analysis does not establish causal relationships between night usage and daytime purchasing.
- Secondary statistical tests are exploratory and unadjusted for multiple comparisons.
- Historical contribution is not equivalent to lifetime customer value.
- Non-significant findings do not establish the absence of an effect.

## 9. Validation

All implemented validation checks passed.

Customer counts, daytime order counts, nighttime order counts and daytime contribution totals were reconciled with the underlying analytical dataset.

## 10. Conclusion

Night operations should be evaluated within the broader customer relationship rather than exclusively through isolated order profitability.

The majority of active night customers also purchase during daytime hours. Nevertheless, the free-delivery experiment does not provide statistically significant evidence of increased daytime purchasing.

Zippto should pursue selective night operations and contribution-focused promotional strategies.

## Supporting Files

- `src/daytime_analysis.py`
- `reports/customer_segments.csv`
- `reports/daytime_experiment_summary.csv`
- `reports/daytime_statistical_tests.csv`
- `reports/daytime_city_summary.csv`