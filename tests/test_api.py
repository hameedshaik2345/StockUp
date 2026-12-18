from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.core.config import settings
from backend.app.main import app

client = TestClient(app)


def test_health_and_demo_launch():
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["stores"] == 5
    assert data["products"] >= 100
    assert data["ml_model_ready"] is True

    launch = client.post("/api/v1/demo/launch")
    assert launch.status_code == 200
    assert launch.json()["store_id"] == "STR-001"


def test_dashboard_date_filters():
    for r in ("7d", "30d", "90d"):
        res = client.get(f"/api/v1/dashboard/STR-001?range={r}")
        assert res.status_code == 200
        body = res.json()
        assert body["kpis"]["total_products"] >= 100
        assert body["kpis"]["total_sales_revenue"] > 0
        assert len(body["daily_sales_trend"]) > 0

    custom = client.get(
        "/api/v1/dashboard/STR-001?range=custom&start_date=2026-11-01&end_date=2026-11-30"
    )
    assert custom.status_code == 200
    assert custom.json()["date_filter"]["start_date"] == "2026-11-01"


def test_inventory_crud_sale_and_cold_start_forecast():
    # Create new product
    create_res = client.post(
        "/api/v1/products/STR-001",
        json={
            "product_name": "Test ColdStart Millet Mix 500g",
            "category": "Pulses",
            "purchase_price": 80.0,
            "selling_price": 98.0,
            "available_units": 30,
            "supplier": "Deccan Agro Distributors Pvt Ltd",
            "expiry_date": "2027-08-01",
            "average_daily_sales": 2.0,
        },
    )
    assert create_res.status_code == 201
    prod = create_res.json()
    pid = prod["product_id"]

    # Test cold-start fallback forecast on newly created product (< 14d history)
    fc = client.get(f"/api/v1/forecast/STR-001/{pid}?horizon=7")
    assert fc.status_code == 200
    fc_data = fc.json()
    assert fc_data["is_fallback"] is True
    assert len(fc_data["forecast_series"]) == 7

    # Record a sale
    sale_res = client.post(
        "/api/v1/sales/STR-001",
        json={"product_id": pid, "units_sold": 3},
    )
    assert sale_res.status_code == 200
    assert sale_res.json()["product"]["available_units"] == 27

    # Edit product
    edit_res = client.put(
        f"/api/v1/products/STR-001/{pid}",
        json={"selling_price": 102.0},
    )
    assert edit_res.status_code == 200
    assert edit_res.json()["selling_price"] == 102.0

    # History & CSV export
    hist = client.get(f"/api/v1/products/STR-001/{pid}/history")
    assert hist.status_code == 200
    assert len(hist.json()["movements"]) >= 2

    csv_res = client.get("/api/v1/products/STR-001/export/csv")
    assert csv_res.status_code == 200
    assert "Test ColdStart Millet Mix 500g" in csv_res.text

    # Delete product
    del_res = client.delete(f"/api/v1/products/STR-001/{pid}")
    assert del_res.status_code == 200


def test_invoice_ocr_and_duplicate_prevention():
    # 1. Run OCR on arithmetic mismatch sample JPG
    res_err = client.post("/api/v1/invoices/STR-001/run-sample-ocr/sample_invoice_3_arithmetic_error.jpg")
    assert res_err.status_code == 200
    err_data = res_err.json()
    assert err_data["consistency_checks"]["arithmetic_mismatch"] is True

    # 2. Run OCR on PDF sample and confirm save
    res_pdf = client.post("/api/v1/invoices/STR-001/run-sample-ocr/sample_invoice_5_dairy_restock.pdf")
    assert res_pdf.status_code == 200
    pdf_data = res_pdf.json()
    assert len(pdf_data["extracted"]["items"]) >= 3

    confirm_payload = {
        "store_id": "STR-001",
        "distributor_name": pdf_data["extracted"]["distributor_name"],
        "invoice_number": f"TEST-UNIQUE-{pdf_data['file_hash'][:8]}",
        "invoice_date": pdf_data["extracted"]["invoice_date"],
        "subtotal": pdf_data["extracted"]["subtotal"],
        "tax_amount": pdf_data["extracted"]["tax_amount"],
        "total_amount": pdf_data["extracted"]["total_amount"],
        "file_hash": f"hash-{pdf_data['file_hash'][:24]}",
        "file_path": pdf_data["saved_filename"],
        "ocr_confidence": pdf_data["ocr_confidence"],
        "warnings": [],
        "items": pdf_data["extracted"]["items"],
        "allow_duplicate_override": False,
    }
    save_1 = client.post("/api/v1/invoices/confirm", json=confirm_payload)
    assert save_1.status_code == 200

    # Duplicate confirmation with same hash/invoice_number must be rejected (409)
    save_dup = client.post("/api/v1/invoices/confirm", json=confirm_payload)
    assert save_dup.status_code == 409

    # Reset DB back to clean state after test mutation
    reset_res = client.post("/api/v1/demo/reset")
    assert reset_res.status_code == 200


def test_ml_forecast_stockouts_insights_simulator_and_reports():
    # Forecast on seeded product
    fc = client.get("/api/v1/forecast/STR-001/PRD-0012?horizon=14&model=best")
    assert fc.status_code == 200
    body = fc.json()
    assert body["is_fallback"] is False
    assert len(body["forecast_series"]) == 14
    assert "xgboost" in body["model_comparison"]

    # Stock-outs
    so = client.get("/api/v1/stockouts/STR-001?horizon=14")
    assert so.status_code == 200
    assert so.json()["summary_counts"]["Critical"] >= 1

    # Insights & NLQ
    ins = client.get("/api/v1/insights/STR-001")
    assert ins.status_code == 200
    assert len(ins.json()["insights"]) >= 5

    nlq = client.post(
        "/api/v1/insights/query",
        json={"store_id": "STR-001", "question": "Which supplier increased product prices?"},
    )
    assert nlq.status_code == 200
    assert nlq.json()["intent"] == "supplier_price_changes"

    # What-if simulator
    sim = client.post(
        "/api/v1/simulator/what-if",
        json={
            "store_id": "STR-001",
            "product_id": "PRD-0012",
            "horizon_days": 14,
            "demand_increase_pct": 30,
            "delivery_delay_days": 4,
            "seasonal_multiplier": 1.2,
            "replenishment_qty": 30,
        },
    )
    assert sim.status_code == 200
    assert sim.json()["is_hypothetical_simulation"] is True
    assert len(sim.json()["timeline"]) == 14

    # Reports CSV & PDF
    for rtype in ("inventory", "demand", "sales", "invoices", "suppliers", "forecast-performance"):
        prev = client.get(f"/api/v1/reports/STR-001/{rtype}/preview")
        assert prev.status_code == 200
        pdf = client.get(f"/api/v1/reports/STR-001/{rtype}/download?format=pdf")
        assert pdf.status_code == 200
        assert pdf.content[:4] == b"%PDF"
