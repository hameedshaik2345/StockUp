from __future__ import annotations

from typing import Any, List, Optional
from pydantic import BaseModel, Field


class StoreOut(BaseModel):
    store_id: str
    merchant_name: str
    store_name: str
    location: str
    phone: str
    gstin: str
    currency: str
    low_stock_days: int
    critical_stock_days: int
    overstock_days: int
    expiry_alert_days: int
    is_demo_default: bool


class StoreSettingsUpdate(BaseModel):
    merchant_name: Optional[str] = None
    store_name: Optional[str] = None
    location: Optional[str] = None
    phone: Optional[str] = None
    gstin: Optional[str] = None
    low_stock_days: Optional[int] = Field(default=None, ge=2, le=30)
    critical_stock_days: Optional[int] = Field(default=None, ge=1, le=14)
    overstock_days: Optional[int] = Field(default=None, ge=15, le=120)
    expiry_alert_days: Optional[int] = Field(default=None, ge=3, le=90)


class ProductCreate(BaseModel):
    product_name: str = Field(..., min_length=2, max_length=180)
    category: str = Field(..., min_length=2, max_length=80)
    purchase_price: float = Field(..., gt=0)
    selling_price: float = Field(..., gt=0)
    available_units: int = Field(..., ge=0)
    supplier: str = Field(..., min_length=2, max_length=160)
    expiry_date: str = ""
    average_daily_sales: float = Field(default=0.0, ge=0.0)


class ProductUpdate(BaseModel):
    product_name: Optional[str] = Field(default=None, min_length=2, max_length=180)
    category: Optional[str] = Field(default=None, min_length=2, max_length=80)
    purchase_price: Optional[float] = Field(default=None, gt=0)
    selling_price: Optional[float] = Field(default=None, gt=0)
    available_units: Optional[int] = Field(default=None, ge=0)
    supplier: Optional[str] = None
    expiry_date: Optional[str] = None
    average_daily_sales: Optional[float] = Field(default=None, ge=0.0)


class StockAdjustmentRequest(BaseModel):
    quantity_delta: int
    reason: str = Field(default="Manual stock adjustment", max_length=200)


class RecordSaleRequest(BaseModel):
    product_id: str
    units_sold: int = Field(..., gt=0)
    sale_date: Optional[str] = None
    unit_price: Optional[float] = Field(default=None, gt=0)


class ExtractedInvoiceLine(BaseModel):
    product_name: str
    quantity: int = Field(..., gt=0)
    unit_price: float = Field(..., ge=0)
    line_total: float = Field(..., ge=0)
    matched_product_id: Optional[str] = None
    matched_product_name: Optional[str] = None
    previous_purchase_price: Optional[float] = None
    price_change_pct: Optional[float] = None


class InvoiceConfirmRequest(BaseModel):
    store_id: str
    distributor_name: str = Field(..., min_length=2)
    invoice_number: str = ""
    invoice_date: str = Field(..., min_length=8)
    subtotal: float = Field(..., ge=0)
    tax_amount: float = Field(default=0.0, ge=0)
    total_amount: float = Field(..., ge=0)
    file_hash: str = ""
    file_path: str = ""
    ocr_confidence: float = 1.0
    warnings: List[str] = Field(default_factory=list)
    items: List[ExtractedInvoiceLine] = Field(..., min_length=1)
    allow_duplicate_override: bool = False


class NLQueryRequest(BaseModel):
    store_id: str = "STR-001"
    question: str = Field(..., min_length=2, max_length=500)


class WhatIfSimulationRequest(BaseModel):
    store_id: str = "STR-001"
    product_id: str
    horizon_days: int = Field(default=14, ge=7, le=30)
    demand_increase_pct: float = Field(default=0.0, ge=-50.0, le=200.0)
    delivery_delay_days: int = Field(default=0, ge=0, le=21)
    existing_inventory_override: Optional[int] = Field(default=None, ge=0, le=100000)
    seasonal_multiplier: float = Field(default=1.0, ge=0.5, le=2.5)
    replenishment_qty: int = Field(default=0, ge=0, le=50000)
    normal_lead_time_days: int = Field(default=2, ge=0, le=14)


class InsightsOut(BaseModel):
    store_id: str
    generated_at: str
    insights: List[dict[str, Any]]
