from pathlib import Path

import joblib
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "flight_delays.csv"
MODEL_FILE = BASE_DIR / "delay_model.joblib"


def main():
    print("Starting flight delay model training...", flush=True)

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_FILE}"
        )

    print("Loading dataset...", flush=True)
    df = pd.read_csv(DATA_FILE, low_memory=False)

    print("Cleaning column names...", flush=True)
    df.columns = df.columns.str.strip().str.upper()

    df = df.rename(columns={
        "FL_DATE": "FlightDate",
        "OP_UNIQUE_CARRIER": "Reporting_Airline",
        "ORIGIN": "Origin",
        "DEST": "Dest",
        "CRS_DEP_TIME": "CRSDepTime",
        "DEP_DELAY_NEW": "DepDelayMinutes",
        "CANCELLED": "Cancelled",
        "DISTANCE": "Distance",
    })

    required = [
        "FlightDate",
        "Reporting_Airline",
        "Origin",
        "Dest",
        "CRSDepTime",
        "DepDelayMinutes",
        "Cancelled",
        "Distance",
    ]

    missing = [col for col in required if col not in df.columns]

    if missing:
        raise ValueError(
            f"CSV is missing columns: {missing}"
        )

    df = df[required].copy()

    print("Processing flight data...", flush=True)

    for col in ["Cancelled", "DepDelayMinutes",
                "CRSDepTime", "Distance"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df[
        (df["Cancelled"] == 0)
        & df["DepDelayMinutes"].notna()
    ].copy()

    df["FlightDate"] = pd.to_datetime(
        df["FlightDate"], errors="coerce"
    )

    df = df.dropna(subset=["FlightDate"])

    df["Month"] = df["FlightDate"].dt.month
    df["DayOfWeek"] = df["FlightDate"].dt.dayofweek

    hhmm = df["CRSDepTime"]

    valid_time = (
        (hhmm >= 0)
        & (hhmm <= 2359)
        & ((hhmm % 100) < 60)
    )

    df["ScheduledHour"] = (hhmm // 100).where(valid_time)
    df["ScheduledMinute"] = (hhmm % 100).where(valid_time)

    df["IsDelayed15"] = (
        df["DepDelayMinutes"] > 15
    ).astype(int)

    features = [
        "Reporting_Airline",
        "Origin",
        "Dest",
        "Month",
        "DayOfWeek",
        "ScheduledHour",
        "ScheduledMinute",
        "Distance",
    ]

    df = df.dropna(
        subset=["Reporting_Airline", "Origin", "Dest"]
    )

    if len(df) < 100:
        raise ValueError("Too few usable rows.")

    X = df[features]
    y = df["IsDelayed15"]

    if y.nunique() < 2:
        raise ValueError(
            "Dataset must contain both delayed "
            "and non-delayed flights."
        )

    print("Splitting dataset...", flush=True)

    df_indices = df.sort_values("FlightDate").index
    split_at = int(len(df_indices) * 0.8)

    train_indices = df_indices[:split_at]
    test_indices = df_indices[split_at:]

    X_train = X.loc[train_indices]
    X_test = X.loc[test_indices]

    y_train = y.loc[train_indices]
    y_test = y.loc[test_indices]

    categorical = [
        "Reporting_Airline",
        "Origin",
        "Dest",
    ]

    numeric = [
        "Month",
        "DayOfWeek",
        "ScheduledHour",
        "ScheduledMinute",
        "Distance",
    ]

    preprocess = ColumnTransformer([
        (
            "categorical",
            Pipeline([
                (
                    "imputer",
                    SimpleImputer(strategy="most_frequent"),
                ),
                (
                    "encoder",
                    OneHotEncoder(handle_unknown="ignore"),
                ),
            ]),
            categorical,
        ),
        (
            "numeric",
            Pipeline([
                (
                    "imputer",
                    SimpleImputer(strategy="median"),
                ),
                ("scaler", StandardScaler()),
            ]),
            numeric,
        ),
    ])

    model = Pipeline([
        ("preprocess", preprocess),
        (
            "classifier",
            LogisticRegression(
                max_iter=1000,
                class_weight="balanced",
            ),
        ),
    ])

    print("Training Logistic Regression model...", flush=True)

    model.fit(X_train, y_train)

    print("Evaluating model...", flush=True)

    probabilities = model.predict_proba(X_test)[:, 1]
    predictions = (probabilities >= 0.5).astype(int)

    print(f"Training rows: {len(X_train):,}")
    print(f"Testing rows: {len(X_test):,}")

    print(
        "Accuracy:",
        round(accuracy_score(y_test, predictions), 3),
    )

    if y_test.nunique() == 2:
        print(
            "ROC-AUC:",
            round(roc_auc_score(y_test, probabilities), 3),
        )

    print(
        classification_report(
            y_test,
            predictions,
            zero_division=0,
        )
    )

    print("Saving trained model...", flush=True)

    joblib.dump({
        "model": model,
        "features": features,
        "target": "departure_delay_over_15_minutes",
        "threshold_minutes": 15,
    }, MODEL_FILE)

    print(f"Saved model to: {MODEL_FILE}", flush=True)
    print("Training completed successfully!", flush=True)


if __name__ == "__main__":  
    main()
    