# MIDNIGHT METRICS
### CFO Decision Memo | Zippto Night Owl

**To:** Chief Financial Officer, Zippto  
**From:** Janani G — Data Analyst  
**Analysis period:** 28 September – 22 November 2026  
**Competition:** India AI Open 2026 — Round 2

---

## Executive Decision

**MODIFY — Retain night operations selectively, pause expansion of blanket free delivery and restructure unit economics before scaling.**

Night delivery demonstrates substantial customer demand and repeat usage, but neither the current cost structure nor the free-delivery promotion generates sustainable night contribution.

## Three Pieces of Evidence

**1. Night operations are contribution-negative.**

Night delivery generated 29,343 orders (16.89% of post-launch demand), but incurred a contribution loss of ₹6.32 lakh. Contribution per order was −₹21.52 at night versus +₹97.17 during the day.

Daily night fixed costs of ₹36,800 require approximately 756 orders per night to break even, compared with the historical average of 524 — a required volume increase of approximately 44%.

**2. Free delivery increases demand but destroys contribution.**

Across 42,000 assigned customers, free delivery increased night orders per user by 14.85% (p = 1.66 × 10⁻¹⁰). However, estimated incremental night variable contribution declined by ₹2.63 lakh.

Combined day-and-night incremental contribution, excluding shared night fixed costs, declined by ₹1.57 lakh. The demand lift also fell from 36.57% in Week 1 to −0.03% in Week 8, with statistically significant evidence of a declining treatment effect (p = 5.47 × 10⁻⁹).

**3. Customer demand justifies selective retention, not universal expansion.**

The night repeat rate is 85.72% among customers with at least one night order. However, all four cities remain contribution-negative at night.

Hyderabad and Gurugram account for approximately 83.8% of night contribution losses, while Bengaluru is closest to break-even at −₹1.77 per order.

## Recommended 30-Day Action Plan

| Priority | Management action |
|---|---|
| Immediate | Pause expansion of blanket free delivery. |
| Week 1 | Review store-level losses in Hyderabad and Gurugram. |
| Weeks 2–3 | Pilot minimum-basket thresholds and targeted promotions in Bengaluru. |
| Week 4 | Review incremental contribution, repeat usage and service quality before scaling. |

**Success criteria:** Non-negative night contribution per order, positive incremental promotional contribution and night on-time delivery of at least 80%.

## Risks and Limitations

- Eight weeks of post-launch data limit generalization.
- Randomization checks support, but do not prove, valid assignment.
- Secondary experiment comparisons are exploratory.
- Repeat usage does not establish long-term retention or the causal impact of night delivery.
- Break-even assumes stable variable margins, fixed costs and sufficient capacity.
- Allocated fixed costs are not necessarily avoidable through store closures.
- Contribution follows the supplied cost-sheet definition; refunds are separately reflected in net GMV.

---

**Final recommendation:** Prioritize profitable demand over order-volume growth.

**Evidence:** `unit_economics_summary.csv`, `city_profitability.csv`, `experiment_analysis.json`, `experiment_novelty_effect.csv`, `forecast_summary.json` and `business_answers.csv`.

*Prepared by Janani G | Midnight Metrics — Night Commerce Intelligence*