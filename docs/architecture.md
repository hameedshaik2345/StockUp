# StockUp AI — System Architecture

## Overview

StockUp AI is a modular local-first inventory intelligence application designed for Indian kirana stores and micro-enterprises. It runs completely locally without mandatory paid APIs or external banking/payment integrations.

```mermaid
flowchart LR
    U[Merchant Browser<br/>React + TypeScript + Tailwind] -->|REST JSON / Multipart| API[FastAPI Backend<br/>Uvicorn]
    API --> DB[(SQLite Database<br/>SQLAlchemy ORM)]
    API --> OCR[Invoice OCR Engine<br/>RapidOCR + OpenCV + PyMuPDF]
    API --> ML[ML Inference Engine<br/>XGBoost / Random Forest / Joblib]
    API --> REP[Report Generator<br/>ReportLab PDF + CSV]
    GEN[Synthetic Data Generator<br/>Fixed Seed 42] --> DB
    GEN --> TRAIN[Chronological ML Pipeline] --> ML
```

## Components

1. **Frontend (`frontend/`)**:
   - Built with React 18, Vite, TypeScript, Tailwind CSS, Recharts, Lucide React, and Framer Motion.
   - Multi-page merchant workspace with collapsible sidebar, date filters, side-by-side OCR review, interactive charts, and responsive mobile drawer.

2. **Backend (`backend/`)**:
   - FastAPI + SQLAlchemy + Pydantic v2 + SQLite (`WAL` mode enabled for concurrency).
   - Dedicated services for inventory transactions, OCR extraction & consistency validation, ML forecasting, stock-out depletion, NLQ insights, what-if scenario simulation, and CSV/PDF reports.

3. **Machine Learning (`ml/`)**:
   - Reproducible synthetic dataset generator (`ml/data_generation/generate_dataset.py`, seed=42).
   - Strictly causal feature engineering (`ml/preprocessing/features.py`) preventing future data leakage.
   - Chronological 70% / 15% / 15% Train / Validation / Test trainer (`ml/training/train_models.py`).
   - Recursive multi-step inference + cold-start fallback (`ml/inference/predictor.py`).
