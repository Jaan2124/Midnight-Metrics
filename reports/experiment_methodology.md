# Midnight Metrics
## Experiment Methodology and Statistical Validation

**Author:** Janani G  
**Project:** Zippto Night Owl — Are Late-Night Orders Making or Losing Money?  
**Module:** M4 — Experiment Analysis  
**Experiment period:** September 28 – November 22, 2026

---

## 1. Executive Summary

The free-delivery experiment increased overall night orders per assigned customer by 14.85%. However, the intervention reduced contribution margin, did not significantly improve average order value, and exhibited a statistically significant decline in demand impact over eight weeks.

The evidence does not support permanent blanket free delivery.

## 2. Experimental Design

The experiment contains 42,000 assigned customers:

| Group | Customers | Allocation |
|---|---:|---:|
| Control | 20,902 | 49.77% |
| Free Delivery | 21,098 | 50.23% |
| Total | 42,000 | 100% |

All assignment records are dated September 28, 2026.

The primary analysis follows the intention-to-treat principle. Every assigned customer is retained, including customers who placed no orders.

The customer is the experimental unit.

## 3. Assignment Integrity

The validation identified:

- Zero duplicate assignments.
- Zero unmatched customers.
- Zero assignment date mismatches.
- Complete consistency between assignment and processed customer metrics.

The sample ratio mismatch test assumes the intended 50:50 allocation.

Chi-square statistic: 0.914667  
p-value: 0.338879

There is no statistically significant evidence of sample ratio mismatch.

## 4. Pre-Experiment Balance

Baseline characteristics were compared using standardized mean differences and Welch's tests.

| Metric | Standardized Mean Difference | p-value |
|---|---:|---:|
| Customer tenure | -0.025550 | 0.008847 |
| Pre-launch orders | -0.002149 | 0.825681 |
| Pre-launch GMV | -0.006074 | 0.533723 |
| Pre-launch CM | -0.006823 | 0.484471 |
| Pre-launch activation | 0.030584 | 0.001728 |

All absolute standardized mean differences are below the selected practical imbalance threshold of 0.10.

Customer tenure and pre-launch activation exhibit statistically significant differences, but their standardized differences are small.

The geographic balance test produces a p-value of 0.492489.

These findings support practical baseline comparability but do not prove that the randomisation process was flawless.

## 5. Demand and Conversion

| Metric | Control | Free Delivery |
|---|---:|---:|
| Night orders | 13,589 | 15,754 |
| Orders per assigned customer | 0.650129 | 0.746706 |
| Night conversion | 21.1750% | 21.5281% |
| Orders per active night customer | 3.070267 | 3.468516 |
| Repeat rate among active night customers | 83.2580% | 88.1110% |

Night orders per assigned customer increased by 14.85%.

The absolute treatment effect is approximately 0.096577 additional night orders per assigned customer.

95% confidence interval: 0.066960 to 0.126193.

p-value: approximately 1.66 × 10^-10.

The conversion difference is not statistically significant at the 5% level.

The frequency decomposition suggests that purchasing intensity contributed more to the observed demand increase than customer activation. However, active-customer comparisons are descriptive because activation may itself be influenced by treatment.

## 6. Average Order Value

Average order value is calculated as total GMV divided by delivered order count.

The customer-level delta method estimates uncertainty while accounting for multiple orders belonging to the same assigned customer.

| Metric | Night AOV | Day AOV |
|---|---:|---:|
| Control | INR 474.54 | INR 574.03 |
| Treatment | INR 475.54 | INR 576.54 |
| Difference | INR 0.99 | INR 2.51 |
| Relative lift | 0.21% | 0.44% |
| CI lower | -4.206461 | -0.299817 |
| CI upper | 6.192898 | 5.317056 |
| p-value | 0.708119 | 0.079993 |

Neither AOV difference is statistically significant at the 5% level.

The results do not establish that free delivery increased basket value.

## 7. Profitability Impact

The intervention reduced night variable contribution per assigned customer.

| Metric | Control | Treatment |
|---|---:|---:|
| Night variable CM per assigned customer | INR 40.30 | INR 27.82 |
| Allocated night CM per assigned customer | INR -5.41 | INR -24.58 |
| Allocated night CM per order | INR -8.31 | INR -32.91 |

Estimated incremental night variable contribution for the treatment population is approximately INR -263,248.

Estimated incremental total contribution, excluding shared night-store fixed costs, is approximately INR -157,497.

Shared fixed operating costs are distinguished from variable contribution to avoid treating allocated fixed costs as directly avoidable incremental costs.

## 8. Weekly Novelty Effect

A complete customer-week panel was constructed:

42,000 customers × 8 weeks = 336,000 observations.

Customers with zero weekly orders were retained.

| Week | Demand Lift | Variable CM Difference per Assigned Customer |
|---|---:|---:|
| 1 | 36.57% | INR -0.77 |
| 2 | 27.19% | INR -1.18 |
| 3 | 12.05% | INR -1.76 |
| 4 | 14.42% | INR -1.50 |
| 5 | 10.19% | INR -1.65 |
| 6 | 12.51% | INR -1.63 |
| 7 | 7.47% | INR -1.83 |
| 8 | -0.03% | INR -2.17 |

The observed demand lift declines from 36.57% in week one to approximately zero in week eight.

Variable contribution effects remain negative in every week.

All eight weekly variable contribution effects remain statistically significant after Bonferroni correction across the eight margin tests.

## 9. Formal Early-versus-Late Effect Test

The experiment was divided into:

- Early phase: Weeks 1–4.
- Late phase: Weeks 5–8.

For each assigned customer, average weekly night orders were calculated separately for the early and late phases.

The within-customer change was compared between treatment and control using Welch's test.

| Metric | Result |
|---|---:|
| Early treatment effect | 0.018033 |
| Late treatment effect | 0.006112 |
| Effect change | -0.011921 |
| Relative decline in absolute effect | Approximately 66.1% |
| 95% CI lower | -0.015926 |
| 95% CI upper | -0.007916 |
| p-value | 5.4683601715 × 10^-9 |

Effect units are weekly orders per assigned customer.

The confidence interval excludes zero, providing statistically significant evidence of a declining treatment effect.

The pattern is consistent with a novelty effect, but the underlying behavioural mechanism cannot be established from the available data.

## 10. Business Recommendation

Do not introduce permanent blanket free delivery.

The recommendation is supported by three primary findings:

1. The intervention increases order volume but reduces incremental contribution.
2. Average order value does not improve significantly.
3. The initial demand lift declines substantially over time.

Future experiments should evaluate targeted incentives, minimum-basket thresholds, capped delivery subsidies and city-specific promotion strategies.

The primary success metric should be incremental contribution per assigned customer rather than order growth alone.

## 11. Statistical Limitations

- Assignment records contain dates rather than exact timestamps.
- Baseline balance cannot prove flawless randomisation.
- The practical SMD threshold of 0.10 is an analytical convention.
- Individual weekly demand tests are exploratory and unadjusted.
- The early-versus-late phase division is an analytical choice rather than a documented pre-registered test.
- Active-customer comparisons may be affected by post-treatment selection.
- Non-significant results do not establish equivalence or the absence of an effect.
- Weekly variable contribution excludes shared night-store fixed costs.
- The declining effect does not independently identify novelty as the causal mechanism.
- Findings are limited to the observed experiment population and duration.

## 12. Reproducibility and Validation

Implementation:

- `src/experiment_analysis.py`
- `src/experiment_enhancements.py`
- `tests/test_experiment_enhancements.py`

The enhancement module generates seven analytical reports and a complete customer-week panel.

Automated validation covers assignment integrity, baseline balance, AOV inference, frequency decomposition, financial reconciliation, weekly treatment effects, multiple-comparison correction and novelty-effect inference.

Validation result: **84 out of 84 enhancement regression tests passed.**

## 13. Supporting Evidence

- `reports/experiment_group_summary.csv`
- `reports/experiment_statistical_tests.csv`
- `reports/experiment_assignment_integrity.csv`
- `reports/experiment_prelaunch_balance.csv`
- `reports/experiment_city_balance.csv`
- `reports/experiment_aov_tests.csv`
- `reports/experiment_frequency_decomposition.csv`
- `reports/experiment_weekly_effects.csv`
- `reports/experiment_novelty_effect.csv`
-