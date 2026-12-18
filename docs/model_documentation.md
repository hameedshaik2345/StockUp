# StockUp AI — Machine Learning Methodology & Evaluation

## 1. Problem Formulation
Daily SKU-level demand forecasting across Indian kirana stores: predict daily `units_sold` for horizons of 7, 14, and 30 days using historical product sales, calendar cycles, festival windows, and price movements.

## 2. Leakage-Free Feature Engineering
All lag and rolling features in `ml/preprocessing/features.py` are strictly causal (`.shift(1)` or greater):
- **Calendar**: `day_of_week`, `month`, `day_of_month`, `is_weekend`, `is_month_start` (salary/ration cycle days 1-7), cyclical `seasonal_sin` & `seasonal_cos`
- **Festival Calendar**: `is_festival` (Indian festival calendar: Sankranti, Ugadi, Holi, Eid, Ganesh Chaturthi, Dussehra, Diwali, Christmas/New Year)
- **Product & Price**: `category_code`, `unit_price`, `price_change_pct` (vs trailing shifted 30-day average)
- **Lags & Rolling Windows**: `lag_1`, `lag_7`, `lag_14`, `rolling_mean_7`, `rolling_mean_14`, `rolling_mean_30`, `rolling_std_7`, `product_hist_mean`

## 3. Chronological Split
- **Train (70%)**: `2026-01-01` to `2026-09-02` (69,825 rows)
- **Validation (15%)**: `2026-09-03` to `2026-10-25` (15,105 rows)
- **Held-out Test (15%)**: `2026-10-26` to `2026-12-17` (15,105 rows)

## 4. Actual Evaluation Results (`ml/models/evaluation_report.json`)

| Model | Val MAE | Val RMSE | Val WAPE | Test MAE | Test RMSE | Test WAPE |
|---|---:|---:|---:|---:|---:|---:|
| Moving Average Baseline (14d) | 2.1401 | 2.8318 | 34.93% | 2.2215 | 2.9905 | 36.20% |
| Random Forest Regressor | 2.0145 | 2.6665 | 32.88% | 2.0169 | 2.7197 | 32.86% |
| **XGBoost Regressor (Selected)** | **2.0106** | **2.6706** | **32.81%** | **2.0130** | **2.7110** | **32.80%** |

Selection rule: Lowest validation WAPE (with validation RMSE tie-breaker). Both tree models outperform the moving-average baseline across validation and held-out test splits.

## 5. Cold-Start Fallback & Limitations
- Products with `< 14` days of sales history automatically use a category-calibrated baseline with weekend and festival multipliers (`is_fallback: true`).
- Recursive multi-step forecasts widen uncertainty bands over 14-30 day horizons and cannot anticipate unrecorded external shocks.
