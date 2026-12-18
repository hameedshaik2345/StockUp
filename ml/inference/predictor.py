"""
Demand forecasting inference engine for StockUp AI.

Supports:
- Recursive multi-step forecasting (7, 14, 30 days) for XGBoost, Random Forest, and Moving Average
- Cold-start fallback for newly added products with < 14 days of history
- Actual-vs-predicted held-out test comparison
- Grounded, plain-language demand explanations
"""

from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from ml.data_generation.generate_dataset import festival_signal
from ml.preprocessing.features import FEATURE_COLUMNS, build_single_step_feature_row

MIN_HISTORY_DAYS = 14


@lru_cache(maxsize=2)
def load_model_bundle(model_dir: str) -> dict[str, Any]:
    path = Path(model_dir) / "forecast_bundle.joblib"
    if not path.exists():
        raise FileNotFoundError(f"Trained model bundle not found at {path}")
    return joblib.load(path)


@lru_cache(maxsize=2)
def load_test_predictions(model_dir: str) -> pd.DataFrame:
    path = Path(model_dir) / "test_predictions.csv"
    if not path.exists():
        return pd.DataFrame(columns=["store_id", "product_id", "sale_date", "units_sold"])
    return pd.read_csv(path)


def _predict_step(
    model_key: str,
    bundle: dict[str, Any],
    feature_row: dict[str, float],
    history_values: list[float],
) -> float:
    if model_key == "moving_average":
        window = history_values[-14:] if history_values else [0.0]
        return max(0.0, float(np.mean(window)))

    X = np.array([[feature_row[col] for col in FEATURE_COLUMNS]], dtype=np.float32)
    if model_key == "random_forest":
        return max(0.0, float(bundle["rf_model"].predict(X)[0]))
    if model_key == "xgboost":
        return max(0.0, float(bundle["xgb_model"].predict(X)[0]))
    raise ValueError(f"Unsupported model_key: {model_key}")


def forecast_product_demand(
    model_dir: Path,
    store_id: str,
    product_id: str,
    product_name: str,
    category: str,
    selling_price: float,
    average_daily_sales: float,
    history_rows: list[dict[str, Any]],
    horizon: int = 14,
    model_choice: str = "best",
    category_avg_daily: float = 4.0,
) -> dict[str, Any]:
    """
    Generate multi-step demand forecast for a single product.
    history_rows: chronological list of {"sale_date": "YYYY-MM-DD", "units_sold": int, "unit_price": float}
    """
    bundle = load_model_bundle(str(model_dir))
    report = bundle["report"]
    category_mapping = bundle["category_mapping"]

    selected_best = report["selected_model"]
    active_model_key = selected_best if model_choice == "best" else model_choice
    if active_model_key not in ("moving_average", "random_forest", "xgboost"):
        active_model_key = selected_best

    # Sort and extract history
    hist_sorted = sorted(history_rows, key=lambda r: r["sale_date"])
    hist_values = [float(r["units_sold"]) for r in hist_sorted]
    hist_prices = [float(r.get("unit_price", selling_price)) for r in hist_sorted]

    last_date = (
        date.fromisoformat(hist_sorted[-1]["sale_date"])
        if hist_sorted
        else date(2026, 12, 17)
    )
    baseline_price = float(np.mean(hist_prices[-30:])) if hist_prices else selling_price

    # Cold-start fallback when fewer than MIN_HISTORY_DAYS observations exist
    is_fallback = len(hist_values) < MIN_HISTORY_DAYS
    forecast_points: list[dict[str, Any]] = []
    festivals_in_window: list[str] = []

    if is_fallback:
        base_rate = (
            float(np.mean(hist_values))
            if hist_values
            else (average_daily_sales if average_daily_sales > 0 else category_avg_daily)
        )
        for step in range(1, horizon + 1):
            f_date = last_date + timedelta(days=step)
            is_fest, fest_name, fest_mult = festival_signal(f_date)
            if is_fest and fest_name and fest_name not in festivals_in_window:
                festivals_in_window.append(fest_name)
            dow_mult = 1.18 if f_date.weekday() >= 5 else 0.96
            pred = round(max(0.1, base_rate * dow_mult * fest_mult), 2)
            ma_pred = round(base_rate, 2)
            forecast_points.append(
                {
                    "date": f_date.isoformat(),
                    "predicted_units": pred,
                    "lower_bound": round(max(0.0, pred * 0.70), 2),
                    "upper_bound": round(pred * 1.30, 2),
                    "baseline_ma": ma_pred,
                    "is_weekend": f_date.weekday() >= 5,
                    "is_festival": bool(is_fest),
                    "festival_name": fest_name,
                }
            )
    else:
        # Recursive prediction for active model and Moving Average baseline side-by-side
        sim_hist = list(hist_values)
        ma_hist = list(hist_values)
        res_std = float(report["residual_std"].get(active_model_key, 1.5))

        for step in range(1, horizon + 1):
            f_date = last_date + timedelta(days=step)
            is_fest, fest_name, _ = festival_signal(f_date)
            if is_fest and fest_name and fest_name not in festivals_in_window:
                festivals_in_window.append(fest_name)

            feat_row = build_single_step_feature_row(
                target_date=f_date,
                history_values=sim_hist,
                unit_price=selling_price,
                baseline_price=baseline_price,
                category=category,
                category_mapping=category_mapping,
            )
            pred = _predict_step(active_model_key, bundle, feat_row, sim_hist)
            ma_pred = _predict_step("moving_average", bundle, feat_row, ma_hist)

            sim_hist.append(pred)
            ma_hist.append(ma_pred)

            # Prediction band widens gently with horizon
            band = res_std * (1.0 + 0.04 * step)
            forecast_points.append(
                {
                    "date": f_date.isoformat(),
                    "predicted_units": round(pred, 2),
                    "lower_bound": round(max(0.0, pred - band), 2),
                    "upper_bound": round(pred + band, 2),
                    "baseline_ma": round(ma_pred, 2),
                    "is_weekend": f_date.weekday() >= 5,
                    "is_festival": bool(is_fest),
                    "festival_name": fest_name,
                }
            )

    total_predicted = round(sum(p["predicted_units"] for p in forecast_points), 1)
    avg_predicted_daily = round(total_predicted / max(1, horizon), 2)

    recent_7_avg = round(float(np.mean(hist_values[-7:])) if hist_values else avg_predicted_daily, 2)
    recent_30_avg = round(float(np.mean(hist_values[-30:])) if hist_values else avg_predicted_daily, 2)
    trend_pct = (
        round(((avg_predicted_daily - recent_30_avg) / recent_30_avg) * 100.0, 1)
        if recent_30_avg > 0
        else 0.0
    )

    # Pull actual-vs-predicted held-out test slice for this product
    test_df = load_test_predictions(str(model_dir))
    prod_test = test_df[(test_df["store_id"] == store_id) & (test_df["product_id"] == product_id)].tail(30)
    pred_col = f"pred_{active_model_key}"
    actual_vs_predicted = [
        {
            "date": row["sale_date"],
            "actual": float(row["units_sold"]),
            "predicted": float(row.get(pred_col, row.get("pred_xgboost", 0.0))),
            "moving_average": float(row.get("pred_moving_average", 0.0)),
        }
        for _, row in prod_test.iterrows()
    ]

    # Grounded plain-language explanation
    explanations: list[str] = []
    if is_fallback:
        explanations.append(
            f"{product_name} has only {len(hist_values)} days of recorded sales (fewer than the {MIN_HISTORY_DAYS}-day minimum for lag features), "
            f"so StockUp AI applied a category-calibrated baseline estimate (~{avg_predicted_daily:.1f} units/day) with weekend and calendar adjustments."
        )
    else:
        direction = "increase" if trend_pct >= 3.0 else ("decrease" if trend_pct <= -3.0 else "remain steady")
        explanations.append(
            f"{product_name} demand is projected to {direction} to {avg_predicted_daily:.1f} units/day over the next {horizon} days "
            f"({total_predicted:.0f} units total), compared to a 30-day historical average of {recent_30_avg:.1f} units/day ({trend_pct:+.1f}%)."
        )
        explanations.append(
            f"Recent 7-day sales averaged {recent_7_avg:.1f} units/day; the {report['metrics'][active_model_key]['label']} model "
            f"captures weekday/weekend cycles and rolling momentum."
        )
        if festivals_in_window:
            explanations.append(
                f"Upcoming calendar window includes {', '.join(festivals_in_window)}, which historically elevates {category.lower()} demand."
            )
        if baseline_price > 0 and abs(selling_price - baseline_price) / baseline_price >= 0.04:
            explanations.append(
                f"Current selling price (INR {selling_price:.2f}) reflects a recent shift vs the 30-day baseline (INR {baseline_price:.2f})."
            )

    limitations = [
        "Forecasts are generated from historical product-level sales and calendar signals; sudden unrecorded local events, weather shocks, or competitor promotions are not captured.",
        "Multi-day forecasts (14-30 days) use recursive step-by-step predictions where uncertainty bands widen over longer horizons.",
        "Cold-start products with fewer than 14 days of sales fall back to category-calibrated heuristics until sufficient daily history accumulates.",
    ]

    return {
        "store_id": store_id,
        "product_id": product_id,
        "product_name": product_name,
        "category": category,
        "horizon_days": horizon,
        "model_used": active_model_key,
        "model_label": "Cold-Start Heuristic Fallback" if is_fallback else report["metrics"][active_model_key]["label"],
        "selected_best_model": selected_best,
        "is_fallback": is_fallback,
        "history_days_count": len(hist_values),
        "summary": {
            "total_predicted_units": total_predicted,
            "avg_predicted_daily": avg_predicted_daily,
            "recent_7d_avg": recent_7_avg,
            "recent_30d_avg": recent_30_avg,
            "trend_vs_30d_pct": trend_pct,
        },
        "historical_series": [
            {"date": r["sale_date"], "units_sold": int(r["units_sold"])}
            for r in hist_sorted[-60:]
        ],
        "forecast_series": forecast_points,
        "actual_vs_predicted": actual_vs_predicted,
        "model_comparison": report["metrics"],
        "feature_importances": report["feature_importances"],
        "explanation": " ".join(explanations),
        "limitations": limitations,
    }
