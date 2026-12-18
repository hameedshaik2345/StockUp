# StockUp AI — Inventory Intelligence for Indian Kirana Stores

> **Independent Hackathon Prototype Notice:** StockUp AI was built for the **Paytm Build for India AI Hackathon (Bengaluru)**. It is an independent prototype using completely synthetic merchant data, synthetic distributor invoices, and local open-source machine learning / OCR pipelines. It does **not** integrate real Paytm APIs, banking services, credit/loan recommendations, or live payment settlements, and does **not** claim an official Paytm partnership or real-world deployment.

---

## Team Details

**Team Name:** Team StockUp  
- **Charmi Seera** — Team Lead  
- **Hameed Shaik** — Team Member  

---

## Demo Video

- **Watch the StockUp AI Prototype Walkthrough:** [StockUp AI Demo Video (Google Drive)](https://drive.google.com/file/d/11--lpsR1zVZlIDkVkSQ8G9yNupc7QYcN/view?usp=drive_link)

---

## Project Overview

Indian kirana stores and micro-enterprises manage 100+ daily-moving SKUs across staples, cooking oil, dairy, biscuits, beverages, and household essentials. Most stores still rely on paper distributor invoices and intuition for reordering, leading to:
- Preventable stock-outs ahead of weekends and Indian festival spikes
- Capital locked in slow-moving or overstocked products
- Spoilage from missed near-expiry dairy and packaged items
- Unnoticed distributor price hikes or invoice arithmetic discrepancies

**StockUp AI** solves this with a local-first, full-stack inventory intelligence platform combining:
1. **Merchant Analytics Dashboard** — Database-backed KPIs in INR, 7d/30d/90d/custom date filters, sales trends, category stock distribution, and expiry alerts.
2. **Invoice Intelligence & OCR** — Upload JPG, PNG, or PDF distributor invoices (plus 6 synthetic demo bills), run local open-source RapidOCR + PyMuPDF extraction, review side-by-side, detect duplicate file hashes, arithmetic mismatches, missing fields, and supplier price hikes, and atomically update inventory.
3. **Inventory Management** — Search, category filter, stock sorting, product CRUD, sale recording, purchase/movement ledger history, and CSV export.
4. **AI Demand Forecasting** — Chronological train/validation/test ML pipeline comparing Moving Average Baseline, Random Forest Regressor, and XGBoost Regressor (saved via Joblib) for 7, 14, and 30-day horizons, with cold-start fallback for newly added SKUs.
5. **Stock-Out Depletion Radar** — Estimates stock-out dates, shortage quantities, and days of inventory coverage with grounded plain-language explanations.
6. **AI Business Insights & Local NLQ Engine** — Insights across 8 operational dimensions plus an offline deterministic intent-based natural-language query engine backed by SQLite queries.
7. **What-If Scenario Simulator** — Interactive stress-testing for demand spikes, seasonal multipliers, and supplier delivery delays, separated cleanly from actual ML baselines.
8. **Reports & Export** — Preview and download Inventory, Demand, Sales, Invoice History, Supplier Comparison, and ML Benchmark reports as CSV or PDF.

---

## System Architecture

```mermaid
flowchart LR
    U[Merchant Browser<br/>React + TypeScript + Tailwind] -->|REST JSON / Multipart| API[FastAPI Backend<br/>Uvicorn]
    API --> DB[(SQLite Database<br/>SQLAlchemy ORM)]
    API --> OCR[Invoice OCR Service<br/>RapidOCR + OpenCV + PyMuPDF]
    API --> ML[ML Inference Engine<br/>XGBoost / Random Forest / Joblib]
    API --> REP[Report Generator<br/>ReportLab PDF + CSV]
    GEN[Synthetic Data Generator<br/>Seed 42] --> DB
    GEN --> TRAIN[Chronological ML Pipeline] --> ML
```

---

## Technology Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide React, React Router, Axios, Framer Motion
- **Backend:** Python 3.12, FastAPI, SQLAlchemy, Pydantic v2, SQLite (`WAL` mode), Uvicorn
- **Machine Learning:** Pandas, NumPy, Scikit-learn (`RandomForestRegressor`), XGBoost (`XGBRegressor`), Joblib
- **Invoice Processing & Reports:** RapidOCR (`rapidocr-onnxruntime`), OpenCV, Pillow, PyMuPDF (`fitz`), optional Tesseract OCR, ReportLab

---

## Machine Learning Methodology & Actual Evaluation Results

- **Dataset:** Reproducible synthetic dataset (`ml/data_generation/generate_dataset.py`, fixed seed `42`) spanning **5 fictional kirana stores**, **10 distributors**, **105 products** in the primary demo store (`285` total store-SKU rows across `10` categories), **365 days** (`2025-12-18` to `2026-12-17`, `104,025` daily sales records), **600** purchase invoices, and **7,410** inventory movements with verified stock conservation (`initial + purchased - sold == available_units`).
- **Leakage-Free Features:** Strictly causal shifted lags (`lag_1`, `lag_7`, `lag_14`), trailing shifted rolling averages (`rolling_mean_7`, `rolling_mean_14`, `rolling_mean_30`, `rolling_std_7`), expanding causal product mean, Indian festival calendar indicators, weekend/month-start indicators, cyclical month encoding, category code, and trailing price change percentage.
- **Chronological Split:**
  - Train (70%): `2026-01-01` to `2026-09-02` (`69,825` rows)
  - Validation (15%): `2026-09-03` to `2026-10-25` (`15,105` rows)
  - Held-out Test (15%): `2026-10-26` to `2026-12-17` (`15,105` rows)

### Actual Measured Metrics (`ml/models/evaluation_report.json`)

| Model | Val MAE | Val RMSE | Val WAPE | Test MAE | Test RMSE | Test WAPE |
|---|---:|---:|---:|---:|---:|---:|
| Moving Average Baseline (14d) | 2.1401 | 2.8318 | 34.93% | 2.2215 | 2.9905 | 36.20% |
| Random Forest Regressor | 2.0145 | 2.6665 | 32.88% | 2.0169 | 2.7197 | 32.86% |
| **XGBoost Regressor (Selected)** | **2.0106** | **2.6706** | **32.81%** | **2.0130** | **2.7110** | **32.80%** |

Selection is performed automatically using lowest validation WAPE (tie-breaker: validation RMSE).

---

## Local Natural-Language Query Engine Capabilities

To ensure full offline operation without API keys, `backend/app/services/analytics_service.py` implements an intent-based natural-language query engine (`POST /api/v1/insights/query`) backed directly by SQLite aggregations:
- **Fastest-selling SKUs** (*"Which products are selling fastest?"*)
- **Upcoming stock-outs & reorder priority** (*"Which items may run out next week?"*)
- **Overstocked / slow-moving capital** (*"What products are overstocked?"*)
- **Period-over-period sales comparison** (*"How did my sales change this month?"*)
- **Supplier purchase price increases** (*"Which supplier increased product prices?"*)
- **Near-expiry & wastage alerts** (*"Which products are nearing expiry?"*)
- **SKU & category lookup fallback** for product-specific questions

---

## Screenshots

| Landing Page | Merchant Dashboard |
|---|---|
| ![Landing Page](docs/screenshots/01_landing_page.png) | ![Merchant Dashboard](docs/screenshots/02_merchant_dashboard.png) |

| Invoice OCR & Price Checks | AI Demand Forecasting |
|---|---|
| ![Invoice OCR](docs/screenshots/03_invoice_ocr.png) | ![Demand Forecasting](docs/screenshots/05_demand_forecasting.png) |

| Stock-Out Alerts | AI Insights & Local NLQ |
|---|---|
| ![Stock-Out Alerts](docs/screenshots/06_stockout_alerts.png) | ![AI Insights](docs/screenshots/07_ai_insights_nlq.png) |

| What-If Simulator | Mobile Responsive Dashboard |
|---|---|
| ![What-If Simulator](docs/screenshots/08_whatif_simulator.png) | ![Mobile Dashboard](docs/screenshots/10_mobile_dashboard.png) |

---

## Installation & Local Execution

### Option A: One-Click Windows Launcher
```bat
start.bat
```

### Option B: Manual Setup

1. **Create Python environment & install dependencies:**
```powershell
uv venv .venv --python 3.12
uv pip install -r backend/requirements.txt
```

2. **Generate synthetic dataset, sample invoices, train ML models, and seed SQLite:**
```powershell
.venv\Scripts\python.exe -m ml.data_generation.generate_dataset
.venv\Scripts\python.exe -m ml.data_generation.generate_sample_invoices
.venv\Scripts\python.exe -m ml.training.train_models
.venv\Scripts\python.exe -m backend.app.database.seed
```

3. **Start the FastAPI backend (`http://localhost:8000`):**
```powershell
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

4. **Install & start the React frontend (`http://localhost:5173`):**
```powershell
cd frontend
npm install
npm run dev
```

### Option C: Docker Compose
```bash
docker compose up --build
```

---

## Testing & Verification

```powershell
# Backend API & ML integration tests
.venv\Scripts\python.exe -m pytest -v tests/test_api.py

# Frontend TypeScript check & production build
cd frontend
npm run build
```

---

## Additional Documentation

- [System Architecture](docs/architecture.md)
- [REST API Documentation](docs/api_documentation.md)
- [ML Model Documentation](docs/model_documentation.md)
- [3-Minute Hackathon Demo Guide](docs/demo_guide.md)

---

## Limitations & Future Improvements

- **Synthetic Data Only:** All merchants, distributors, invoices, and 12-month sales logs are synthetically generated (`seed=42`) and do not reflect live store POS telemetry.
- **Document Consistency vs Authenticity:** Automated invoice checks detect internal math errors, missing fields, duplicate uploads, and historical price variances — they do not verify legal GST filing status or invoice authenticity.
- **Local Intent Engine:** The natural-language query module uses deterministic intent routing over SQL queries rather than generative free-form reasoning.
- **Future Work:** Regional language voice/OCR support (Kannada, Hindi, Tamil), WhatsApp reorder drafts for distributors, and live POS/UPI settlement reconciliation connectors with explicit merchant consent.

## License

MIT License — see [LICENSE](LICENSE).
