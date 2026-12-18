from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import re
from typing import Any

import numpy as np
import pandas as pd
from fastapi import HTTPException
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.models.entities import (
    DailySale,
    Distributor,
    PriceHistory,
    Product,
    PurchaseInvoice,
    Store,
)
from backend.app.services.inventory_service import compute_product_status
from ml.inference.predictor import forecast_product_demand, load_model_bundle


def _resolve_date_window(
    db: Session,
    store_id: str,
    range_key: str = "30d",
    start_date: str | None = None,
    end_date: str | None = None,
) -> tuple[date, date]:
    max_sale_str = db.scalar(
        select(func.max(DailySale.sale_date)).where(DailySale.store_id == store_id)
    )
    anchor_end = date.fromisoformat(max_sale_str) if max_sale_str else date.today()

    if range_key == "custom" and start_date and end_date:
        s_dt = date.fromisoformat(start_date)
        e_dt = date.fromisoformat(end_date)
        if s_dt > e_dt:
            s_dt, e_dt = e_dt, s_dt
        return s_dt, e_dt

    days_map = {"7d": 7, "30d": 30, "90d": 90, "365d": 365}
    span = days_map.get(range_key, 30)
    return anchor_end - timedelta(days=span - 1), anchor_end


def get_dashboard_data(
    db: Session,
    store_id: str,
    range_key: str = "30d",
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    store = db.scalar(select(Store).where(Store.store_id == store_id))
    if not store:
        raise HTTPException(status_code=404, detail=f"Store '{store_id}' not found.")

    s_dt, e_dt = _resolve_date_window(db, store_id, range_key, start_date, end_date)
    s_str, e_str = s_dt.isoformat(), e_dt.isoformat()

    products = db.scalars(select(Product).where(Product.store_id == store_id)).all()

    total_products = len(products)
    inventory_value = 0.0
    retail_value = 0.0
    nearing_stockout = 0
    critical_count = 0
    overstocked_count = 0
    expiry_alerts: list[dict[str, Any]] = []
    category_dist: dict[str, dict[str, Any]] = {}

    ref_today = e_dt + timedelta(days=1)
    for p in products:
        meta = compute_product_status(p, store)
        inventory_value += meta["inventory_value"]
        retail_value += meta["retail_value"]
        if meta["status"] == "Critical":
            nearing_stockout += 1
            critical_count += 1
        elif meta["status"] == "Low stock":
            nearing_stockout += 1
        elif meta["status"] == "Overstocked":
            overstocked_count += 1

        cat_entry = category_dist.setdefault(
            p.category, {"category": p.category, "sku_count": 0, "units": 0, "value": 0.0}
        )
        cat_entry["sku_count"] += 1
        cat_entry["units"] += int(p.available_units)
        cat_entry["value"] = round(cat_entry["value"] + meta["inventory_value"], 2)

        if p.expiry_date:
            try:
                exp_dt = date.fromisoformat(p.expiry_date)
                days_left = (exp_dt - ref_today).days
                if days_left <= store.expiry_alert_days:
                    expiry_alerts.append(
                        {
                            "product_id": p.product_id,
                            "product_name": p.product_name,
                            "category": p.category,
                            "available_units": int(p.available_units),
                            "expiry_date": p.expiry_date,
                            "days_remaining": days_left,
                            "at_risk_value": round(int(p.available_units) * float(p.purchase_price), 2),
                        }
                    )
            except ValueError:
                pass

    expiry_alerts.sort(key=lambda x: x["days_remaining"])

    # Sales within date filter
    sales_rows = db.scalars(
        select(DailySale)
        .where(
            DailySale.store_id == store_id,
            DailySale.sale_date >= s_str,
            DailySale.sale_date <= e_str,
        )
        .order_by(DailySale.sale_date.asc())
    ).all()

    total_sales_revenue = round(sum(float(r.revenue) for r in sales_rows), 2)
    total_units_sold = int(sum(int(r.units_sold) for r in sales_rows))

    # Daily / Weekly trend
    daily_map: dict[str, dict[str, Any]] = {}
    prod_sales_map: dict[str, dict[str, Any]] = {}
    for r in sales_rows:
        d_entry = daily_map.setdefault(r.sale_date, {"date": r.sale_date, "revenue": 0.0, "units": 0})
        d_entry["revenue"] = round(d_entry["revenue"] + float(r.revenue), 2)
        d_entry["units"] += int(r.units_sold)

        p_entry = prod_sales_map.setdefault(
            r.product_id,
            {
                "product_id": r.product_id,
                "product_name": r.product_name,
                "category": r.category,
                "units_sold": 0,
                "revenue": 0.0,
            },
        )
        p_entry["units_sold"] += int(r.units_sold)
        p_entry["revenue"] = round(p_entry["revenue"] + float(r.revenue), 2)

    daily_trend = list(daily_map.values())

    # Monthly trend across full store history (for monthly comparison chart)
    all_sales = db.execute(
        select(
            func.substr(DailySale.sale_date, 1, 7).label("month"),
            func.sum(DailySale.revenue).label("revenue"),
            func.sum(DailySale.units_sold).label("units"),
        )
        .where(DailySale.store_id == store_id)
        .group_by("month")
        .order_by("month")
    ).all()
    monthly_trend = [
        {"month": m.month, "revenue": round(float(m.revenue), 2), "units": int(m.units)}
        for m in all_sales
    ]

    top_selling = sorted(prod_sales_map.values(), key=lambda x: x["revenue"], reverse=True)[:8]

    recent_invoices = db.scalars(
        select(PurchaseInvoice)
        .where(PurchaseInvoice.store_id == store_id)
        .order_by(desc(PurchaseInvoice.invoice_date), desc(PurchaseInvoice.id))
        .limit(6)
    ).all()

    insights = generate_business_insights(db, store_id)["insights"][:5]

    return {
        "store": {
            "store_id": store.store_id,
            "merchant_name": store.merchant_name,
            "store_name": store.store_name,
            "location": store.location,
            "currency": store.currency,
        },
        "date_filter": {
            "range": range_key,
            "start_date": s_str,
            "end_date": e_str,
        },
        "kpis": {
            "total_products": total_products,
            "inventory_value": round(inventory_value, 2),
            "retail_value": round(retail_value, 2),
            "total_sales_revenue": total_sales_revenue,
            "total_units_sold": total_units_sold,
            "nearing_stockout_count": nearing_stockout,
            "critical_stock_count": critical_count,
            "overstocked_count": overstocked_count,
            "upcoming_expiry_count": len(expiry_alerts),
        },
        "daily_sales_trend": daily_trend,
        "monthly_sales_trend": monthly_trend,
        "inventory_distribution": sorted(category_dist.values(), key=lambda x: x["value"], reverse=True),
        "top_selling_products": top_selling,
        "expiry_alerts": expiry_alerts[:8],
        "recent_invoices": [
            {
                "invoice_id": inv.invoice_id,
                "invoice_number": inv.invoice_number or inv.invoice_id,
                "distributor_name": inv.distributor_name,
                "invoice_date": inv.invoice_date,
                "total_amount": round(float(inv.total_amount), 2),
                "status": inv.status,
                "source": inv.source,
            }
            for inv in recent_invoices
        ],
        "ai_insights": insights,
    }


def get_product_forecast(
    db: Session,
    store_id: str,
    product_id: str,
    horizon: int = 14,
    model_choice: str = "best",
) -> dict[str, Any]:
    prod = db.scalar(select(Product).where(Product.store_id == store_id, Product.product_id == product_id))
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found.")

    sales = db.scalars(
        select(DailySale)
        .where(DailySale.store_id == store_id, DailySale.product_id == product_id)
        .order_by(DailySale.sale_date.asc())
    ).all()

    history_rows = [
        {"sale_date": s.sale_date, "units_sold": int(s.units_sold), "unit_price": float(s.unit_price)}
        for s in sales
    ]

    cat_avg = db.scalar(
        select(func.avg(Product.average_daily_sales)).where(
            Product.store_id == store_id, Product.category == prod.category
        )
    )
    return forecast_product_demand(
        model_dir=settings.MODEL_DIR,
        store_id=store_id,
        product_id=prod.product_id,
        product_name=prod.product_name,
        category=prod.category,
        selling_price=float(prod.selling_price),
        average_daily_sales=float(prod.average_daily_sales),
        history_rows=history_rows,
        horizon=horizon,
        model_choice=model_choice,
        category_avg_daily=float(cat_avg or 3.5),
    )


def get_stockout_predictions(
    db: Session,
    store_id: str,
    horizon_days: int = 14,
    status_filter: str = "all",
) -> dict[str, Any]:
    store = db.scalar(select(Store).where(Store.store_id == store_id))
    if not store:
        raise HTTPException(status_code=404, detail="Store not found.")

    products = db.scalars(select(Product).where(Product.store_id == store_id)).all()
    max_sale_str = db.scalar(
        select(func.max(DailySale.sale_date)).where(DailySale.store_id == store_id)
    )
    anchor_date = date.fromisoformat(max_sale_str) if max_sale_str else date.today()

    # Use recent 14-day & 30-day sales from DB for fast store-wide scoring,
    # and run full ML forecast on top at-risk / requested items so explanations are ML-grounded
    recent_30_start = (anchor_date - timedelta(days=29)).isoformat()
    recent_7_start = (anchor_date - timedelta(days=6)).isoformat()

    sales_30 = db.execute(
        select(
            DailySale.product_id,
            func.avg(DailySale.units_sold).label("avg_30"),
        )
        .where(DailySale.store_id == store_id, DailySale.sale_date >= recent_30_start)
        .group_by(DailySale.product_id)
    ).all()
    avg30_map = {r.product_id: float(r.avg_30) for r in sales_30}

    sales_7 = db.execute(
        select(
            DailySale.product_id,
            func.avg(DailySale.units_sold).label("avg_7"),
        )
        .where(DailySale.store_id == store_id, DailySale.sale_date >= recent_7_start)
        .group_by(DailySale.product_id)
    ).all()
    avg7_map = {r.product_id: float(r.avg_7) for r in sales_7}

    bundle = load_model_bundle(str(settings.MODEL_DIR))
    model_label = bundle["report"]["selected_model_label"]

    items: list[dict[str, Any]] = []
    counts = {"Critical": 0, "Low stock": 0, "Healthy": 0, "Overstocked": 0}

    for p in products:
        avg7 = avg7_map.get(p.product_id, float(p.average_daily_sales))
        avg30 = avg30_map.get(p.product_id, float(p.average_daily_sales))
        # Momentum-weighted expected daily rate
        base_rate = max(0.2, 0.55 * avg7 + 0.45 * avg30)
        predicted_demand = round(base_rate * horizon_days, 1)
        current_stock = int(p.available_units)
        coverage_days = round(current_stock / base_rate, 1) if base_rate > 0 else 999.0
        expected_shortage = round(max(0.0, predicted_demand - current_stock), 1)
        stockout_date = (
            (anchor_date + timedelta(days=int(round(coverage_days)))).isoformat()
            if coverage_days <= 90
            else None
        )

        if current_stock <= 0 or coverage_days <= store.critical_stock_days:
            status = "Critical"
        elif coverage_days <= store.low_stock_days:
            status = "Low stock"
        elif coverage_days >= store.overstock_days:
            status = "Overstocked"
        else:
            status = "Healthy"

        counts[status] += 1

        trend_pct = round(((avg7 - avg30) / avg30) * 100.0, 1) if avg30 > 0 else 0.0
        if status in ("Critical", "Low stock"):
            explanation = (
                f"{p.product_name} has {current_stock} units left against an expected {horizon_days}-day demand of "
                f"{predicted_demand:.0f} units (~{base_rate:.1f}/day; recent 7d trend {trend_pct:+.1f}% vs 30d). "
                f"Projected depletion in {coverage_days:.1f} days ({stockout_date}); reorder at least {max(10, int(round(predicted_demand - current_stock + base_rate * 7)))} units."
            )
        elif status == "Overstocked":
            explanation = (
                f"{p.product_name} holds {current_stock} units (~{coverage_days:.0f} days of cover at {base_rate:.1f} units/day), "
                f"exceeding the {store.overstock_days}-day threshold. Pause reordering to free working capital."
            )
        else:
            explanation = (
                f"{p.product_name} has healthy inventory ({current_stock} units, ~{coverage_days:.1f} days coverage at {base_rate:.1f} units/day)."
            )

        items.append(
            {
                "product_id": p.product_id,
                "product_name": p.product_name,
                "category": p.category,
                "supplier": p.supplier,
                "current_stock": current_stock,
                "predicted_daily_demand": round(base_rate, 2),
                "predicted_demand": predicted_demand,
                "expected_shortage": expected_shortage,
                "coverage_days": coverage_days,
                "estimated_stockout_date": stockout_date,
                "status": status,
                "trend_7d_vs_30d_pct": trend_pct,
                "explanation": explanation,
            }
        )

    # Enrich top 8 most urgent items with exact recursive ML forecast numbers
    priority_order = {"Critical": 0, "Low stock": 1, "Healthy": 2, "Overstocked": 3}
    items.sort(key=lambda x: (priority_order[x["status"]], x["coverage_days"]))

    for item in items[:8]:
        try:
            ml_fc = get_product_forecast(db, store_id, item["product_id"], horizon=horizon_days, model_choice="best")
            ml_total = float(ml_fc["summary"]["total_predicted_units"])
            ml_daily = max(0.1, float(ml_fc["summary"]["avg_predicted_daily"]))
            cov = round(item["current_stock"] / ml_daily, 1)
            item["predicted_daily_demand"] = round(ml_daily, 2)
            item["predicted_demand"] = ml_total
            item["coverage_days"] = cov
            item["expected_shortage"] = round(max(0.0, ml_total - item["current_stock"]), 1)
            item["estimated_stockout_date"] = (
                (anchor_date + timedelta(days=int(round(cov)))).isoformat() if cov <= 90 else None
            )
            item["explanation"] = (
                f"{ml_fc['explanation']} Current stock ({item['current_stock']} units) covers ~{cov:.1f} days"
                + (
                    f", leaving an expected shortage of {item['expected_shortage']:.0f} units over {horizon_days} days."
                    if item["expected_shortage"] > 0
                    else "."
                )
            )
        except Exception:
            pass

    if status_filter != "all":
        filtered = [i for i in items if i["status"].lower() == status_filter.lower()]
    else:
        filtered = items

    return {
        "store_id": store_id,
        "horizon_days": horizon_days,
        "model_label": model_label,
        "summary_counts": counts,
        "items": filtered,
    }


def generate_business_insights(db: Session, store_id: str) -> dict[str, Any]:
    store = db.scalar(select(Store).where(Store.store_id == store_id))
    if not store:
        raise HTTPException(status_code=404, detail="Store not found.")

    products = db.scalars(select(Product).where(Product.store_id == store_id)).all()
    max_sale_str = db.scalar(select(func.max(DailySale.sale_date)).where(DailySale.store_id == store_id))
    anchor_date = date.fromisoformat(max_sale_str) if max_sale_str else date.today()

    s30_start = (anchor_date - timedelta(days=29)).isoformat()
    prev30_start = (anchor_date - timedelta(days=59)).isoformat()
    prev30_end = (anchor_date - timedelta(days=30)).isoformat()

    # Load recent 60d sales into Pandas for exact SQL-backed analytics
    sales_rows = db.scalars(
        select(DailySale).where(DailySale.store_id == store_id, DailySale.sale_date >= prev30_start)
    ).all()

    insights: list[dict[str, Any]] = []
    if sales_rows:
        df = pd.DataFrame(
            [
                {
                    "sale_date": r.sale_date,
                    "product_id": r.product_id,
                    "product_name": r.product_name,
                    "category": r.category,
                    "units_sold": r.units_sold,
                    "revenue": r.revenue,
                    "is_weekend": r.is_weekend,
                }
                for r in sales_rows
            ]
        )
        cur_df = df[df["sale_date"] >= s30_start]
        prev_df = df[df["sale_date"] <= prev30_end]

        cur_rev = float(cur_df["revenue"].sum())
        prev_rev = float(prev_df["revenue"].sum())
        mom_pct = round(((cur_rev - prev_rev) / prev_rev) * 100.0, 1) if prev_rev > 0 else 0.0

        insights.append(
            {
                "id": "sales-trend",
                "type": "Sales Trend",
                "severity": "positive" if mom_pct >= 0 else "warning",
                "title": f"30-Day Revenue {'Up' if mom_pct >= 0 else 'Down'} {abs(mom_pct):.1f}% vs Prior Period",
                "detail": f"Store revenue reached INR {cur_rev:,.0f} over the last 30 days compared to INR {prev_rev:,.0f} in the prior 30-day window.",
                "metric": f"{mom_pct:+.1f}%",
            }
        )

        # Fast-moving products
        top_prods = cur_df.groupby(["product_id", "product_name"], as_index=False)["units_sold"].sum().sort_values("units_sold", ascending=False)
        if not top_prods.empty:
            top3 = ", ".join(f"{r.product_name} ({int(r.units_sold)} units)" for r in top_prods.head(3).itertuples())
            insights.append(
                {
                    "id": "fast-movers",
                    "type": "Fast-Moving Products",
                    "severity": "info",
                    "title": "Top Velocity SKUs Driving Store Footfall",
                    "detail": f"Fastest-moving products over the past 30 days: {top3}. Ensure safety buffer before weekend spikes.",
                    "metric": f"{int(top_prods.iloc[0]['units_sold'])} units",
                }
            )

        # Slow-moving / Overstocked
        slow_prods = [p for p in products if compute_product_status(p, store)["status"] == "Overstocked"]
        if slow_prods:
            slow_prods.sort(key=lambda p: p.available_units / max(0.1, p.average_daily_sales), reverse=True)
            locked_val = sum(p.available_units * p.purchase_price for p in slow_prods)
            names = ", ".join(p.product_name for p in slow_prods[:3])
            insights.append(
                {
                    "id": "overstocked",
                    "type": "Slow-Moving & Overstock",
                    "severity": "warning",
                    "title": f"{len(slow_prods)} Overstocked SKUs Locking INR {locked_val:,.0f}",
                    "detail": f"Items such as {names} carry over {store.overstock_days} days of supply. Consider bundle offers or pausing reorders.",
                    "metric": f"INR {locked_val:,.0f}",
                }
            )

        # Weekend / Seasonal pattern
        wknd_avg = float(cur_df[cur_df["is_weekend"] == 1].groupby("sale_date")["revenue"].sum().mean() or 0)
        wkdy_avg = float(cur_df[cur_df["is_weekend"] == 0].groupby("sale_date")["revenue"].sum().mean() or 0)
        if wkdy_avg > 0:
            lift = round(((wknd_avg - wkdy_avg) / wkdy_avg) * 100.0, 1)
            insights.append(
                {
                    "id": "seasonal-weekend",
                    "type": "Seasonal & Weekend Demand",
                    "severity": "info",
                    "title": f"Weekend Sales Average {lift:+.1f}% Higher Than Weekdays",
                    "detail": f"Average weekend daily revenue is INR {wknd_avg:,.0f} vs INR {wkdy_avg:,.0f} on weekdays. Restock Snacks, Dairy, and Beverages by Friday.",
                    "metric": f"{lift:+.1f}%",
                }
            )

    # Upcoming shortages
    crit_items = [p for p in products if compute_product_status(p, store)["status"] in ("Critical", "Low stock")]
    if crit_items:
        crit_items.sort(key=lambda p: p.available_units / max(0.1, p.average_daily_sales))
        names = ", ".join(f"{p.product_name} ({p.available_units} left)" for p in crit_items[:3])
        insights.append(
            {
                "id": "upcoming-shortages",
                "type": "Upcoming Shortages",
                "severity": "critical",
                "title": f"{len(crit_items)} Products Nearing Stock-Out",
                "detail": f"Immediate reorder recommended for {names}.",
                "metric": f"{len(crit_items)} SKUs",
            }
        )

    # Expiring inventory & wastage risk
    expiring = []
    for p in products:
        if p.expiry_date:
            try:
                d_left = (date.fromisoformat(p.expiry_date) - anchor_date).days
                if d_left <= store.expiry_alert_days:
                    expiring.append((p, d_left))
            except ValueError:
                pass
    if expiring:
        expiring.sort(key=lambda x: x[1])
        waste_val = sum(p.available_units * p.purchase_price for p, _ in expiring)
        top_exp = ", ".join(f"{p.product_name} ({d}d left)" for p, d in expiring[:3])
        insights.append(
            {
                "id": "expiring-wastage",
                "type": "Expiry & Wastage Risk",
                "severity": "warning",
                "title": f"{len(expiring)} Items Expiring Within {store.expiry_alert_days} Days",
                "detail": f"Potential wastage exposure of INR {waste_val:,.0f}: {top_exp}. Prioritize FEFO (First-Expired, First-Out) display.",
                "metric": f"INR {waste_val:,.0f}",
            }
        )

    # Supplier price changes from PriceHistory
    price_rows = db.scalars(
        select(PriceHistory)
        .where(PriceHistory.store_id == store_id)
        .order_by(PriceHistory.effective_date.asc())
    ).all()
    prod_map = {p.product_id: p for p in products}
    by_prod_prices: dict[str, list[PriceHistory]] = {}
    for pr in price_rows:
        by_prod_prices.setdefault(pr.product_id, []).append(pr)

    hikes: list[dict[str, Any]] = []
    for pid, hist in by_prod_prices.items():
        if len(hist) >= 2 and pid in prod_map:
            first_p = float(hist[0].purchase_price)
            last_p = float(hist[-1].purchase_price)
            if first_p > 0 and abs(last_p - first_p) / first_p >= 0.03:
                pct = round(((last_p - first_p) / first_p) * 100.0, 1)
                hikes.append(
                    {
                        "product_name": prod_map[pid].product_name,
                        "supplier": prod_map[pid].supplier,
                        "old_price": first_p,
                        "new_price": last_p,
                        "pct_change": pct,
                    }
                )
    if hikes:
        hikes.sort(key=lambda x: x["pct_change"], reverse=True)
        top_hike = hikes[0]
        insights.append(
            {
                "id": "supplier-price-changes",
                "type": "Supplier Price Changes",
                "severity": "warning",
                "title": f"{len(hikes)} Products Recorded Supplier Price Increases",
                "detail": (
                    f"{top_hike['supplier']} raised {top_hike['product_name']} from INR {top_hike['old_price']:.2f} "
                    f"to INR {top_hike['new_price']:.2f} ({top_hike['pct_change']:+.1f}%). Review selling margins."
                ),
                "metric": f"{top_hike['pct_change']:+.1f}%",
            }
        )

    return {
        "store_id": store_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "insights": insights,
    }


def answer_natural_language_query(db: Session, store_id: str, question: str) -> dict[str, Any]:
    """
    Deterministic local intent-based natural-language query engine backed by SQLite queries.
    No external LLM API key required.
    """
    store = db.scalar(select(Store).where(Store.store_id == store_id))
    if not store:
        raise HTTPException(status_code=404, detail="Store not found.")

    q = question.lower().strip()
    products = db.scalars(select(Product).where(Product.store_id == store_id)).all()
    max_sale_str = db.scalar(select(func.max(DailySale.sale_date)).where(DailySale.store_id == store_id))
    anchor = date.fromisoformat(max_sale_str) if max_sale_str else date.today()

    # Intent 1: Fastest selling / top products
    if any(k in q for k in ("fastest", "top selling", "best selling", "popular", "high demand", "most sold")):
        s30 = (anchor - timedelta(days=29)).isoformat()
        rows = db.execute(
            select(
                DailySale.product_id,
                DailySale.product_name,
                DailySale.category,
                func.sum(DailySale.units_sold).label("units"),
                func.sum(DailySale.revenue).label("rev"),
            )
            .where(DailySale.store_id == store_id, DailySale.sale_date >= s30)
            .group_by(DailySale.product_id, DailySale.product_name, DailySale.category)
            .order_by(desc("units"))
            .limit(6)
        ).all()
        data = [
            {
                "product": r.product_name,
                "category": r.category,
                "units_sold_30d": int(r.units),
                "revenue_30d": round(float(r.rev), 2),
            }
            for r in rows
        ]
        summary = (
            f"Over the last 30 days (ending {anchor.isoformat()}), your fastest-selling item is "
            f"{data[0]['product']} ({data[0]['units_sold_30d']} units, INR {data[0]['revenue_30d']:,.0f}), "
            f"followed by {data[1]['product']} ({data[1]['units_sold_30d']} units)."
            if len(data) >= 2
            else "No recent sales records found."
        )
        return {"intent": "fastest_selling", "answer": summary, "records": data}

    # Intent 2: Run out / stock-out / shortage / reorder
    if any(k in q for k in ("run out", "stockout", "stock-out", "shortage", "low stock", "reorder", "next week", "critical")):
        stockout = get_stockout_predictions(db, store_id, horizon_days=7, status_filter="all")
        urgent = [i for i in stockout["items"] if i["status"] in ("Critical", "Low stock")][:8]
        records = [
            {
                "product": u["product_name"],
                "current_stock": u["current_stock"],
                "predicted_7d_demand": u["predicted_demand"],
                "coverage_days": u["coverage_days"],
                "status": u["status"],
            }
            for u in urgent
        ]
        summary = (
            f"{len(urgent)} urgent items may run low or stock out within the next 7 days. "
            f"Most urgent: {urgent[0]['product_name']} ({urgent[0]['current_stock']} units left, ~{urgent[0]['coverage_days']} days cover)."
            if urgent
            else "All products currently have more than 7 days of stock coverage."
        )
        return {"intent": "stockout_risk", "answer": summary, "records": records}

    # Intent 3: Overstocked / slow moving
    if any(k in q for k in ("overstock", "excess", "slow", "dead stock", "too much")):
        over = []
        for p in products:
            meta = compute_product_status(p, store)
            if meta["status"] == "Overstocked":
                over.append(
                    {
                        "product": p.product_name,
                        "category": p.category,
                        "available_units": p.available_units,
                        "coverage_days": meta["coverage_days"],
                        "tied_capital_inr": meta["inventory_value"],
                    }
                )
        over.sort(key=lambda x: x["tied_capital_inr"], reverse=True)
        total_cap = sum(x["tied_capital_inr"] for x in over)
        summary = (
            f"Found {len(over)} overstocked products (>{store.overstock_days} days cover) tying up INR {total_cap:,.0f} in working capital."
            if over
            else "No overstocked products detected."
        )
        return {"intent": "overstocked", "answer": summary, "records": over[:8]}

    # Intent 4: Sales change this month / revenue trend
    if any(k in q for k in ("sales change", "revenue", "this month", "trend", "growth", "performance")):
        s30 = (anchor - timedelta(days=29)).isoformat()
        p30_s = (anchor - timedelta(days=59)).isoformat()
        p30_e = (anchor - timedelta(days=30)).isoformat()
        cur_rev = float(
            db.scalar(
                select(func.sum(DailySale.revenue)).where(
                    DailySale.store_id == store_id, DailySale.sale_date >= s30
                )
            )
            or 0.0
        )
        prev_rev = float(
            db.scalar(
                select(func.sum(DailySale.revenue)).where(
                    DailySale.store_id == store_id,
                    DailySale.sale_date >= p30_s,
                    DailySale.sale_date <= p30_e,
                )
            )
            or 0.0
        )
        pct = round(((cur_rev - prev_rev) / prev_rev) * 100.0, 1) if prev_rev > 0 else 0.0
        return {
            "intent": "sales_trend",
            "answer": (
                f"Sales revenue over the last 30 days ({s30} to {anchor.isoformat()}) was INR {cur_rev:,.2f}, "
                f"which is {pct:+.1f}% compared to INR {prev_rev:,.2f} in the prior 30-day period."
            ),
            "records": [
                {"period": "Last 30 Days", "revenue_inr": round(cur_rev, 2)},
                {"period": "Prior 30 Days", "revenue_inr": round(prev_rev, 2)},
                {"period": "Change", "revenue_inr": round(cur_rev - prev_rev, 2)},
            ],
        }

    # Intent 5: Supplier price increase / distributor prices
    if any(k in q for k in ("supplier", "distributor", "price increase", "price hike", "cost", "expensive")):
        price_rows = db.scalars(
            select(PriceHistory)
            .where(PriceHistory.store_id == store_id)
            .order_by(PriceHistory.effective_date.asc())
        ).all()
        prod_map = {p.product_id: p for p in products}
        by_prod: dict[str, list[PriceHistory]] = {}
        for pr in price_rows:
            by_prod.setdefault(pr.product_id, []).append(pr)

        changes = []
        for pid, hist in by_prod.items():
            if len(hist) >= 2 and pid in prod_map:
                old_p = float(hist[0].purchase_price)
                new_p = float(hist[-1].purchase_price)
                if old_p > 0 and new_p > old_p * 1.02:
                    changes.append(
                        {
                            "supplier": prod_map[pid].supplier,
                            "product": prod_map[pid].product_name,
                            "previous_price_inr": old_p,
                            "latest_price_inr": new_p,
                            "increase_pct": round(((new_p - old_p) / old_p) * 100.0, 1),
                        }
                    )
        changes.sort(key=lambda x: x["increase_pct"], reverse=True)
        summary = (
            f"{len(changes)} supplier price increases detected. Highest increase: {changes[0]['supplier']} raised "
            f"{changes[0]['product']} by {changes[0]['increase_pct']:+.1f}% (INR {changes[0]['previous_price_inr']:.2f} -> INR {changes[0]['latest_price_inr']:.2f})."
            if changes
            else "No significant supplier purchase price increases recorded."
        )
        return {"intent": "supplier_price_changes", "answer": summary, "records": changes[:8]}

    # Intent 6: Expiry / wastage
    if any(k in q for k in ("expir", "spoil", "wastage", "shelf life")):
        exp_list = []
        for p in products:
            if p.expiry_date:
                try:
                    days_rem = (date.fromisoformat(p.expiry_date) - anchor).days
                    if days_rem <= store.expiry_alert_days:
                        exp_list.append(
                            {
                                "product": p.product_name,
                                "category": p.category,
                                "available_units": p.available_units,
                                "expiry_date": p.expiry_date,
                                "days_remaining": days_rem,
                                "at_risk_value_inr": round(p.available_units * p.purchase_price, 2),
                            }
                        )
                except ValueError:
                    pass
        exp_list.sort(key=lambda x: x["days_remaining"])
        summary = (
            f"{len(exp_list)} products are expiring within {store.expiry_alert_days} days. "
            f"Nearest expiry: {exp_list[0]['product']} in {exp_list[0]['days_remaining']} days ({exp_list[0]['available_units']} units)."
            if exp_list
            else f"No products are expiring within the next {store.expiry_alert_days} days."
        )
        return {"intent": "expiry_alerts", "answer": summary, "records": exp_list[:8]}

    # Fallback: search matching product or category name in query
    tokens = [t for t in re.findall(r"[a-z0-9]+", q) if len(t) >= 3]
    matched = [
        p for p in products if any(t in p.product_name.lower() or t in p.category.lower() for t in tokens)
    ]
    if matched:
        records = [
            {
                "product": p.product_name,
                "category": p.category,
                "available_units": p.available_units,
                "selling_price_inr": p.selling_price,
                "avg_daily_sales": p.average_daily_sales,
                "status": compute_product_status(p, store)["status"],
            }
            for p in matched[:8]
        ]
        return {
            "intent": "product_lookup",
            "answer": f"Found {len(matched)} matching products in your inventory. Showing top {len(records)} items below.",
            "records": records,
        }

    return {
        "intent": "help",
        "answer": (
            "I can answer questions backed by your live store database about: fastest-selling products, "
            "upcoming stock-outs, overstocked items, monthly sales trends, supplier price hikes, and expiring products. "
            "Try asking: 'Which items may run out next week?' or 'Which supplier increased product prices?'"
        ),
        "records": [],
    }


def run_what_if_simulation(
    db: Session,
    store_id: str,
    product_id: str,
    horizon_days: int = 14,
    demand_increase_pct: float = 0.0,
    delivery_delay_days: int = 0,
    existing_inventory_override: int | None = None,
    seasonal_multiplier: float = 1.0,
    replenishment_qty: int = 0,
    normal_lead_time_days: int = 2,
) -> dict[str, Any]:
    """
    Hypothetical scenario simulator comparing Baseline ML forecast vs Merchant Scenario.
    Clearly separated from actual ML predictions.
    """
    prod = db.scalar(select(Product).where(Product.store_id == store_id, Product.product_id == product_id))
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found.")

    ml_fc = get_product_forecast(db, store_id, product_id, horizon=horizon_days, model_choice="best")
    base_points = ml_fc["forecast_series"]

    baseline_stock = float(prod.available_units)
    sim_stock = float(existing_inventory_override if existing_inventory_override is not None else prod.available_units)

    demand_factor = (1.0 + demand_increase_pct / 100.0) * seasonal_multiplier
    arrival_day_base = normal_lead_time_days
    arrival_day_sim = normal_lead_time_days + delivery_delay_days

    timeline: list[dict[str, Any]] = []
    base_stockout_date: str | None = None
    sim_stockout_date: str | None = None
    base_shortage = 0.0
    sim_shortage = 0.0

    for idx, pt in enumerate(base_points, start=1):
        base_demand = float(pt["predicted_units"])
        sim_demand = round(max(0.0, base_demand * demand_factor), 2)

        if replenishment_qty > 0 and idx == arrival_day_base:
            baseline_stock += replenishment_qty
        if replenishment_qty > 0 and idx == arrival_day_sim:
            sim_stock += replenishment_qty

        baseline_stock -= base_demand
        sim_stock -= sim_demand

        if baseline_stock <= 0:
            if base_stockout_date is None:
                base_stockout_date = pt["date"]
            base_shortage += abs(min(0.0, baseline_stock)) if idx == len(base_points) else 0.0
        if sim_stock <= 0:
            if sim_stockout_date is None:
                sim_stockout_date = pt["date"]

        timeline.append(
            {
                "day": idx,
                "date": pt["date"],
                "baseline_demand": base_demand,
                "simulated_demand": sim_demand,
                "baseline_stock": round(max(0.0, baseline_stock), 1),
                "simulated_stock": round(max(0.0, sim_stock), 1),
            }
        )

    total_base_demand = round(sum(p["baseline_demand"] for p in timeline), 1)
    total_sim_demand = round(sum(p["simulated_demand"] for p in timeline), 1)
    avg_base_daily = total_base_demand / max(1, horizon_days)
    avg_sim_daily = total_sim_demand / max(1, horizon_days)

    init_base = float(prod.available_units) + (replenishment_qty if replenishment_qty > 0 and arrival_day_base <= horizon_days else 0)
    init_sim = float(existing_inventory_override if existing_inventory_override is not None else prod.available_units) + (
        replenishment_qty if replenishment_qty > 0 and arrival_day_sim <= horizon_days else 0
    )

    base_shortage = round(max(0.0, total_base_demand - init_base), 1)
    sim_shortage = round(max(0.0, total_sim_demand - init_sim), 1)

    base_cov = round(float(prod.available_units) / max(0.1, avg_base_daily), 1)
    sim_start_inv = float(existing_inventory_override if existing_inventory_override is not None else prod.available_units)
    sim_cov = round(sim_start_inv / max(0.1, avg_sim_daily), 1)

    return {
        "is_hypothetical_simulation": True,
        "notice": "Hypothetical Scenario Simulation — distinct from baseline ML demand forecast.",
        "product_id": prod.product_id,
        "product_name": prod.product_name,
        "horizon_days": horizon_days,
        "parameters": {
            "demand_increase_pct": demand_increase_pct,
            "delivery_delay_days": delivery_delay_days,
            "existing_inventory_used": sim_start_inv,
            "seasonal_multiplier": seasonal_multiplier,
            "replenishment_qty": replenishment_qty,
        },
        "baseline": {
            "starting_stock": int(prod.available_units),
            "predicted_demand": total_base_demand,
            "coverage_days": base_cov,
            "stockout_date": base_stockout_date,
            "expected_shortage": base_shortage,
        },
        "simulated": {
            "starting_stock": int(sim_start_inv),
            "predicted_demand": total_sim_demand,
            "coverage_days": sim_cov,
            "stockout_date": sim_stockout_date,
            "expected_shortage": sim_shortage,
        },
        "timeline": timeline,
    }
