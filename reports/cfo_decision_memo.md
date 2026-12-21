# MIDNIGHT METRICS
## CFO Decision Memo — Zippto Night Owl

**To:** Chief Financial Officer, Zippto  
**From:** Janani G — Data Analyst  
**Subject:** Night Operations Profitability and Free-Delivery Experiment  
**Analysis Period:** 28 September – 22 November 2026  
**Project:** India AI Open 2026 — Round 2

---

## 1. Executive Summary

Zippto's Night Owl operations demonstrate substantial customer demand but remain financially unsustainable under the current operating and promotional model.

During the eight-week post-launch period, night operations generated 29,343 delivered orders, representing 16.89% of total delivered orders. However, these operations recorded a negative contribution margin of ₹6.32 lakh.

The free-delivery experiment increased night orders per assigned customer by 14.85%, but the additional demand did not compensate for lost delivery-fee revenue and associated variable costs.

**Decision: Retain night operations selectively, restructure the cost model and discontinue expansion of blanket free delivery.**

## 2. Financial Performance

| Metric | Day | Night |
|---|---:|---:|
| Delivered orders | 144,383 | 29,343 |
| Average order value | ₹575.30 | ₹475.08 |
| Net revenue | ₹200.67 lakh | ₹33.37 lakh |
| Contribution margin | ₹140.30 lakh | −₹6.32 lakh |
| Contribution per order | ₹97.17 | −₹21.52 |
| On-time delivery rate | 66.58% | 80.31% |
| Refunded GMV rate | 1.81% | 2.72% |

Night operations demonstrate stronger delivery punctuality but lower basket values, higher refund rates and negative unit economics.

The night store network incurred ₹20.61 lakh in fixed operating costs across 896 store-nights.

## 3. City-Level Profitability

| City | Night orders | CM per order | Total night CM |
|---|---:|---:|---:|
| Bengaluru | 10,070 | −₹1.77 | −₹17,815.72 |
| Mumbai | 8,973 | −₹9.41 | −₹84,421.58 |
| Gurugram | 5,239 | −₹50.65 | −₹2,65,379.95 |
| Hyderabad | 5,061 | −₹52.14 | −₹2,63,896.17 |

Hyderabad and Gurugram account for approximately 83.8% of total night operating losses.

Bengaluru is closest to break-even and represents a suitable market for testing revised pricing and operational strategies.

## 4. Free-Delivery Experiment

The experiment included 42,000 assigned customers using an intent-to-treat analytical framework.

| Metric | Control | Free delivery |
|---|---:|---:|
| Assigned customers | 20,902 | 21,098 |
| Night orders | 13,589 | 15,754 |
| Night orders per customer | 0.6501 | 0.7467 |
| Night conversion | 21.18% | 21.53% |
| Night variable CM per customer | ₹40.30 | ₹27.82 |
| Night CM per customer | −₹5.41 | −₹24.58 |

### Statistical Findings

- Night order lift: 14.85%.
- Demand p-value: 1.66 × 10⁻¹⁰.
- Estimated incremental night orders: 2,038.
- 95% confidence interval for additional night orders per assigned customer: 0.0670 to 0.1262.
- Sample ratio mismatch p-value: 0.3389, assuming equal assignment probability.
- Night conversion p-value: 0.3773.
- Daytime order p-value: 0.2752.

The experiment provides strong evidence of increased night order frequency, but no statistically significant improvement in night customer conversion.

### Financial Impact

The promotion reduced night variable contribution margin by ₹12.48 per assigned customer.

Estimated incremental financial impact:

- Night variable contribution loss: ₹2.63 lakh.
- Combined day and night contribution loss, excluding shared night fixed costs: ₹1.57 lakh.

The estimated combined contribution effect per assigned customer is −₹7.47, with a 95% confidence interval of −₹13.77 to −₹1.16.

These findings indicate that increased order volume alone is insufficient to justify expanding the promotion.

## 5. Break-Even Analysis

At the observed night order volume:

- Total night fixed costs: ₹20,60,800.
- Contribution before night fixed costs: approximately ₹14,29,287.
- Variable contribution per night order: approximately ₹48.71.
- Current night orders: 29,343.
- Estimated break-even night orders: approximately 42,307.
- Required additional demand: approximately 44.2%.

Alternatively, Zippto must improve contribution by approximately ₹21.52 per existing night order to reach break-even at current demand.

These scenarios assume unchanged variable contribution per order, fixed operating costs and sufficient operating capacity. They are illustrative scenarios rather than demand forecasts.

## 6. Strategic Recommendations

### A. Stop Expansion of Blanket Free Delivery

Replace universal free delivery with targeted promotions, partial fee discounts and minimum basket-value requirements.

### B. Introduce City-Specific Strategies

**Bengaluru:** Prioritize break-even pricing experiments and maintain service availability.

**Mumbai:** Improve basket values and optimize rider and store costs.

**Hyderabad and Gurugram:** Conduct store-level profitability reviews before deciding whether to consolidate or reduce night operating capacity.

### C. Improve Basket Economics

Test product bundles, minimum order thresholds and relevant cross-selling opportunities to increase contribution per transaction.

### D. Protect Customer Retention

Approximately 85.72% of customers who placed night orders during the post-launch period placed at least two night orders.

This indicates substantial repeat usage among observed night customers. Avoid abrupt network-wide closures without evaluating customer retention and service accessibility.

### E. Improve Operational Efficiency

Investigate refund drivers, optimize rider allocation and review store-night utilization.

## 7. Proposed 30-Day Action Plan

| Timeline | Action | Proposed owner |
|---|---|---|
| Days 1–7 | Pause expansion of blanket free delivery | Growth Team |
| Days 1–7 | Review Hyderabad and Gurugram store economics | Finance and Operations |
| Days 8–14 | Design targeted pricing experiments | Product and Analytics |
| Days 15–21 | Launch controlled pricing pilots | Growth and Operations |
| Days 22–30 | Review profitability, demand and customer retention | CFO and Analytics |

## 8. Proposed Success Criteria

- Achieve non-negative night contribution margin per order.
- Improve night average order value by at least 10%.
- Reduce night refunded GMV rate below 2%.
- Maintain night on-time delivery at or above 80%.
- Demonstrate positive incremental contribution before expanding promotional campaigns.

These are proposed management targets, not guaranteed outcomes.

## 9. Risks and Limitations

- The dataset represents a limited historical observation period.
- Future demand may differ due to seasonality and changing customer behaviour.
- The sample ratio mismatch test assumes a 50:50 intended allocation.
- Secondary statistical tests are exploratory and are not adjusted for multiple comparisons.
- Shared fixed store costs are distinguished from incremental promotional costs.
- Contribution margin follows the supplied cost-sheet definition; refunds are separately reflected in net GMV.
- City-level profitability comparisons are descriptive and do not establish causality.
- The break-even scenario assumes stable unit economics and operating capacity.

## 10. Final Decision

**Modify Night Owl operations rather than expanding or discontinuing the entire network immediately.**

The evidence demonstrates that customers value late-night delivery, but the existing operating model fails to convert that demand into sustainable contribution.

Zippto should prioritize profitable demand, targeted promotions and city-specific operational efficiency over order-volume growth alone.

---

## Supporting Evidence

- `reports/data_quality_audit.json`
- `reports/unit_economics_summary.csv`
- `reports/city_profitability.csv`
- `reports/business_answers.csv`
- `reports/experiment_group_summary.csv`
- `reports/experiment_statistical_tests.csv`
- `reports/experiment_analysis.json`
- `sql/business_questions.sql`

**Prepared by Janani G**  
Midnight Metrics — Night Commerce Intelligence