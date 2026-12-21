from pathlib import Path
import json
import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)

# 1. Load historical data
orders = pd.read_parquet(
    ROOT / "data/processed/order_economics.parquet"
)

orders["date"] = pd.to_datetime(
    orders["date"]
).dt.normalize()

night = orders[
    orders["since_launch"] &
    (orders["period"].str.lower() == "night")
].copy()

daily = (
    night.groupby("date")
    .size()
    .rename("orders")
    .asfreq("D", fill_value=0)
)

# 2. Feature engineering
FEATURES = [
    "trend",
    "weekday_sin",
    "weekday_cos",
    "weekend",
    "lag_1",
    "lag_7",
    "rolling_7"
]


def features(date, history):

    weekday = date.day_of_week

    return {
        "trend": (date - daily.index[0]).days,
        "weekday_sin": np.sin(2 * np.pi * weekday / 7),
        "weekday_cos": np.cos(2 * np.pi * weekday / 7),
        "weekend": int(weekday >= 5),
        "lag_1": history[-1],
        "lag_7": history[-7],
        "rolling_7": np.mean(history[-7:])
    }


def training_data(series):

    rows = []

    for i in range(7, len(series)):

        row = features(
            series.index[i],
            series.iloc[:i].tolist()
        )

        row["target"] = series.iloc[i]
        rows.append(row)

    return pd.DataFrame(rows)


# 3. Chronological train/test split
train = daily.iloc[:-14]
test = daily.iloc[-14:]

train_df = training_data(train)

models = {
    "Seasonal Naive": None,

    "Random Forest": RandomForestRegressor(
        n_estimators=300,
        max_depth=5,
        min_samples_leaf=3,
        random_state=42
    ),

    "Ridge Regression": make_pipeline(
        StandardScaler(),
        Ridge(alpha=10)
    )
}


# 4. Recursive forecasting
def forecast(model, history, dates):

    values = history.tolist()
    predictions = []

    for date in dates:

        if model is None:

            prediction = values[-7]

        else:

            X = pd.DataFrame(
                [features(date, values)]
            )[FEATURES]

            prediction = model.predict(X)[0]

        prediction = max(0, float(prediction))

        predictions.append(prediction)
        values.append(prediction)

    return np.array(predictions)


# 5. Evaluate candidate models
results = []

validation = pd.DataFrame({
    "date": test.index,
    "actual_orders": test.values
})

for name, model in models.items():

    if model is not None:

        model.fit(
            train_df[FEATURES],
            train_df["target"]
        )

    predicted = forecast(
        model,
        train,
        test.index
    )

    mae = mean_absolute_error(
        test,
        predicted
    )

    rmse = np.sqrt(
        mean_squared_error(
            test,
            predicted
        )
    )

    wape = (
        np.abs(test.values - predicted).sum()
        / test.sum() * 100
    )

    results.append({
        "model": name,
        "MAE": mae,
        "RMSE": rmse,
        "WAPE_pct": wape
    })

    validation[name] = predicted


evaluation = pd.DataFrame(
    results
).sort_values("MAE")

best_name = evaluation.iloc[0]["model"]
best_model = models[best_name]


# 6. Refit selected model on full history
full_train = training_data(daily)

if best_model is not None:

    best_model.fit(
        full_train[FEATURES],
        full_train["target"]
    )


# 7. Forecast next 28 days
future_dates = pd.date_range(
    daily.index[-1] + pd.Timedelta(days=1),
    periods=28,
    freq="D"
)

predictions = forecast(
    best_model,
    daily,
    future_dates
)

future = pd.DataFrame({
    "date": future_dates,
    "forecast_orders": np.rint(
        predictions
    ).astype(int)
})

future["forecast_week"] = np.repeat(
    [1, 2, 3, 4],
    7
)


# 8. Financial scenario
variable_cm = night["cm_before_fixed"].mean()

daily_fixed_cost = 16 * 2300

future["estimated_variable_cm"] = (
    future["forecast_orders"] * variable_cm
)

future["estimated_fixed_cost"] = (
    daily_fixed_cost
)

future["estimated_contribution"] = (
    future["estimated_variable_cm"]
    - future["estimated_fixed_cost"]
)

future["break_even_orders"] = int(
    np.ceil(daily_fixed_cost / variable_cm)
)

weekly = future.groupby("forecast_week").agg(
    start_date=("date", "min"),
    end_date=("date", "max"),
    forecast_orders=("forecast_orders", "sum"),
    estimated_variable_cm=(
        "estimated_variable_cm", "sum"
    ),
    estimated_fixed_cost=(
        "estimated_fixed_cost", "sum"
    ),
    estimated_contribution=(
        "estimated_contribution", "sum"
    )
).reset_index()


# 9. Save results
daily.reset_index().to_csv(
    REPORTS / "historical_night_demand.csv",
    index=False
)

evaluation.to_csv(
    REPORTS / "forecast_model_evaluation.csv",
    index=False
)

validation.to_csv(
    REPORTS / "forecast_validation.csv",
    index=False
)

future.to_csv(
    REPORTS / "night_demand_forecast.csv",
    index=False
)

weekly.to_csv(
    REPORTS / "weekly_demand_forecast.csv",
    index=False
)

summary = {
    "selected_model": best_name,

    "historical_days": len(daily),

    "training_days": len(train),

    "validation_days": len(test),

    "forecast_days": 28,

    "forecast_total_orders": int(
        future["forecast_orders"].sum()
    ),

    "estimated_total_contribution": float(
        future["estimated_contribution"].sum()
    ),

    "variable_cm_per_order": float(
        variable_cm
    ),

    "daily_fixed_cost": daily_fixed_cost,

    "daily_break_even_orders": int(
        future["break_even_orders"].iloc[0]
    )
}

with open(
    REPORTS / "forecast_summary.json",
    "w"
) as f:

    json.dump(summary, f, indent=4)


# 10. Validation
assert len(future) == 28

assert (
    future["forecast_orders"] >= 0
).all()

assert (
    future["date"].min() > daily.index.max()
)

assert len(weekly) == 4


# 11. Display results
print("\n" + "=" * 65)
print("MIDNIGHT METRICS - DEMAND FORECASTING")
print("=" * 65)

print("\nMODEL EVALUATION")

print(
    evaluation.round(4).to_string(index=False)
)

print("\nSELECTED MODEL:", best_name)

print("\nFOUR-WEEK FORECAST")

print(
    weekly.round({
        "estimated_variable_cm": 2,
        "estimated_fixed_cost": 2,
        "estimated_contribution": 2
    }).to_string(index=False)
)

print("\nFORECAST SUMMARY")

print(
    json.dumps(summary, indent=4)
)

print("\nAll validation checks passed.")
print("Demand forecasting completed successfully.")