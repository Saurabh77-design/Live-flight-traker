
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
from sklearn.model_selection import train_test_split


BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "flight_delays.csv"
MODEL_FILE = BASE_DIR / "delay_model.joblib"


def main():
    print("Starting flight delay model training...")
    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_FILE}\n"
            "Download the CSV and save it in ml/data."
        )

  
df = pd.read_csv(DATA_FILE, low_memory=False)


# Standardize the CSV column names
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
        f"CSV is missing columns: {missing}\n"
        f"Available columns: {list(df.columns)}"
    )


    df = df[required].copy()

    # Keep completed flights with known delay outcomes.
    df["Cancelled"] = pd.to_numeric(
        df["Cancelled"], errors="coerce"
    )
    df["DepDelayMinutes"] = pd.to_numeric(
        df["DepDelayMinutes"], errors="coerce"
    )
    df["CRSDepTime"] = pd.to_numeric(
        df["CRSDepTime"], errors="coerce"
    )
    df["Distance"] = pd.to_numeric(
        df["Distance"], errors="coerce"
    )

    df = df[
        (df["Cancelled"] == 0)
        & df["DepDelayMinutes"].notna()
    ].copy()

    df["FlightDate"] = pd.to_datetime(
        df["FlightDate"], errors="coerce"
    )
    df = df.dropna(subset=["FlightDate"])

    # Features known before departure.
    df["Month"] = df["FlightDate"].dt.month
    df["DayOfWeek"] = df["FlightDate"].dt.dayofweek

    # Convert HHMM scheduled time into minutes after midnight.
    hhmm = df["CRSDepTime"]
    df["ScheduledHour"] = (hhmm // 100).where(
        (hhmm >= 0) & (hhmm <= 2359)
        & ((hhmm % 100) < 60)
    )
    df["ScheduledMinute"] = (hhmm % 100).where(
        (hhmm >= 0) & (hhmm <= 2359)
        & ((hhmm % 100) < 60)
    )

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
        raise ValueError(
            "Too few usable rows. Download a larger dataset."
        )

    X = df[features]
    y = df["IsDelayed15"]

    if y.nunique() < 2:
        raise ValueError(
            "The dataset must contain both delayed "
            "and not-delayed flights."
        )

    # Hold out the latest dates for a more realistic evaluation.
    df_indices = df.sort_values("FlightDate").index
    split_at = int(len(df_indices) * 0.8)

    train_indices = df_indices[:split_at]
    test_indices = df_indices[split_at:]

    X_train, X_test = X.loc[train_indices], X.loc[test_indices]
    y_train, y_test = y.loc[train_indices], y.loc[test_indices]

    categorical = ["Reporting_Airline", "Origin", "Dest"]
    numeric = [
        "Month", "DayOfWeek", "ScheduledHour",
        "ScheduledMinute", "Distance"
    ]

    preprocess = ColumnTransformer([
        (
            "categorical",
            Pipeline([
                ("imputer", SimpleImputer(strategy="most_frequent")),
                ("encoder", OneHotEncoder(handle_unknown="ignore")),
            ]),
            categorical,
        ),
        (
            "numeric",
            Pipeline([
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
            ]),
            numeric,
        ),
    ])

    model = Pipeline([
        ("preprocess", preprocess),
        ("classifier", LogisticRegression(
            max_iter=1000,
            class_weight="balanced",
        )),
    ])

    model.fit(X_train, y_train)

    probabilities = model.predict_proba(X_test)[:, 1]
    predictions = (probabilities >= 0.5).astype(int)

    print(f"Training rows: {len(X_train):,}")
    print(f"Testing rows: {len(X_test):,}")
    print(f"Accuracy: {accuracy_score(y_test, predictions):.3f}")

    if y_test.nunique() == 2:
        print(
            "ROC-AUC:",
            round(roc_auc_score(y_test, probabilities), 3),
        )

    print(classification_report(
        y_test,
        predictions,
        zero_division=0,
    ))

    joblib.dump({
        "model": model,
        "features": features,
        "target": "departure_delay_over_15_minutes",
        "threshold_minutes": 15,
    }, MODEL_FILE)

    print(f"Saved model to: {MODEL_FILE}")


if __name__ == "__main__":
    main()
