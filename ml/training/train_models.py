"""
Train and compare demand forecasting models for StockUp AI:
1. Moving Average Baseline (14-day causal trailing average)
2. Random Forest Regressor (scikit-learn)
3. XGBoost Regressor (xgboost)

Uses chronological train / validation / test split with zero future leakage.
Selects the best model strictly from validation WAPE and saves artifacts via Joblib.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor

from ml.evaluation.metrics import compute_metrics
from ml.preprocessing.features import FEATURE_COLUMNS, build_features

SEED = 42


def train_and_evaluate(
    sales_csv: Path,
    model_dir: Path,
) -> dict[str, Any]:
    sales_df = pd.read_csv(sales_csv)
    featured_df, category_mapping = build_features(sales_df, drop_initial_na=True)

    unique_dates = sorted(featured_df["sale_date"].unique())
    n_dates = len(unique_dates)
    train_end_idx = int(n_dates * 0.70)
    val_end_idx = int(n_dates * 0.85)

    train_cutoff = unique_dates[train_end_idx - 1]
    val_cutoff = unique_dates[val_end_idx - 1]

    train_df = featured_df[featured_df["sale_date"] <= train_cutoff].copy()
    val_df = featured_df[
        (featured_df["sale_date"] > train_cutoff) & (featured_df["sale_date"] <= val_cutoff)
    ].copy()
    test_df = featured_df[featured_df["sale_date"] > val_cutoff].copy()

    X_train = train_df[FEATURE_COLUMNS].to_numpy(dtype=np.float32)
    y_train = train_df["units_sold"].to_numpy(dtype=np.float32)

    X_val = val_df[FEATURE_COLUMNS].to_numpy(dtype=np.float32)
    y_val = val_df["units_sold"].to_numpy(dtype=np.float32)

    X_test = test_df[FEATURE_COLUMNS].to_numpy(dtype=np.float32)
    y_test = test_df["units_sold"].to_numpy(dtype=np.float32)

    # 1. Moving Average Baseline (causal rolling_mean_14)
    val_pred_ma = val_df["rolling_mean_14"].to_numpy(dtype=np.float32)
    test_pred_ma = test_df["rolling_mean_14"].to_numpy(dtype=np.float32)

    # 2. Random Forest Regressor
    rf_model = RandomForestRegressor(
        n_estimators=120,
        max_depth=14,
        min_samples_leaf=4,
        random_state=SEED,
        n_jobs=-1,
    )
    rf_model.fit(X_train, y_train)
    val_pred_rf = np.maximum(0.0, rf_model.predict(X_val))
    test_pred_rf = np.maximum(0.0, rf_model.predict(X_test))

    # 3. XGBoost Regressor
    xgb_model = XGBRegressor(
        n_estimators=220,
        max_depth=6,
        learning_rate=0.06,
        subsample=0.85,
        colsample_bytree=0.85,
        reg_lambda=1.5,
        random_state=SEED,
        n_jobs=-1,
        tree_method="hist",
    )
    xgb_model.fit(X_train, y_train)
    val_pred_xgb = np.maximum(0.0, xgb_model.predict(X_val))
    test_pred_xgb = np.maximum(0.0, xgb_model.predict(X_test))

    model_metrics = {
        "moving_average": {
            "label": "Moving Average Baseline (14d)",
            "validation": compute_metrics(y_val, val_pred_ma),
            "test": compute_metrics(y_test, test_pred_ma),
        },
        "random_forest": {
            "label": "Random Forest Regressor",
            "validation": compute_metrics(y_val, val_pred_rf),
            "test": compute_metrics(y_test, test_pred_rf),
        },
        "xgboost": {
            "label": "XGBoost Regressor",
            "validation": compute_metrics(y_test if False else y_val, val_pred_xgb),
            "test": compute_metrics(y_test, test_pred_xgb),
        },
    }

    # Select best model strictly on validation WAPE, tie-break on validation RMSE
    best_model_key = min(
        model_metrics.keys(),
        key=lambda k: (model_metrics[k]["validation"]["wape"], model_metrics[k]["validation"]["rmse"]),
    )

    # Compute residual standard deviation on test set for selected model (used for prediction bands)
    test_preds_map = {
        "moving_average": test_pred_ma,
        "random_forest": test_pred_rf,
        "xgboost": test_pred_xgb,
    }

    # Store per-product test evaluation sample (last 30 days of test period) for actual-vs-predicted UI
    test_eval_df = test_df[["store_id", "product_id", "sale_date", "units_sold"]].copy()
    test_eval_df["pred_moving_average"] = np.round(test_pred_ma, 2)
    test_eval_df["pred_random_forest"] = np.round(test_pred_rf, 2)
    test_eval_df["pred_xgboost"] = np.round(test_pred_xgb, 2)
    test_eval_df["sale_date"] = test_eval_df["sale_date"].dt.strftime("%Y-%m-%d")

    # Feature importances from best tree model (or xgb/rf)
    fi_source = xgb_model if best_model_key == "xgboost" else rf_model
    feature_importances = {
        col: round(float(imp), 4)
        for col, imp in sorted(
            zip(FEATURE_COLUMNS, fi_source.feature_importances_),
            key=lambda x: x[1],
            reverse=True,
        )
    }

    residual_std = {
        k: round(float(np.std(y_test - pred)), 4) for k, pred in test_preds_map.items()
    }

    report: dict[str, Any] = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "seed": SEED,
        "split": {
            "train_rows": int(len(train_df)),
            "val_rows": int(len(val_df)),
            "test_rows": int(len(test_df)),
            "train_start": str(train_df["sale_date"].min().date()),
            "train_end": str(pd.Timestamp(train_cutoff).date()),
            "val_start": str(val_df["sale_date"].min().date()),
            "val_end": str(pd.Timestamp(val_cutoff).date()),
            "test_start": str(test_df["sale_date"].min().date()),
            "test_end": str(test_df["sale_date"].max().date()),
        },
        "selected_model": best_model_key,
        "selected_model_label": model_metrics[best_model_key]["label"],
        "selection_criterion": "Lowest validation WAPE (tie-breaker: validation RMSE)",
        "metrics": model_metrics,
        "residual_std": residual_std,
        "feature_columns": FEATURE_COLUMNS,
        "feature_importances": feature_importances,
    }

    model_dir.mkdir(parents=True, exist_ok=True)
    bundle = {
        "rf_model": rf_model,
        "xgb_model": xgb_model,
        "category_mapping": category_mapping,
        "feature_columns": FEATURE_COLUMNS,
        "report": report,
    }
    joblib.dump(bundle, model_dir / "forecast_bundle.joblib", compress=3)
    test_eval_df.to_parquet(model_dir / "test_predictions.parquet", index=False) if False else test_eval_df.to_csv(
        model_dir / "test_predictions.csv", index=False
    )
    (model_dir / "evaluation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Train StockUp AI demand forecasting models")
    parser.add_argument("--sales-csv", type=Path, default=root / "data" / "synthetic" / "daily_sales.csv")
    parser.add_argument("--model-dir", type=Path, default=root / "ml" / "models")
    args = parser.parse_args()

    result = train_and_evaluate(args.sales_csv, args.model_dir)
    print(json.dumps(result, indent=2))
