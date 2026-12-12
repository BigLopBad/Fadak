
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


# --------------------------------------------------
# Paths and configuration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

DATA_PATH = ROOT / "data" / "processed" / "divar_clean.csv"
OUTPUT_DIR = ROOT / "models"

TARGET = "total_price_toman"
RANDOM_STATE = 42


# --------------------------------------------------
# Load data
# --------------------------------------------------

def main():

    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")

    df = pd.read_csv(DATA_PATH)

    print(f"Loaded records: {len(df)}")

    # Features used for prediction.
    numeric_features = [
        "area",
        "year_built",
        "rooms",
    ]

    categorical_features = [
        "floor",
        "location",
    ]

    features = numeric_features + categorical_features

    required = features + [TARGET]

    missing = [col for col in required if col not in df.columns]

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    # Convert numeric columns.
    for col in numeric_features + [TARGET]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Remove records without target or area.
    df = df.dropna(subset=[TARGET, "area"])
    df = df[df[TARGET] > 0]
    df = df[df["area"] > 0]

    # Treat categorical fields as strings.
    for col in categorical_features:
        df[col] = df[col].fillna("نامشخص").astype(str)

    X = df[features]
    # Use billion Toman as target unit for easier interpretation.
    y = df[TARGET] / 1_000_000_000

    print(f"Usable records: {len(df)}")

    # --------------------------------------------------
    # Train / Test split
    # --------------------------------------------------

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=RANDOM_STATE,
    )

    print(f"Training records: {len(X_train)}")
    print(f"Test records: {len(X_test)}")

    # --------------------------------------------------
    # Preprocessing
    # --------------------------------------------------

    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])

    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore")),
    ])

    preprocessor = ColumnTransformer([
        ("numeric", numeric_pipeline, numeric_features),
        ("categorical", categorical_pipeline, categorical_features),
    ])

    # --------------------------------------------------
    # Models
    # --------------------------------------------------

    models = {
        "Dummy": DummyRegressor(strategy="median"),

        "LinearRegression": LinearRegression(),

        "Ridge": Ridge(alpha=10.0),

        "RandomForest": RandomForestRegressor(
            n_estimators=300,
            max_depth=5,
            min_samples_leaf=3,
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),
    }

    results = []
    trained_models = {}

    print("\nCross-validation on training data...")
    print("-" * 55)

    # --------------------------------------------------
    # Cross-validation and model selection
    # --------------------------------------------------

    for name, model in models.items():

        pipeline = Pipeline([
            ("preprocessor", preprocessor),
            ("model", model),
        ])

        cv_scores = cross_val_score(
            pipeline,
            X_train,
            y_train,
            cv=5,
            scoring="neg_mean_absolute_error",
            n_jobs=-1,
        )

        cv_mae = -cv_scores.mean()

        results.append({
            "model": name,
            "cv_mae_billion": cv_mae,
        })

        trained_models[name] = pipeline

        print(f"{name:20s} CV MAE: {cv_mae:.3f} billion")

    # Select using training CV only.
    results_df = pd.DataFrame(results).sort_values(
        "cv_mae_billion"
    )

    best_name = results_df.iloc[0]["model"]
    best_model = trained_models[best_name]

    print("\nSelected model:", best_name)

    # --------------------------------------------------
    # Final evaluation on unseen test data
    # --------------------------------------------------

    best_model.fit(X_train, y_train)

    predictions = best_model.predict(X_test)

    mae = mean_absolute_error(y_test, predictions)

    rmse = np.sqrt(
        mean_squared_error(y_test, predictions)
    )

    r2 = r2_score(y_test, predictions)

    print("\nFINAL TEST RESULTS")
    print("-" * 55)
    print(f"Model: {best_name}")
    print(f"MAE:  {mae:.3f} billion Toman")
    print(f"RMSE: {rmse:.3f} billion Toman")
    print(f"R2:   {r2:.4f}")

    # --------------------------------------------------
    # Save outputs
    # --------------------------------------------------

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    joblib.dump(
        best_model,
        OUTPUT_DIR / "best_baseline_model.joblib",
    )

    results_df.to_csv(
        OUTPUT_DIR / "model_comparison.csv",
        index=False,
        encoding="utf-8-sig",
    )

   # Build detailed test predictions for error analysis
    diagnostic = df.loc[
        X_test.index,
        [
            "listing_id",
            "title",
            "location",
            "area",
            "year_built",
            "rooms",
            "floor",
            "total_price_toman"
        ]
    ].copy()

    diagnostic["actual_price_billion"] = y_test
    diagnostic["predicted_price_billion"] = predictions

    diagnostic["signed_error_billion"] = (
        diagnostic["predicted_price_billion"]
        - diagnostic["actual_price_billion"]
    )

    diagnostic["absolute_error_billion"] = (
        diagnostic["signed_error_billion"].abs()
    )

    diagnostic["absolute_percentage_error"] = (
        diagnostic["absolute_error_billion"]
        / diagnostic["actual_price_billion"]
        * 100
    )

    diagnostic = diagnostic.sort_values(
        "absolute_error_billion",
        ascending=False
    )

    diagnostic.to_csv(
        "models/test_predictions.csv",
        index=False,
        encoding="utf-8-sig"
    )

    metrics = {
        "selected_model": best_name,
        "training_records": len(X_train),
        "test_records": len(X_test),
        "test_mae_billion": float(mae),
        "test_rmse_billion": float(rmse),
        "test_r2": float(r2),
    }

    pd.Series(metrics).to_json(
        OUTPUT_DIR / "baseline_metrics.json",
        force_ascii=False,
        indent=4,
    )

    print("\nSaved files:")
    print("- models/best_baseline_model.joblib")
    print("- models/model_comparison.csv")
    print("- models/test_predictions.csv")
    print("- models/baseline_metrics.json")


if __name__ == "__main__":
    main()
