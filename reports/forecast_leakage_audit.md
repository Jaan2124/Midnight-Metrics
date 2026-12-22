# Midnight Metrics — Forecast Data Leakage Audit

## Objective

Verify that the four-week night demand forecasting pipeline does not use future target information during training, preprocessing or recursive validation.

## Reviewed Implementation

`src/demand_forecasting.py`

## Audit Findings

| Validation Check | Result |
|---|---|
| Chronological training and validation split | PASS |
| Historical lag feature construction | PASS |
| Rolling average excludes current target | PASS |
| Training-only feature scaling during validation | PASS |
| Recursive predictions without future actual values | PASS |
| Model selection before full-history retraining | PASS |
| Forecast horizon begins after historical cutoff | PASS |

## Validation Methodology

The historical dataset contains 56 days of night demand. The first 42 days are used for training, and the remaining 14 days are reserved for chronological validation.

Lag-1, lag-7 and rolling seven-day average features are constructed exclusively from observations preceding each target date.

During recursive validation, predicted values are appended to the available history rather than actual validation-period observations.

StandardScaler is fitted within the Ridge Regression pipeline using training observations only during model evaluation.

## Model Performance

| Model | MAE | RMSE | WAPE |
|---|---:|---:|---:|
| Ridge Regression | 13.5447 | 21.6084 | 2.6689% |
| Random Forest | 16.5955 | 24.0674 | 3.2700% |
| Seasonal Naive | 19.3571 | 27.3326 | 3.8142% |

Ridge Regression was selected based on the lowest validation MAE, providing approximately 30.03% improvement over the seasonal naive baseline.

## Automated Validation

All 30 demand forecasting regression tests passed, covering chronological separation, model selection, metric recalculation, forecast consistency and financial reconciliation.

## Limitations

- The model is evaluated using a single chronological validation window.
- Validation results are used for model selection and are not independent final test results.
- Only 56 days of historical demand are available.
- External factors such as holidays, weather and promotional changes are not explicitly modelled.
- Forecast prediction intervals have not been calibrated.
- Financial projections assume unchanged historical variable contribution and night-store operating costs.
- Break-even calculations require positive variable contribution per order.
- The forecast covers the 28 days following the dataset cutoff, rather than a live forecast relative to the current date.

## Conclusion

No direct future-target leakage was identified during source-code review. The forecasting implementation uses chronological separation, historical features, training-only preprocessing and recursive prediction.

The results support the use of Ridge Regression for conditional short-term demand planning, subject to the documented limitations.