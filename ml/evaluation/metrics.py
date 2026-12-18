"""Evaluation metrics for demand forecasting models."""

from __future__ import annotations

import numpy as np


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Compute MAE, RMSE, and WAPE (%) between actual and predicted demand."""
    yt = np.asarray(y_true, dtype=float)
    yp = np.maximum(0.0, np.asarray(y_pred, dtype=float))

    errors = yt - yp
    mae = float(np.mean(np.abs(errors)))
    rmse = float(np.sqrt(np.mean(errors ** 2)))
    denom = float(np.sum(np.abs(yt)))
    wape = float((np.sum(np.abs(errors)) / denom) * 100.0) if denom > 1e-9 else 0.0

    return {
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "wape": round(wape, 2),
    }
