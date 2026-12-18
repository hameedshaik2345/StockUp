# StockUp AI — 3-Minute Hackathon Demo Guide

1. **Launch Demo (`/` -> `/dashboard`)**: Click **Launch Live Merchant Demo** to open Sri Lakshmi Kirana & General Store (Bengaluru) with 105 SKUs and 12 months of synthetic history.
2. **Inspect Dashboard**: Toggle between Last 7 days, Last 30 days, and Last 90 days; review critical shortages, expiry alerts, and sales trends.
3. **Upload & OCR a Sample Invoice (`/invoices`)**: Click **Run OCR** on `sample_invoice_2_price_hike.png` (highlights +14% supplier price increase) or `sample_invoice_3_arithmetic_error.jpg` (flags Rs. 450 arithmetic discrepancy), then test **Confirm & Update Inventory** on `sample_invoice_1_standard.png` and try saving again to show duplicate-hash prevention.
4. **Forecast Demand (`/forecasting`)**: Select *Fortune Sunlite Refined Oil 1L*, switch between 7/14/30-day horizons, compare XGBoost vs Random Forest vs Moving Average, and review the grounded forecast explanation.
5. **Check Stock-Out Radar (`/stockouts`)**: Filter by **Critical** to inspect depletion dates and reorder quantities.
6. **Ask Local Insights (`/insights`)**: Click *"Which supplier increased product prices?"* or type your own question.
7. **Run What-If Simulator (`/simulator`)**: Slide demand increase to `+35%` and supplier delay to `+4 days` to see hypothetical stock-out shift separately from baseline ML predictions.
8. **Download Report (`/reports`)**: Preview and export any CSV or PDF report.
