# Bonus 2 — Four-Week Night Demand Forecasting

**Project:** Midnight Metrics  
**Analyst:** Janani G  
**Historical period:** 28 September – 22 November 2026  
**Forecast period:** 23 November – 20 December 2026

## 1. Objective

Forecast four weeks of nighttime order demand, evaluate alternative forecasting models and estimate the financial sustainability of night operations under unchanged operating assumptions.

## 2. Methodology

The analysis uses 56 days of post-launch nighttime delivered order history.

A chronological split was applied:

- Training period: 42 days.
- Validation period: 14 days.
- Forecast horizon: 28 days.

The first seven training observations provide lag history for supervised feature construction.

Three forecasting approaches were evaluated:

- Seasonal Naive baseline.
- Random Forest Regression.
- Ridge Regression.

Engineered features include time trend, cyclical weekday encoding, weekend indicator, previous-day demand, seven-day lag and seven-day rolling average.

Recursive forecasting was used to avoid relying on future observed demand during prediction.

## 3. Model Evaluation

| Model | MAE | RMSE | WAPE |
|---|---:|---:|---:|
| Ridge Regression | 13.5447 | 21.6084 | 2.6689% |
| Random Forest | 16.5955 | 24.0674 | 3.2700% |
| Seasonal Naive | 19.3571 | 27.3326 | 3.8142% |

Ridge Regression was selected based on the lowest validation MAE. It also achieved the lowest RMSE and WAPE.

Compared with the seasonal naive baseline, Ridge Regression reduced MAE by approximately 30.03%.

The selected model was retrained using the complete historical period before generating the 28-day forecast.

## 4. Four-Week Forecast

| Week | Forecast orders | Estimated contribution |
|---|---:|---:|
| 23–29 November | 3,506 | −₹86,824.05 |
| 30 November–6 December | 3,480 | −₹88,090.50 |
| 7–13 December | 3,448 | −₹89,649.21 |
| 14–20 December | 3,417 | −₹91,159.21 |
| Total | 13,851 | −₹3,55,722.96 |

The forecast indicates a gradual decline in weekly nighttime demand.

## 5. Financial Scenario

The financial projection uses the following assumptions:

- Historical variable contribution per order: ₹48.71.
- Night-enabled stores: 16.
- Fixed cost per store-night: ₹2,300.
- Daily fixed operating cost: ₹36,800.
- Four-week fixed operating cost: ₹10,30,400.
- Daily break-even requirement: 756 orders.
- Forecast average daily demand: approximately 495 orders.

Under these assumptions, the projected four-week contribution loss is approximately ₹3.56 lakh.

Average forecast demand remains approximately 34.6% below the daily break-even requirement.

## 6. Business Recommendations

1. Avoid expanding night operating capacity solely to increase order volume.
2. Prioritize improvements in contribution margin per order.
3. Evaluate targeted promotions and minimum basket-value requirements.
4. Review store-level utilization and fixed operating costs.
5. Update the demand forecast as new observations become available.
6. Monitor actual demand against forecast demand before making irreversible operational decisions.

## 7. Limitations

- Only 56 days of post-launch history are available.
- Model selection relies on a single 14-day chronological validation window.
- Validation performance is not an independent estimate of future forecast accuracy.
- Recursive forecasting may accumulate prediction errors over longer horizons.
- External factors such as holidays, weather and promotional changes are not explicitly modelled.
- The model provides point forecasts without calibrated prediction intervals.
- Financial projections assume unchanged variable contribution and fixed costs.
- The forecast represents the period immediately following the dataset cutoff, not a live forecast from the report preparation date.
- Actual orders during the forecast period were not available for verification.

## 8. Conclusion

Ridge Regression achieved the strongest performance among the evaluated forecasting approaches.

The projected demand remains below the operating break-even threshold, suggesting that demand growth alone may not resolve the profitability challenge.

Zippto should prioritize sustainable unit economics, targeted promotions and selective operational optimization.

## Supporting Files

- `src/demand_forecasting.py`
- `reports/historical_night_demand.csv`
- `reports/forecast_model_evaluation.csv`
- `reports/forecast_validation.csv`
- `reports/night_demand_forecast.csv`
- `reports/weekly_demand_forecast.csv`
- `reports/forecast_summary.json`