import json
import pathlib

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error

FEATURES = ["temperature_celsius", "hour_of_day", "day_of_week", "is_holiday"]
DATA_PATH = pathlib.Path(__file__).resolve().parent.parent / "data" / "de_load_hourly.csv"
TEST_START = "2019-10-01"  # chronological holdout: everything from here on is unseen


def load_data(path=DATA_PATH) -> pd.DataFrame:
    """Real hourly German load (ENTSO-E via OPSD) joined with ERA5 temperature."""
    return pd.read_csv(path, parse_dates=["utc_timestamp"], index_col="utc_timestamp")


def train_and_save_model(export_path: str = "model.joblib"):
    df = load_data()
    train, test = df[df.index < TEST_START], df[df.index >= TEST_START]

    model = RandomForestRegressor(n_estimators=100, min_samples_leaf=5, n_jobs=-1, random_state=42)
    model.fit(train[FEATURES], train["load_mw"])

    # Honest evaluation on the unseen final year, vs. a "same hour, same weekday-type" mean baseline.
    pred = model.predict(test[FEATURES])
    base = train.groupby(["hour_of_day", train["day_of_week"] >= 5])["load_mw"].mean()
    base_pred = [base[(h, d >= 5)] for h, d in zip(test["hour_of_day"], test["day_of_week"])]
    metrics = {
        "train_rows": len(train), "test_rows": len(test), "test_start": TEST_START,
        "mae_mw": round(mean_absolute_error(test["load_mw"], pred), 1),
        "mape_pct": round(100 * mean_absolute_percentage_error(test["load_mw"], pred), 2),
        "baseline_mae_mw": round(mean_absolute_error(test["load_mw"], base_pred), 1),
    }
    print("Holdout metrics:", json.dumps(metrics))

    # Refit on everything before exporting so the served model uses all available data.
    model.fit(df[FEATURES], df["load_mw"])
    joblib.dump(model, export_path)
    print(f"Model saved successfully to {export_path}")
    return metrics


if __name__ == "__main__":
    train_and_save_model()
