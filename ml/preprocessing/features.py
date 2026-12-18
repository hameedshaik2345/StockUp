"""
Chronological feature engineering for StockUp AI demand forecasting.

All lag and rolling features are strictly causal (shifted by >= 1 day)
to prevent future data leakage across train, validation, and test splits.
"""

from __future__ import annotations

from datetime import date
import math
from typing import Sequence

import numpy as np
import pandas as pd

from ml.data_generation.generate_dataset import festival_signal

FEATURE_COLUMNS: list[str] = [
    "day_of_week",
    "month",
    "day_of_month",
    "is_weekend",
    "is_month_start",
    "is_festival",
    "seasonal_sin",
    "seasonal_cos",
    "category_code",
    "unit_price",
    "price_change_pct",
    "lag_1",
    "lag_7",
    "lag_14",
    "rolling_mean_7",
    "rolling_mean_14",
    "rolling_mean_30",
    "rolling_std_7",
    "product_hist_mean",
]


def build_category_mapping(categories: Sequence[str]) -> dict[str, int]:
    unique = sorted(set(categories))
    return {cat: idx for idx, cat in enumerate(unique)}


def add_calendar_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    dates = pd.to_datetime(out["sale_date"])
    out["day_of_week"] = dates.dt.weekday
    out["month"] = dates.dt.month
    out["day_of_month"] = dates.dt.day
    out["is_weekend"] = (out["day_of_week"] >= 5).astype(int)
    out["is_month_start"] = (out["day_of_month"] <= 7).astype(int)
    out["seasonal_sin"] = np.sin(2.0 * np.pi * out["month"] / 12.0)
    out["seasonal_cos"] = np.cos(2.0 * np.pi * out["month"] / 12.0)

    # Festival lookup per unique date (fast)
    unique_dates = dates.dt.date.unique()
    fest_map = {d: festival_signal(d)[0] for d in unique_dates}
    out["is_festival"] = dates.dt.date.map(fest_map).astype(int)
    return out


def build_features(
    sales_df: pd.DataFrame,
    category_mapping: dict[str, int] | None = None,
    drop_initial_na: bool = True,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Build strictly causal lag, rolling, price, and calendar features."""
    if category_mapping is None:
        category_mapping = build_category_mapping(sales_df["category"].tolist())

    df = sales_df.copy()
    df["sale_date"] = pd.to_datetime(df["sale_date"])
    df = df.sort_values(["store_id", "product_id", "sale_date"]).reset_index(drop=True)
    df = add_calendar_features(df)
    df["category_code"] = df["category"].map(lambda c: category_mapping.get(c, -1)).astype(int)

    grp_cols = ["store_id", "product_id"]
    grouped_sales = df.groupby(grp_cols)["units_sold"]
    grouped_price = df.groupby(grp_cols)["unit_price"]

    # Strictly causal shifts (>= 1)
    df["lag_1"] = grouped_sales.shift(1)
    df["lag_7"] = grouped_sales.shift(7)
    df["lag_14"] = grouped_sales.shift(14)

    shifted_sales = grouped_sales.shift(1)
    df["rolling_mean_7"] = shifted_sales.groupby([df["store_id"], df["product_id"]]).transform(
        lambda s: s.rolling(7, min_periods=1).mean()
    )
    df["rolling_mean_14"] = shifted_sales.groupby([df["store_id"], df["product_id"]]).transform(
        lambda s: s.rolling(14, min_periods=1).mean()
    )
    df["rolling_mean_30"] = shifted_sales.groupby([df["store_id"], df["product_id"]]).transform(
        lambda s: s.rolling(30, min_periods=1).mean()
    )
    df["rolling_std_7"] = (
        shifted_sales.groupby([df["store_id"], df["product_id"]])
        .transform(lambda s: s.rolling(7, min_periods=2).std())
        .fillna(0.0)
    )
    df["product_hist_mean"] = shifted_sales.groupby([df["store_id"], df["product_id"]]).transform(
        lambda s: s.expanding(min_periods=1).mean()
    )

    shifted_price = grouped_price.shift(1)
    rolling_price_30 = shifted_price.groupby([df["store_id"], df["product_id"]]).transform(
        lambda s: s.rolling(30, min_periods=1).mean()
    )
    df["price_change_pct"] = ((df["unit_price"] - rolling_price_30) / rolling_price_30.replace(0, np.nan)).fillna(0.0)

    if drop_initial_na:
        df = df.dropna(subset=["lag_14"]).reset_index(drop=True)
    else:
        for col in ["lag_1", "lag_7", "lag_14", "rolling_mean_7", "rolling_mean_14", "rolling_mean_30", "product_hist_mean"]:
            df[col] = df[col].fillna(0.0)

    return df, category_mapping


def build_single_step_feature_row(
    target_date: date,
    history_values: Sequence[float],
    unit_price: float,
    baseline_price: float,
    category: str,
    category_mapping: dict[str, int],
) -> dict[str, float]:
    """Compute one feature row for recursive multi-step forecasting."""
    n = len(history_values)
    dow = target_date.weekday()
    month = target_date.month
    dom = target_date.day
    is_fest, _, _ = festival_signal(target_date)

    lag_1 = float(history_values[-1]) if n >= 1 else 0.0
    lag_7 = float(history_values[-7]) if n >= 7 else float(np.mean(history_values)) if n > 0 else 0.0
    lag_14 = float(history_values[-14]) if n >= 14 else float(np.mean(history_values)) if n > 0 else 0.0

    w7 = history_values[-7:] if n >= 1 else [0.0]
    w14 = history_values[-14:] if n >= 1 else [0.0]
    w30 = history_values[-30:] if n >= 1 else [0.0]

    price_chg = (unit_price - baseline_price) / baseline_price if baseline_price > 0 else 0.0

    return {
        "day_of_week": float(dow),
        "month": float(month),
        "day_of_month": float(dom),
        "is_weekend": float(1 if dow >= 5 else 0),
        "is_month_start": float(1 if dom <= 7 else 0),
        "is_festival": float(is_fest),
        "seasonal_sin": math.sin(2.0 * math.pi * month / 12.0),
        "seasonal_cos": math.cos(2.0 * math.pi * month / 12.0),
        "category_code": float(category_mapping.get(category, -1)),
        "unit_price": float(unit_price),
        "price_change_pct": float(price_chg),
        "lag_1": lag_1,
        "lag_7": lag_7,
        "lag_14": lag_14,
        "rolling_mean_7": float(np.mean(w7)),
        "rolling_mean_14": float(np.mean(w14)),
        "rolling_mean_30": float(np.mean(w30)),
        "rolling_std_7": float(np.std(w7, ddof=1)) if len(w7) > 1 else 0.0,
        "product_hist_mean": float(np.mean(history_values)) if n > 0 else 0.0,
    }
