from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.database.session import Base


class Store(Base):
    __tablename__ = "stores"

    store_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    merchant_name: Mapped[str] = mapped_column(String(120), nullable=False)
    store_name: Mapped[str] = mapped_column(String(160), nullable=False)
    location: Mapped[str] = mapped_column(String(160), nullable=False)
    phone: Mapped[str] = mapped_column(String(40), default="")
    gstin: Mapped[str] = mapped_column(String(32), default="")
    currency: Mapped[str] = mapped_column(String(8), default="INR")
    low_stock_days: Mapped[int] = mapped_column(Integer, default=7)
    critical_stock_days: Mapped[int] = mapped_column(Integer, default=3)
    overstock_days: Mapped[int] = mapped_column(Integer, default=35)
    expiry_alert_days: Mapped[int] = mapped_column(Integer, default=21)
    is_demo_default: Mapped[bool] = mapped_column(Boolean, default=False)


class Distributor(Base):
    __tablename__ = "distributors"

    distributor_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    city: Mapped[str] = mapped_column(String(80), default="")
    gstin: Mapped[str] = mapped_column(String(32), default="")
    contact: Mapped[str] = mapped_column(String(40), default="")
    lead_time_days: Mapped[int] = mapped_column(Integer, default=2)


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        Index("ix_products_store_product", "store_id", "product_id", unique=True),
        Index("ix_products_store_category", "store_id", "category"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[str] = mapped_column(String(32), nullable=False)
    store_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    product_name: Mapped[str] = mapped_column(String(180), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    purchase_price: Mapped[float] = mapped_column(Float, nullable=False)
    selling_price: Mapped[float] = mapped_column(Float, nullable=False)
    available_units: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    supplier: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    distributor_id: Mapped[str] = mapped_column(String(32), nullable=False, default="")
    expiry_date: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    last_updated: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    average_daily_sales: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)


class DailySale(Base):
    __tablename__ = "daily_sales"
    __table_args__ = (
        Index("ix_sales_store_date", "store_id", "sale_date"),
        Index("ix_sales_store_prod_date", "store_id", "product_id", "sale_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sale_date: Mapped[str] = mapped_column(String(12), nullable=False)
    store_id: Mapped[str] = mapped_column(String(32), nullable=False)
    product_id: Mapped[str] = mapped_column(String(32), nullable=False)
    product_name: Mapped[str] = mapped_column(String(180), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    units_sold: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    revenue: Mapped[float] = mapped_column(Float, nullable=False)
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False)
    month: Mapped[int] = mapped_column(Integer, nullable=False)
    is_weekend: Mapped[int] = mapped_column(Integer, nullable=False)
    is_festival: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    festival_name: Mapped[str] = mapped_column(String(80), default="")


class PurchaseInvoice(Base):
    __tablename__ = "purchase_invoices"
    __table_args__ = (
        Index("ix_inv_store_hash", "store_id", "file_hash"),
        Index("ix_inv_store_num", "store_id", "invoice_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    invoice_id: Mapped[str] = mapped_column(String(48), nullable=False, unique=True)
    store_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    distributor_id: Mapped[str] = mapped_column(String(32), default="")
    distributor_name: Mapped[str] = mapped_column(String(160), nullable=False)
    invoice_number: Mapped[str] = mapped_column(String(80), default="")
    invoice_date: Mapped[str] = mapped_column(String(20), nullable=False)
    subtotal: Mapped[float] = mapped_column(Float, default=0.0)
    tax_amount: Mapped[float] = mapped_column(Float, default=0.0)
    total_amount: Mapped[float] = mapped_column(Float, default=0.0)
    file_hash: Mapped[str] = mapped_column(String(128), default="")
    file_path: Mapped[str] = mapped_column(String(300), default="")
    ocr_confidence: Mapped[float] = mapped_column(Float, default=1.0)
    status: Mapped[str] = mapped_column(String(32), default="verified")
    source: Mapped[str] = mapped_column(String(32), default="ocr_upload")
    warnings_json: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class InvoiceItem(Base):
    __tablename__ = "invoice_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    invoice_id: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    store_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    product_id: Mapped[str] = mapped_column(String(32), default="")
    product_name: Mapped[str] = mapped_column(String(180), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    line_total: Mapped[float] = mapped_column(Float, nullable=False)


class InventoryMovement(Base):
    __tablename__ = "inventory_movements"
    __table_args__ = (Index("ix_mov_store_prod", "store_id", "product_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    movement_id: Mapped[str] = mapped_column(String(48), nullable=False, unique=True)
    store_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    product_id: Mapped[str] = mapped_column(String(32), nullable=False)
    movement_type: Mapped[str] = mapped_column(String(32), nullable=False)
    quantity_delta: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_cost: Mapped[float] = mapped_column(Float, default=0.0)
    reference: Mapped[str] = mapped_column(String(120), default="")
    movement_date: Mapped[str] = mapped_column(String(20), nullable=False)
    notes: Mapped[str] = mapped_column(String(255), default="")


class PriceHistory(Base):
    __tablename__ = "price_history"
    __table_args__ = (Index("ix_price_store_prod", "store_id", "product_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    store_id: Mapped[str] = mapped_column(String(32), nullable=False)
    product_id: Mapped[str] = mapped_column(String(32), nullable=False)
    distributor_id: Mapped[str] = mapped_column(String(32), default="")
    purchase_price: Mapped[float] = mapped_column(Float, nullable=False)
    effective_date: Mapped[str] = mapped_column(String(20), nullable=False)
