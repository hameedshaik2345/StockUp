from __future__ import annotations

import csv
import io
import json
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.models.entities import DailySale, Distributor, Product, PurchaseInvoice, Store
from backend.app.services.analytics_service import get_stockout_predictions
from backend.app.services.inventory_service import list_products
from ml.inference.predictor import load_model_bundle


def get_report_payload(db: Session, store_id: str, report_type: str) -> dict[str, Any]:
    store = db.scalar(select(Store).where(Store.store_id == store_id))
    store_name = store.store_name if store else store_id

    if report_type == "inventory":
        items = list_products(db, store_id)
        headers = ["Product ID", "Product Name", "Category", "Stock", "Avg Daily", "Coverage (d)", "Status", "Buy (INR)", "Sell (INR)"]
        rows = [
            [
                i["product_id"],
                i["product_name"],
                i["category"],
                i["available_units"],
                i["average_daily_sales"],
                i["coverage_days"] if i["coverage_days"] is not None else "N/A",
                i["status"],
                i["purchase_price"],
                i["selling_price"],
            ]
            for i in items
        ]
        return {"title": f"Inventory Valuation & Health Report - {store_name}", "headers": headers, "rows": rows}

    if report_type == "demand":
        stockout = get_stockout_predictions(db, store_id, horizon_days=14, status_filter="all")
        headers = ["Product ID", "Product Name", "Category", "Stock", "14d Demand", "Shortage", "Coverage (d)", "Stockout Date", "Status"]
        rows = [
            [
                i["product_id"],
                i["product_name"],
                i["category"],
                i["current_stock"],
                i["predicted_demand"],
                i["expected_shortage"],
                i["coverage_days"],
                i["estimated_stockout_date"] or "Safe (>90d)",
                i["status"],
            ]
            for i in stockout["items"]
        ]
        return {"title": f"14-Day Product Demand & Depletion Report - {store_name}", "headers": headers, "rows": rows}

    if report_type == "sales":
        sales = db.execute(
            select(
                DailySale.product_id,
                DailySale.product_name,
                DailySale.category,
                func.sum(DailySale.units_sold).label("units"),
                func.sum(DailySale.revenue).label("revenue"),
                func.avg(DailySale.unit_price).label("avg_price"),
            )
            .where(DailySale.store_id == store_id)
            .group_by(DailySale.product_id, DailySale.product_name, DailySale.category)
            .order_by(desc("revenue"))
        ).all()
        headers = ["Product ID", "Product Name", "Category", "Total Units Sold", "Avg Price (INR)", "Total Revenue (INR)"]
        rows = [
            [r.product_id, r.product_name, r.category, int(r.units), round(float(r.avg_price), 2), round(float(r.revenue), 2)]
            for r in sales
        ]
        return {"title": f"Cumulative Product Sales Report - {store_name}", "headers": headers, "rows": rows}

    if report_type == "invoices":
        invs = db.scalars(
            select(PurchaseInvoice)
            .where(PurchaseInvoice.store_id == store_id)
            .order_by(desc(PurchaseInvoice.invoice_date))
            .limit(120)
        ).all()
        headers = ["Invoice ID", "Invoice No", "Date", "Distributor", "Subtotal (INR)", "Tax (INR)", "Total (INR)", "Source", "Status"]
        rows = [
            [
                i.invoice_id,
                i.invoice_number or "-",
                i.invoice_date,
                i.distributor_name,
                round(i.subtotal, 2),
                round(i.tax_amount, 2),
                round(i.total_amount, 2),
                i.source,
                i.status,
            ]
            for i in invs
        ]
        return {"title": f"Distributor Invoice History Report - {store_name}", "headers": headers, "rows": rows}

    if report_type == "suppliers":
        dists = db.scalars(select(Distributor)).all()
        dist_map = {d.distributor_id: d for d in dists}
        inv_agg = db.execute(
            select(
                PurchaseInvoice.distributor_id,
                PurchaseInvoice.distributor_name,
                func.count(PurchaseInvoice.id).label("inv_count"),
                func.sum(PurchaseInvoice.total_amount).label("spend"),
            )
            .where(PurchaseInvoice.store_id == store_id)
            .group_by(PurchaseInvoice.distributor_id, PurchaseInvoice.distributor_name)
            .order_by(desc("spend"))
        ).all()
        prod_counts = db.execute(
            select(Product.supplier, func.count(Product.id).label("skus"))
            .where(Product.store_id == store_id)
            .group_by(Product.supplier)
        ).all()
        sku_map = {r.supplier: int(r.skus) for r in prod_counts}

        headers = ["Distributor", "City", "Lead Time (d)", "Active SKUs", "Invoices", "Total Spend (INR)"]
        rows = []
        for r in inv_agg:
            d = dist_map.get(r.distributor_id)
            rows.append(
                [
                    r.distributor_name,
                    d.city if d else "Local",
                    d.lead_time_days if d else 2,
                    sku_map.get(r.distributor_name, 0),
                    int(r.inv_count),
                    round(float(r.spend), 2),
                ]
            )
        return {"title": f"Supplier Comparison Report - {store_name}", "headers": headers, "rows": rows}

    # Forecast Performance Report
    bundle = load_model_bundle(str(settings.MODEL_DIR))
    report = bundle["report"]
    headers = ["Model", "Selected", "Val MAE", "Val RMSE", "Val WAPE (%)", "Test MAE", "Test RMSE", "Test WAPE (%)"]
    rows = []
    for k, m in report["metrics"].items():
        rows.append(
            [
                m["label"],
                "YES" if k == report["selected_model"] else "No",
                m["validation"]["mae"],
                m["validation"]["rmse"],
                m["validation"]["wape"],
                m["test"]["mae"],
                m["test"]["rmse"],
                m["test"]["wape"],
            ]
        )
    return {"title": "ML Demand Forecast Model Evaluation Report", "headers": headers, "rows": rows}


def render_report_csv(payload: dict[str, Any]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([payload["title"]])
    writer.writerow(payload["headers"])
    for row in payload["rows"]:
        writer.writerow(row)
    return buf.getvalue()


def render_report_pdf(payload: dict[str, Any]) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )
    styles = getSampleStyleSheet()
    elements = [
        Paragraph(f"<b>StockUp AI</b> — {payload['title']}", styles["Heading2"]),
        Paragraph(
            "Generated from synthetic merchant dataset for demonstration purposes. All currency values in INR.",
            styles["Normal"],
        ),
        Spacer(1, 8),
    ]

    # Limit PDF table rows to top 60 for clean readable layout
    table_data = [payload["headers"]] + [[str(c)[:34] for c in r] for r in payload["rows"][:60]]
    table = Table(table_data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#102A43")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F6F8FC")]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)
    return buf.getvalue()
