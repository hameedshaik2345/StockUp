from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, Response
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.database.seed import init_db_and_seed
from backend.app.database.session import get_db
from backend.app.models.entities import Distributor, InvoiceItem, Product, PurchaseInvoice, Store
from backend.app.schemas.api import (
    InvoiceConfirmRequest,
    NLQueryRequest,
    ProductCreate,
    ProductUpdate,
    RecordSaleRequest,
    StockAdjustmentRequest,
    StoreOut,
    StoreSettingsUpdate,
    WhatIfSimulationRequest,
)
from backend.app.services.analytics_service import (
    answer_natural_language_query,
    generate_business_insights,
    get_dashboard_data,
    get_product_forecast,
    get_stockout_predictions,
    run_what_if_simulation,
)
from backend.app.services.inventory_service import (
    adjust_stock,
    confirm_and_save_invoice,
    create_product,
    delete_product,
    export_inventory_csv,
    get_product_history,
    list_products,
    record_sale,
    update_product,
)
from backend.app.services.ocr_service import (
    extract_text_from_document,
    parse_invoice_fields,
    run_consistency_checks,
    save_uploaded_invoice_file,
)
from backend.app.services.report_service import (
    get_report_payload,
    render_report_csv,
    render_report_pdf,
)
from ml.inference.predictor import load_model_bundle

router = APIRouter(prefix="/api/v1")


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict[str, Any]:
    store_count = db.scalar(select(func.count()).select_from(Store)) or 0
    product_count = db.scalar(select(func.count()).select_from(Product)) or 0
    model_loaded = (settings.MODEL_DIR / "forecast_bundle.joblib").exists()
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "stores": int(store_count),
        "products": int(product_count),
        "ml_model_ready": model_loaded,
    }


@router.get("/stores", response_model=list[StoreOut])
def list_stores(db: Session = Depends(get_db)) -> list[Store]:
    return list(db.scalars(select(Store).order_by(Store.store_id.asc())).all())


@router.post("/demo/launch")
def launch_demo_session(db: Session = Depends(get_db)) -> dict[str, Any]:
    demo_store = db.scalar(select(Store).where(Store.is_demo_default == True))  # noqa: E712
    if not demo_store:
        demo_store = db.scalar(select(Store).order_by(Store.store_id.asc()))
    if not demo_store:
        raise HTTPException(status_code=404, detail="No seeded demo store found.")
    return {
        "session_type": "isolated_demo",
        "store_id": demo_store.store_id,
        "merchant_name": demo_store.merchant_name,
        "store_name": demo_store.store_name,
        "location": demo_store.location,
        "currency": demo_store.currency,
    }


@router.post("/demo/reset")
def reset_demo_data(db: Session = Depends(get_db)) -> dict[str, Any]:
    counts = init_db_and_seed(db, force_reset=True)
    return {"message": "Demo dataset reloaded from synthetic baseline.", "counts": counts}


@router.get("/stores/{store_id}", response_model=StoreOut)
def get_store(store_id: str, db: Session = Depends(get_db)) -> Store:
    store = db.scalar(select(Store).where(Store.store_id == store_id))
    if not store:
        raise HTTPException(status_code=404, detail="Store not found.")
    return store


@router.patch("/stores/{store_id}/settings", response_model=StoreOut)
def update_store_settings(
    store_id: str, payload: StoreSettingsUpdate, db: Session = Depends(get_db)
) -> Store:
    store = db.scalar(select(Store).where(Store.store_id == store_id))
    if not store:
        raise HTTPException(status_code=404, detail="Store not found.")
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(store, field, val)
    db.commit()
    db.refresh(store)
    return store


@router.get("/distributors")
def list_distributors(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(select(Distributor).order_by(Distributor.distributor_id.asc())).all()
    return [
        {
            "distributor_id": d.distributor_id,
            "name": d.name,
            "city": d.city,
            "gstin": d.gstin,
            "contact": d.contact,
            "lead_time_days": d.lead_time_days,
        }
        for d in rows
    ]


@router.get("/dashboard/{store_id}")
def dashboard_endpoint(
    store_id: str,
    range: str = Query(default="30d"),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_dashboard_data(db, store_id, range_key=range, start_date=start_date, end_date=end_date)


# ---------------- INVENTORY ---------------- #

@router.get("/products/{store_id}")
def get_products(
    store_id: str,
    search: str = Query(default=""),
    category: str = Query(default=""),
    sort_by: str = Query(default="product_name"),
    sort_order: str = Query(default="asc"),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    return list_products(db, store_id, search=search, category=category, sort_by=sort_by, sort_order=sort_order)


@router.post("/products/{store_id}", status_code=201)
def add_product(store_id: str, payload: ProductCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    return create_product(db, store_id, payload)


@router.put("/products/{store_id}/{product_id}")
def edit_product(
    store_id: str, product_id: str, payload: ProductUpdate, db: Session = Depends(get_db)
) -> dict[str, Any]:
    return update_product(db, store_id, product_id, payload)


@router.delete("/products/{store_id}/{product_id}")
def remove_product(store_id: str, product_id: str, db: Session = Depends(get_db)) -> dict[str, str]:
    return delete_product(db, store_id, product_id)


@router.post("/products/{store_id}/{product_id}/adjust")
def adjust_product_stock(
    store_id: str,
    product_id: str,
    payload: StockAdjustmentRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return adjust_stock(db, store_id, product_id, payload)


@router.get("/products/{store_id}/{product_id}/history")
def product_history(store_id: str, product_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    return get_product_history(db, store_id, product_id)


@router.post("/sales/{store_id}")
def post_sale(store_id: str, payload: RecordSaleRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    return record_sale(db, store_id, payload)


@router.get("/products/{store_id}/export/csv")
def download_inventory_csv(store_id: str, db: Session = Depends(get_db)) -> Response:
    csv_text = export_inventory_csv(db, store_id)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=stockup_inventory_{store_id}.csv"},
    )


# ---------------- INVOICE OCR ---------------- #

@router.get("/invoices/samples")
def list_sample_invoices() -> list[dict[str, Any]]:
    manifest_path = settings.SAMPLE_INVOICES_DIR / "manifest.json"
    if not manifest_path.exists():
        return []
    return json.loads(manifest_path.read_text(encoding="utf-8"))


@router.get("/invoices/samples/{filename}")
def download_sample_invoice(filename: str) -> FileResponse:
    safe_path = (settings.SAMPLE_INVOICES_DIR / Path(filename).name).resolve()
    if not safe_path.exists() or safe_path.parent != settings.SAMPLE_INVOICES_DIR.resolve():
        raise HTTPException(status_code=404, detail="Sample invoice not found.")
    return FileResponse(path=str(safe_path), filename=safe_path.name)


@router.get("/invoices/uploads/{filename}")
def serve_uploaded_file(filename: str) -> FileResponse:
    safe_path = (settings.UPLOAD_DIR / Path(filename).name).resolve()
    if not safe_path.exists() or safe_path.parent != settings.UPLOAD_DIR.resolve():
        raise HTTPException(status_code=404, detail="Uploaded document not found.")
    return FileResponse(path=str(safe_path))


@router.post("/invoices/{store_id}/upload-ocr")
async def upload_and_extract_invoice(
    store_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    store = db.scalar(select(Store).where(Store.store_id == store_id))
    if not store:
        raise HTTPException(status_code=404, detail="Store not found.")
    content = await file.read()
    try:
        saved_path, file_hash = save_uploaded_invoice_file(file.filename or "invoice.png", content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    ocr_out = extract_text_from_document(saved_path)
    parsed = parse_invoice_fields(ocr_out["rows"], ocr_out["raw_text"], db, store_id)
    checks = run_consistency_checks(db, store_id, file_hash, parsed)

    return {
        "store_id": store_id,
        "filename": file.filename,
        "saved_filename": saved_path.name,
        "preview_url": f"/api/v1/invoices/uploads/{saved_path.name}",
        "file_hash": file_hash,
        "ocr_engine": ocr_out["engine"],
        "ocr_confidence": ocr_out["confidence"],
        "raw_text": ocr_out["raw_text"],
        "extracted": parsed,
        "consistency_checks": checks,
    }


@router.post("/invoices/{store_id}/run-sample-ocr/{filename}")
def run_ocr_on_sample_invoice(
    store_id: str,
    filename: str,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    sample_path = (settings.SAMPLE_INVOICES_DIR / Path(filename).name).resolve()
    if not sample_path.exists() or sample_path.parent != settings.SAMPLE_INVOICES_DIR.resolve():
        raise HTTPException(status_code=404, detail="Sample invoice not found.")
    content = sample_path.read_bytes()
    saved_path, file_hash = save_uploaded_invoice_file(sample_path.name, content)
    ocr_out = extract_text_from_document(saved_path)
    parsed = parse_invoice_fields(ocr_out["rows"], ocr_out["raw_text"], db, store_id)
    checks = run_consistency_checks(db, store_id, file_hash, parsed)

    return {
        "store_id": store_id,
        "filename": sample_path.name,
        "saved_filename": saved_path.name,
        "preview_url": f"/api/v1/invoices/uploads/{saved_path.name}",
        "file_hash": file_hash,
        "ocr_engine": ocr_out["engine"],
        "ocr_confidence": ocr_out["confidence"],
        "raw_text": ocr_out["raw_text"],
        "extracted": parsed,
        "consistency_checks": checks,
    }


@router.post("/invoices/confirm")
def confirm_invoice(payload: InvoiceConfirmRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    return confirm_and_save_invoice(db, payload)


@router.get("/invoices/{store_id}")
def list_invoices(store_id: str, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    invs = db.scalars(
        select(PurchaseInvoice)
        .where(PurchaseInvoice.store_id == store_id)
        .order_by(desc(PurchaseInvoice.invoice_date), desc(PurchaseInvoice.id))
        .limit(80)
    ).all()
    results = []
    for inv in invs:
        item_count = db.scalar(
            select(func.count()).select_from(InvoiceItem).where(InvoiceItem.invoice_id == inv.invoice_id)
        )
        results.append(
            {
                "invoice_id": inv.invoice_id,
                "invoice_number": inv.invoice_number or inv.invoice_id,
                "distributor_name": inv.distributor_name,
                "invoice_date": inv.invoice_date,
                "subtotal": round(inv.subtotal, 2),
                "tax_amount": round(inv.tax_amount, 2),
                "total_amount": round(inv.total_amount, 2),
                "ocr_confidence": inv.ocr_confidence,
                "status": inv.status,
                "source": inv.source,
                "item_count": int(item_count or 0),
                "warnings": json.loads(inv.warnings_json or "[]"),
            }
        )
    return results


# ---------------- FORECASTING & STOCKOUTS ---------------- #

@router.get("/forecast/model-evaluation")
def model_evaluation_summary() -> dict[str, Any]:
    bundle = load_model_bundle(str(settings.MODEL_DIR))
    return bundle["report"]


@router.get("/forecast/{store_id}/{product_id}")
def product_forecast(
    store_id: str,
    product_id: str,
    horizon: int = Query(default=14, ge=7, le=30),
    model: str = Query(default="best"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_product_forecast(db, store_id, product_id, horizon=horizon, model_choice=model)


@router.get("/stockouts/{store_id}")
def stockout_predictions(
    store_id: str,
    horizon: int = Query(default=14, ge=7, le=30),
    status: str = Query(default="all"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return get_stockout_predictions(db, store_id, horizon_days=horizon, status_filter=status)


# ---------------- INSIGHTS, NLQ & SIMULATOR ---------------- #

@router.get("/insights/{store_id}")
def business_insights(store_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    return generate_business_insights(db, store_id)


@router.post("/insights/query")
def nl_query(payload: NLQueryRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    return answer_natural_language_query(db, payload.store_id, payload.question)


@router.post("/simulator/what-if")
def what_if_simulator(payload: WhatIfSimulationRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    return run_what_if_simulation(
        db=db,
        store_id=payload.store_id,
        product_id=payload.product_id,
        horizon_days=payload.horizon_days,
        demand_increase_pct=payload.demand_increase_pct,
        delivery_delay_days=payload.delivery_delay_days,
        existing_inventory_override=payload.existing_inventory_override,
        seasonal_multiplier=payload.seasonal_multiplier,
        replenishment_qty=payload.replenishment_qty,
        normal_lead_time_days=payload.normal_lead_time_days,
    )


# ---------------- REPORTS ---------------- #

@router.get("/reports/{store_id}/{report_type}/preview")
def preview_report(
    store_id: str,
    report_type: str,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    valid_types = {"inventory", "demand", "sales", "invoices", "suppliers", "forecast-performance"}
    if report_type not in valid_types:
        raise HTTPException(status_code=400, detail=f"Invalid report_type. Choose from {sorted(valid_types)}")
    return get_report_payload(db, store_id, report_type)


@router.get("/reports/{store_id}/{report_type}/download")
def download_report(
    store_id: str,
    report_type: str,
    format: str = Query(default="csv"),
    db: Session = Depends(get_db),
) -> Response:
    valid_types = {"inventory", "demand", "sales", "invoices", "suppliers", "forecast-performance"}
    if report_type not in valid_types:
        raise HTTPException(status_code=400, detail=f"Invalid report_type. Choose from {sorted(valid_types)}")
    payload = get_report_payload(db, store_id, report_type)
    if format.lower() == "pdf":
        pdf_bytes = render_report_pdf(payload)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=stockup_{report_type}_{store_id}.pdf"},
        )
    csv_text = render_report_csv(payload)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=stockup_{report_type}_{store_id}.csv"},
    )
