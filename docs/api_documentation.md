# StockUp AI — REST API Documentation

Base URL: `http://localhost:8000/api/v1`  
Interactive Swagger UI: `http://localhost:8000/docs`

## Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Health check with DB and ML bundle status |
| `GET` | `/stores` | List all 5 seeded synthetic kirana stores |
| `POST` | `/demo/launch` | Launch the default demo merchant session (`STR-001`) |
| `POST` | `/demo/reset` | Reset SQLite database back to synthetic seed |
| `GET` | `/stores/{store_id}` | Get store profile and alert thresholds |
| `PATCH` | `/stores/{store_id}/settings` | Update merchant profile & stock/expiry thresholds |
| `GET` | `/dashboard/{store_id}` | Dashboard KPIs, trends, category distribution, top products, alerts (`range=7d\|30d\|90d\|custom`) |
| `GET` | `/products/{store_id}` | Search, filter, and sort store inventory |
| `POST` | `/products/{store_id}` | Add a new SKU |
| `PUT` | `/products/{store_id}/{product_id}` | Edit product metadata or stock |
| `DELETE` | `/products/{store_id}/{product_id}` | Delete product from store inventory |
| `POST` | `/products/{store_id}/{product_id}/adjust` | Record manual stock adjustment movement |
| `GET` | `/products/{store_id}/{product_id}/history` | Purchase, movement, and price history for a SKU |
| `POST` | `/sales/{store_id}` | Record a product sale and decrement stock |
| `GET` | `/products/{store_id}/export/csv` | Export inventory table as CSV |
| `GET` | `/invoices/samples` | List 6 downloadable synthetic demo invoices |
| `GET` | `/invoices/samples/{filename}` | Download a synthetic demo invoice |
| `POST` | `/invoices/{store_id}/upload-ocr` | Upload JPG/PNG/PDF invoice, run OCR & consistency checks |
| `POST` | `/invoices/{store_id}/run-sample-ocr/{filename}` | Run OCR pipeline directly on a synthetic sample invoice |
| `POST` | `/invoices/confirm` | Save verified invoice and update product stock atomically (rejects duplicates with `409`) |
| `GET` | `/invoices/{store_id}` | List saved purchase invoices |
| `GET` | `/forecast/model-evaluation` | Validation and held-out test metrics across all 3 models |
| `GET` | `/forecast/{store_id}/{product_id}` | Multi-step demand forecast (`horizon=7\|14\|30`, `model=best\|xgboost\|random_forest\|moving_average`) |
| `GET` | `/stockouts/{store_id}` | Depletion dates, shortages, coverage days, and plain-language explanations |
| `GET` | `/insights/{store_id}` | Auto-generated insights across 8 business dimensions |
| `POST` | `/insights/query` | Local SQL-backed natural-language query engine |
| `POST` | `/simulator/what-if` | Hypothetical scenario simulation comparing baseline ML vs simulated trajectory |
| `GET` | `/reports/{store_id}/{report_type}/preview` | Preview tabular report (`inventory`, `demand`, `sales`, `invoices`, `suppliers`, `forecast-performance`) |
| `GET` | `/reports/{store_id}/{report_type}/download` | Download report (`format=csv\|pdf`) |
