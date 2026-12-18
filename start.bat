@echo off
setlocal
title StockUp AI - Local Launcher

echo ==================================================
echo   StockUp AI - Kirana Inventory Intelligence
echo ==================================================

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Python virtual environment not found at .venv\Scripts\python.exe
    echo Please create it with: uv venv .venv --python 3.12 ^&^& uv pip install -r backend/requirements.txt
    pause
    exit /b 1
)

if not exist "data\synthetic\daily_sales.csv" (
    echo [1/4] Generating synthetic kirana dataset...
    ".venv\Scripts\python.exe" -m ml.data_generation.generate_dataset
)

if not exist "data\sample_invoices\manifest.json" (
    echo [2/4] Generating synthetic sample invoices...
    ".venv\Scripts\python.exe" -m ml.data_generation.generate_sample_invoices
)

if not exist "ml\models\forecast_bundle.joblib" (
    echo [3/4] Training ML demand forecasting models...
    ".venv\Scripts\python.exe" -m ml.training.train_models
)

if not exist "backend\stockup.db" (
    echo [4/4] Initializing SQLite database...
    ".venv\Scripts\python.exe" -m backend.app.database.seed
)

echo.
echo Starting FastAPI Backend on http://localhost:8000 ...
start "StockUp Backend (FastAPI)" cmd /k "call .venv\Scripts\activate.bat && uvicorn backend.app.main:app --host 0.0.0.0 --port 8000"

timeout /t 3 /nobreak > nul

echo Starting Vite React Frontend on http://localhost:5173 ...
start "StockUp Frontend (Vite)" cmd /k "cd frontend && npm run dev"

timeout /t 3 /nobreak > nul
start http://localhost:5173

echo.
echo StockUp AI is running!
echo   Frontend: http://localhost:5173
echo   API Docs: http://localhost:8000/docs
echo.
endlocal
