from __future__ import annotations

import csv
import io
import json
import uuid
from datetime import date, timedelta
from typing import Any

from fastapi import HTTPException
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from backend.app.models.entities import (
    DailySale,
    Distributor,
    InventoryMovement,
    InvoiceItem,
    PriceHistory,
    Product,
    PurchaseInvoice,
    Store,
)
from backend.app.schemas.api import (
    InvoiceConfirmRequest,
    ProductCreate,
    ProductUpdate,
    RecordSaleRequest,
    StockAdjustmentRequest,
)


def compute_product_status(product: Product, store: Store) -> dict[str, Any]:
    avg_daily = max(0.0, float(product.average_daily_sales))
    stock = int(product.available_units)
    if avg_daily > 0.05:
        coverage_days = round(stock / avg_daily, 1)
    else:
        coverage_days = 999.0 if stock > 0 else 0.0

    if stock <= 0 or coverage_days <= store.critical_stock_days:
        status = "Critical"
    elif coverage_days <= store.low_stock_days:
        status = "Low stock"
    elif coverage_days >= store.overstock_days:
        status = "Overstocked"
    else:
        status = "Healthy"

    return {
        "coverage_days": coverage_days if coverage_days < 999.0 else None,
        "status": status,
        "inventory_value": round(stock * float(product.purchase_price), 2),
        "retail_value": round(stock * float(product.selling_price), 2),
    }


def serialize_product(product: Product, store: Store) -> dict[str, Any]:
    meta = compute_product_status(product, store)
    return {
        "product_id": product.product_id,
        "store_id": product.store_id,
        "product_name": product.product_name,
        "category": product.category,
        "purchase_price": round(float(product.purchase_price), 2),
        "selling_price": round(float(product.selling_price), 2),
        "available_units": int(product.available_units),
        "supplier": product.supplier,
        "distributor_id": product.distributor_id,
        "expiry_date": product.expiry_date,
        "last_updated": product.last_updated,
        "average_daily_sales": round(float(product.average_daily_sales), 2),
        **meta,
    }


def list_products(
    db: Session,
    store_id: str,
    search: str = "",
    category: str = "",
    sort_by: str = "product_name",
    sort_order: str = "asc",
) -> list[dict[str, Any]]:
    store = db.scalar(select(Store).where(Store.store_id == store_id))
    if not store:
        raise HTTPException(status_code=404, detail=f"Store '{store_id}' not found.")

    stmt = select(Product).where(Product.store_id == store_id)
    if category and category.lower() != "all":
        stmt = stmt.where(Product.category == category)
    if search.strip():
        like = f"%{search.strip()}%"
        stmt = stmt.where(
            (Product.product_name.ilike(like))
            | (Product.product_id.ilike(like))
            | (Product.supplier.ilike(like))
        )

    sort_col_map = {
        "available_units": Product.available_units,
        "product_name": Product.product_name,
        "average_daily_sales": Product.average_daily_sales,
        "selling_price": Product.selling_price,
        "expiry_date": Product.expiry_date,
    }
    col = sort_col_map.get(sort_by, Product.product_name)
    stmt = stmt.order_by(col.desc() if sort_order == "desc" else col.asc())

    products = db.scalars(stmt).all()
    return [serialize_product(p, store) for p in products]


def create_product(db: Session, store_id: str, payload: ProductCreate) -> dict[str, Any]:
    store = db.scalar(select(Store).where(Store.store_id == store_id))
    if not store:
        raise HTTPException(status_code=404, detail=f"Store '{store_id}' not found.")

    count = db.scalar(select(func.count()).select_from(Product)) or 0
    new_id = f"PRD-{int(count) + 500:04d}"
    while db.scalar(select(Product).where(Product.store_id == store_id, Product.product_id == new_id)):
        new_id = f"PRD-{uuid.uuid4().hex[:6].upper()}"

    dist = db.scalar(select(Distributor).where(Distributor.name.ilike(f"%{payload.supplier}%")))
    today_str = date.today().isoformat()
    exp_str = payload.expiry_date or (date.today() + timedelta(days=180)).isoformat()

    prod = Product(
        product_id=new_id,
        store_id=store_id,
        product_name=payload.product_name.strip(),
        category=payload.category.strip(),
        purchase_price=round(payload.purchase_price, 2),
        selling_price=round(payload.selling_price, 2),
        available_units=payload.available_units,
        supplier=payload.supplier.strip(),
        distributor_id=dist.distributor_id if dist else "",
        expiry_date=exp_str,
        last_updated=today_str,
        average_daily_sales=round(payload.average_daily_sales, 2),
    )
    db.add(prod)

    if payload.available_units > 0:
        db.add(
            InventoryMovement(
                movement_id=f"MOV-{uuid.uuid4().hex[:8].upper()}",
                store_id=store_id,
                product_id=new_id,
                movement_type="OPENING_STOCK",
                quantity_delta=payload.available_units,
                unit_cost=round(payload.purchase_price, 2),
                reference="MANUAL-CREATE",
                movement_date=today_str,
                notes=f"Initial stock added for {prod.product_name}",
            )
        )
    db.add(
        PriceHistory(
            store_id=store_id,
            product_id=new_id,
            distributor_id=dist.distributor_id if dist else "",
            purchase_price=round(payload.purchase_price, 2),
            effective_date=today_str,
        )
    )
    db.commit()
    db.refresh(prod)
    return serialize_product(prod, store)


def update_product(db: Session, store_id: str, product_id: str, payload: ProductUpdate) -> dict[str, Any]:
    store = db.scalar(select(Store).where(Store.store_id == store_id))
    prod = db.scalar(select(Product).where(Product.store_id == store_id, Product.product_id == product_id))
    if not store or not prod:
        raise HTTPException(status_code=404, detail="Product not found.")

    today_str = date.today().isoformat()
    old_units = prod.available_units
    old_buy = prod.purchase_price

    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(prod, field, val)
    prod.last_updated = today_str

    if payload.available_units is not None and payload.available_units != old_units:
        db.add(
            InventoryMovement(
                movement_id=f"MOV-{uuid.uuid4().hex[:8].upper()}",
                store_id=store_id,
                product_id=product_id,
                movement_type="ADJUSTMENT",
                quantity_delta=int(payload.available_units - old_units),
                unit_cost=round(float(prod.purchase_price), 2),
                reference="MANUAL-EDIT",
                movement_date=today_str,
                notes="Updated stock units via product editor",
            )
        )

    if payload.purchase_price is not None and abs(payload.purchase_price - old_buy) > 0.01:
        db.add(
            PriceHistory(
                store_id=store_id,
                product_id=product_id,
                distributor_id=prod.distributor_id,
                purchase_price=round(float(payload.purchase_price), 2),
                effective_date=today_str,
            )
        )

    db.commit()
    db.refresh(prod)
    return serialize_product(prod, store)


def delete_product(db: Session, store_id: str, product_id: str) -> dict[str, str]:
    prod = db.scalar(select(Product).where(Product.store_id == store_id, Product.product_id == product_id))
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found.")
    db.delete(prod)
    db.commit()
    return {"deleted": product_id}


def adjust_stock(
    db: Session, store_id: str, product_id: str, payload: StockAdjustmentRequest
) -> dict[str, Any]:
    store = db.scalar(select(Store).where(Store.store_id == store_id))
    prod = db.scalar(select(Product).where(Product.store_id == store_id, Product.product_id == product_id))
    if not store or not prod:
        raise HTTPException(status_code=404, detail="Product not found.")

    new_units = prod.available_units + payload.quantity_delta
    if new_units < 0:
        raise HTTPException(status_code=400, detail="Stock cannot become negative.")

    today_str = date.today().isoformat()
    prod.available_units = new_units
    prod.last_updated = today_str

    db.add(
        InventoryMovement(
            movement_id=f"MOV-{uuid.uuid4().hex[:8].upper()}",
            store_id=store_id,
            product_id=product_id,
            movement_type="ADJUSTMENT",
            quantity_delta=payload.quantity_delta,
            unit_cost=round(float(prod.purchase_price), 2),
            reference="STOCK-ADJUST",
            movement_date=today_str,
            notes=payload.reason,
        )
    )
    db.commit()
    db.refresh(prod)
    return serialize_product(prod, store)


def record_sale(db: Session, store_id: str, payload: RecordSaleRequest) -> dict[str, Any]:
    store = db.scalar(select(Store).where(Store.store_id == store_id))
    prod = db.scalar(
        select(Product).where(Product.store_id == store_id, Product.product_id == payload.product_id)
    )
    if not store or not prod:
        raise HTTPException(status_code=404, detail="Product not found.")

    if prod.available_units < payload.units_sold:
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient stock for {prod.product_name}: {prod.available_units} available, {payload.units_sold} requested.",
        )

    s_date_str = payload.sale_date or date.today().isoformat()
    s_date = date.fromisoformat(s_date_str)
    u_price = round(float(payload.unit_price or prod.selling_price), 2)
    revenue = round(u_price * payload.units_sold, 2)

    prod.available_units -= payload.units_sold
    prod.last_updated = s_date_str
    # Smoothly update average daily sales
    prod.average_daily_sales = round(0.85 * float(prod.average_daily_sales) + 0.15 * payload.units_sold, 2)

    db.add(
        DailySale(
            sale_date=s_date_str,
            store_id=store_id,
            product_id=prod.product_id,
            product_name=prod.product_name,
            category=prod.category,
            units_sold=payload.units_sold,
            unit_price=u_price,
            revenue=revenue,
            day_of_week=s_date.weekday(),
            month=s_date.month,
            is_weekend=1 if s_date.weekday() >= 5 else 0,
            is_festival=0,
            festival_name="",
        )
    )
    db.add(
        InventoryMovement(
            movement_id=f"MOV-{uuid.uuid4().hex[:8].upper()}",
            store_id=store_id,
            product_id=prod.product_id,
            movement_type="SALE",
            quantity_delta=-payload.units_sold,
            unit_cost=u_price,
            reference=f"POS-{s_date_str}",
            movement_date=s_date_str,
            notes=f"Recorded sale of {payload.units_sold} units",
        )
    )
    db.commit()
    db.refresh(prod)
    return {"product": serialize_product(prod, store), "revenue_recorded": revenue}


def confirm_and_save_invoice(db: Session, payload: InvoiceConfirmRequest) -> dict[str, Any]:
    store = db.scalar(select(Store).where(Store.store_id == payload.store_id))
    if not store:
        raise HTTPException(status_code=404, detail="Store not found.")

    # Enforce duplicate prevention inside DB transaction
    if not payload.allow_duplicate_override:
        if payload.file_hash:
            dup_hash = db.scalar(
                select(PurchaseInvoice).where(
                    PurchaseInvoice.store_id == payload.store_id,
                    PurchaseInvoice.file_hash == payload.file_hash,
                )
            )
            if dup_hash:
                raise HTTPException(
                    status_code=409,
                    detail=f"Duplicate document hash detected (matches invoice {dup_hash.invoice_number or dup_hash.invoice_id}). Duplicate stock update prevented.",
                )
        if payload.invoice_number.strip():
            dup_num = db.scalar(
                select(PurchaseInvoice).where(
                    PurchaseInvoice.store_id == payload.store_id,
                    PurchaseInvoice.invoice_number == payload.invoice_number.strip(),
                )
            )
            if dup_num:
                raise HTTPException(
                    status_code=409,
                    detail=f"Duplicate invoice number '{payload.invoice_number}' already saved. Duplicate stock update prevented.",
                )

    dist = db.scalar(select(Distributor).where(Distributor.name.ilike(f"%{payload.distributor_name}%")))
    dist_id = dist.distributor_id if dist else ""
    inv_id = f"INV-{uuid.uuid4().hex[:8].upper()}"
    today_str = date.today().isoformat()

    inv = PurchaseInvoice(
        invoice_id=inv_id,
        store_id=payload.store_id,
        distributor_id=dist_id,
        distributor_name=payload.distributor_name.strip(),
        invoice_number=payload.invoice_number.strip(),
        invoice_date=payload.invoice_date,
        subtotal=round(payload.subtotal, 2),
        tax_amount=round(payload.tax_amount, 2),
        total_amount=round(payload.total_amount, 2),
        file_hash=payload.file_hash,
        file_path=payload.file_path,
        ocr_confidence=payload.ocr_confidence,
        status="verified",
        source="ocr_upload",
        warnings_json=json.dumps(payload.warnings),
    )
    db.add(inv)

    updated_products: list[dict[str, Any]] = []
    created_products: list[str] = []

    for item in payload.items:
        prod: Product | None = None
        if item.matched_product_id:
            prod = db.scalar(
                select(Product).where(
                    Product.store_id == payload.store_id,
                    Product.product_id == item.matched_product_id,
                )
            )
        if not prod:
            prod = db.scalar(
                select(Product).where(
                    Product.store_id == payload.store_id,
                    Product.product_name.ilike(item.product_name.strip()),
                )
            )

        if not prod:
            # Auto-create new SKU in inventory if merchant confirmed an uncataloged item
            count = db.scalar(select(func.count()).select_from(Product)) or 0
            new_pid = f"PRD-{int(count) + 600:04d}"
            while db.scalar(select(Product).where(Product.store_id == payload.store_id, Product.product_id == new_pid)):
                new_pid = f"PRD-{uuid.uuid4().hex[:6].upper()}"
            prod = Product(
                product_id=new_pid,
                store_id=payload.store_id,
                product_name=item.product_name.strip(),
                category="Household products",
                purchase_price=round(item.unit_price, 2),
                selling_price=round(item.unit_price * 1.15, 2),
                available_units=item.quantity,
                supplier=payload.distributor_name.strip(),
                distributor_id=dist_id,
                expiry_date=(date.today() + timedelta(days=180)).isoformat(),
                last_updated=today_str,
                average_daily_sales=1.0,
            )
            db.add(prod)
            created_products.append(prod.product_name)
        else:
            prev_price = float(prod.purchase_price)
            prod.available_units += item.quantity
            prod.last_updated = today_str
            if item.unit_price > 0 and abs(item.unit_price - prev_price) > 0.01:
                prod.purchase_price = round(item.unit_price, 2)
                db.add(
                    PriceHistory(
                        store_id=payload.store_id,
                        product_id=prod.product_id,
                        distributor_id=dist_id or prod.distributor_id,
                        purchase_price=round(item.unit_price, 2),
                        effective_date=payload.invoice_date,
                    )
                )

        db.add(
            InvoiceItem(
                invoice_id=inv_id,
                store_id=payload.store_id,
                product_id=prod.product_id,
                product_name=item.product_name.strip(),
                quantity=item.quantity,
                unit_price=round(item.unit_price, 2),
                line_total=round(item.line_total, 2),
            )
        )
        db.add(
            InventoryMovement(
                movement_id=f"MOV-{uuid.uuid4().hex[:8].upper()}",
                store_id=payload.store_id,
                product_id=prod.product_id,
                movement_type="PURCHASE",
                quantity_delta=item.quantity,
                unit_cost=round(item.unit_price, 2),
                reference=payload.invoice_number.strip() or inv_id,
                movement_date=payload.invoice_date,
                notes=f"Verified invoice from {payload.distributor_name}",
            )
        )
        updated_products.append(
            {
                "product_id": prod.product_id,
                "product_name": prod.product_name,
                "added_units": item.quantity,
                "new_stock": prod.available_units,
            }
        )

    db.commit()
    return {
        "invoice_id": inv_id,
        "status": "verified",
        "updated_products": updated_products,
        "created_products": created_products,
    }


def get_product_history(db: Session, store_id: str, product_id: str) -> dict[str, Any]:
    movements = db.scalars(
        select(InventoryMovement)
        .where(InventoryMovement.store_id == store_id, InventoryMovement.product_id == product_id)
        .order_by(desc(InventoryMovement.movement_date), desc(InventoryMovement.id))
        .limit(80)
    ).all()
    purchases = db.execute(
        select(InvoiceItem, PurchaseInvoice)
        .join(PurchaseInvoice, InvoiceItem.invoice_id == PurchaseInvoice.invoice_id)
        .where(InvoiceItem.store_id == store_id, InvoiceItem.product_id == product_id)
        .order_by(desc(PurchaseInvoice.invoice_date))
        .limit(30)
    ).all()
    prices = db.scalars(
        select(PriceHistory)
        .where(PriceHistory.store_id == store_id, PriceHistory.product_id == product_id)
        .order_by(PriceHistory.effective_date.asc())
    ).all()

    return {
        "movements": [
            {
                "movement_id": m.movement_id,
                "movement_type": m.movement_type,
                "quantity_delta": m.quantity_delta,
                "unit_cost": m.unit_cost,
                "reference": m.reference,
                "movement_date": m.movement_date,
                "notes": m.notes,
            }
            for m in movements
        ],
        "purchases": [
            {
                "invoice_id": inv.invoice_id,
                "invoice_number": inv.invoice_number,
                "invoice_date": inv.invoice_date,
                "distributor_name": inv.distributor_name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "line_total": item.line_total,
            }
            for item, inv in purchases
        ],
        "price_history": [
            {"effective_date": p.effective_date, "purchase_price": p.purchase_price}
            for p in prices
        ],
    }


def export_inventory_csv(db: Session, store_id: str) -> str:
    items = list_products(db, store_id)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Product ID",
            "Product Name",
            "Category",
            "Purchase Price (INR)",
            "Selling Price (INR)",
            "Available Units",
            "Average Daily Sales",
            "Coverage Days",
            "Status",
            "Supplier",
            "Expiry Date",
            "Last Updated",
        ]
    )
    for row in items:
        writer.writerow(
            [
                row["product_id"],
                row["product_name"],
                row["category"],
                row["purchase_price"],
                row["selling_price"],
                row["available_units"],
                row["average_daily_sales"],
                row["coverage_days"] if row["coverage_days"] is not None else "N/A",
                row["status"],
                row["supplier"],
                row["expiry_date"],
                row["last_updated"],
            ]
        )
    return buf.getvalue()
