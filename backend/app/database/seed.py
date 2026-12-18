from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.database.session import Base, engine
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
from ml.data_generation.generate_dataset import generate_dataset

logger = logging.getLogger(__name__)


def ensure_synthetic_csvs(data_dir: Path) -> None:
    required = [
        "stores.csv",
        "distributors.csv",
        "products.csv",
        "daily_sales.csv",
        "purchase_invoices.csv",
        "invoice_items.csv",
        "inventory_movements.csv",
        "price_history.csv",
    ]
    if not all((data_dir / f).exists() for f in required):
        logger.info("Synthetic CSVs missing in %s; generating dataset...", data_dir)
        generate_dataset(data_dir)


def init_db_and_seed(db: Session, force_reset: bool = False) -> dict[str, int]:
    Base.metadata.create_all(bind=engine)

    existing_stores = db.scalar(select(func.count()).select_from(Store)) or 0
    if existing_stores > 0 and not force_reset:
        return {"already_seeded": 1, "stores": int(existing_stores)}

    data_dir = settings.DATA_DIR
    ensure_synthetic_csvs(data_dir)

    if force_reset:
        logger.info("Resetting database tables to synthetic baseline...")
        for tbl in [
            PriceHistory,
            InventoryMovement,
            InvoiceItem,
            PurchaseInvoice,
            DailySale,
            Product,
            Distributor,
            Store,
        ]:
            db.query(tbl).delete()
        db.commit()

    stores_df = pd.read_csv(data_dir / "stores.csv")
    dist_df = pd.read_csv(data_dir / "distributors.csv")
    prod_df = pd.read_csv(data_dir / "products.csv")[
        [
            "product_id",
            "store_id",
            "product_name",
            "category",
            "purchase_price",
            "selling_price",
            "available_units",
            "supplier",
            "distributor_id",
            "expiry_date",
            "last_updated",
            "average_daily_sales",
        ]
    ]
    sales_df = pd.read_csv(data_dir / "daily_sales.csv").fillna({"festival_name": ""})
    inv_df = pd.read_csv(data_dir / "purchase_invoices.csv").fillna({"invoice_number": ""})
    items_df = pd.read_csv(data_dir / "invoice_items.csv")
    mov_df = pd.read_csv(data_dir / "inventory_movements.csv").fillna({"notes": ""})
    price_df = pd.read_csv(data_dir / "price_history.csv")

    db.bulk_insert_mappings(Store, stores_df.to_dict(orient="records"))
    db.bulk_insert_mappings(Distributor, dist_df.to_dict(orient="records"))
    db.bulk_insert_mappings(Product, prod_df.to_dict(orient="records"))
    db.bulk_insert_mappings(DailySale, sales_df.to_dict(orient="records"))
    db.bulk_insert_mappings(PurchaseInvoice, inv_df.to_dict(orient="records"))
    db.bulk_insert_mappings(InvoiceItem, items_df.to_dict(orient="records"))
    db.bulk_insert_mappings(InventoryMovement, mov_df.to_dict(orient="records"))
    db.bulk_insert_mappings(PriceHistory, price_df.to_dict(orient="records"))
    db.commit()

    counts = {
        "stores": len(stores_df),
        "distributors": len(dist_df),
        "products": len(prod_df),
        "daily_sales": len(sales_df),
        "purchase_invoices": len(inv_df),
    }
    logger.info("Seeded database successfully: %s", counts)
    return counts


if __name__ == "__main__":
    from backend.app.database.session import SessionLocal

    with SessionLocal() as session:
        res = init_db_and_seed(session, force_reset=True)
        print("Database initialized:", res)
