"""
Synthetic Dataset Generator for StockUp AI.

Generates reproducible, internally consistent Indian kirana store datasets:
- 5 fictional Indian kirana stores
- 10 fictional distributors
- 105 products across 10 kirana categories
- 365 days (12 months) of daily product sales with weekday/weekend,
  seasonal, festival, and price-sensitivity dynamics
- Purchase invoices, line items, and inventory movements
- Exact stock balance consistency: initial + purchased - sold == current_stock
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

SEED = 42
DEFAULT_END_DATE = date(2026, 12, 17)

STORES = [
    {
        "store_id": "STR-001",
        "merchant_name": "Ramesh Gowda",
        "store_name": "Sri Lakshmi Kirana & General Store",
        "location": "Indiranagar, Bengaluru, Karnataka",
        "phone": "+91 98000 10201",
        "gstin": "29AABCS1429B1Z5",
        "is_demo_default": True,
    },
    {
        "store_id": "STR-002",
        "merchant_name": "Savita Kulkarni",
        "store_name": "Annapurna Super Mart",
        "location": "Gokulam, Mysuru, Karnataka",
        "phone": "+91 98000 10202",
        "gstin": "29AADCA9281K1Z2",
        "is_demo_default": False,
    },
    {
        "store_id": "STR-003",
        "merchant_name": "Basavaraj Patil",
        "store_name": "Namma Provision Stores",
        "location": "Vidyanagar, Hubballi, Karnataka",
        "phone": "+91 98000 10203",
        "gstin": "29AAECN5512H1Z8",
        "is_demo_default": False,
    },
    {
        "store_id": "STR-004",
        "merchant_name": "Harish Shetty",
        "store_name": "Kaveri Daily Needs",
        "location": "Kadri, Mangaluru, Karnataka",
        "phone": "+91 98000 10204",
        "gstin": "29AAFCK7719M1Z1",
        "is_demo_default": False,
    },
    {
        "store_id": "STR-005",
        "merchant_name": "Manjunath Rao",
        "store_name": "Shree Ganesh Kirana",
        "location": "S.S. Puram, Tumakuru, Karnataka",
        "phone": "+91 98000 10205",
        "gstin": "29AAGCS3304R1Z9",
        "is_demo_default": False,
    },
]

DISTRIBUTORS = [
    {
        "distributor_id": "DIST-001",
        "name": "Deccan Agro Distributors Pvt Ltd",
        "city": "Bengaluru",
        "gstin": "29AABCD1101A1Z1",
        "contact": "+91 80 4100 1101",
        "lead_time_days": 2,
        "categories": ["Rice", "Pulses", "Sugar"],
    },
    {
        "distributor_id": "DIST-002",
        "name": "Nandi Oils & Grains Wholesale",
        "city": "Bengaluru",
        "gstin": "29AABCN2202B1Z2",
        "contact": "+91 80 4100 2202",
        "lead_time_days": 2,
        "categories": ["Cooking oil", "Rice"],
    },
    {
        "distributor_id": "DIST-003",
        "name": "Kaveri Wholesale Traders",
        "city": "Mysuru",
        "gstin": "29AABCK3303C1Z3",
        "contact": "+91 821 240 3303",
        "lead_time_days": 3,
        "categories": ["Pulses", "Sugar", "Cooking oil"],
    },
    {
        "distributor_id": "DIST-004",
        "name": "Bengaluru FMCG Supply Co.",
        "city": "Bengaluru",
        "gstin": "29AABCB4404D1Z4",
        "contact": "+91 80 4100 4404",
        "lead_time_days": 1,
        "categories": ["Biscuits", "Snacks", "Personal care"],
    },
    {
        "distributor_id": "DIST-005",
        "name": "South India Dairy Supply",
        "city": "Bengaluru",
        "gstin": "29AABCS5505E1Z5",
        "contact": "+91 80 4100 5505",
        "lead_time_days": 1,
        "categories": ["Dairy products"],
    },
    {
        "distributor_id": "DIST-006",
        "name": "Sahyadri Foods Wholesale",
        "city": "Tumakuru",
        "gstin": "29AABCS6606F1Z6",
        "contact": "+91 816 220 6606",
        "lead_time_days": 3,
        "categories": ["Biscuits", "Snacks", "Beverages"],
    },
    {
        "distributor_id": "DIST-007",
        "name": "Apex Beverage Distributors",
        "city": "Bengaluru",
        "gstin": "29AABCA7707G1Z7",
        "contact": "+91 80 4100 7707",
        "lead_time_days": 2,
        "categories": ["Beverages", "Dairy products"],
    },
    {
        "distributor_id": "DIST-008",
        "name": "Vijayanagar Home Care Agencies",
        "city": "Bengaluru",
        "gstin": "29AABCV8808H1Z8",
        "contact": "+91 80 4100 8808",
        "lead_time_days": 2,
        "categories": ["Household products", "Personal care"],
    },
    {
        "distributor_id": "DIST-009",
        "name": "Metro Kirana Logistics",
        "city": "Hubballi",
        "gstin": "29AABCM9909J1Z9",
        "contact": "+91 836 230 9909",
        "lead_time_days": 4,
        "categories": ["Household products", "Snacks", "Rice"],
    },
    {
        "distributor_id": "DIST-010",
        "name": "Malnad Spice & Pulses Co.",
        "city": "Mangaluru",
        "gstin": "29AABCM1010K1Z0",
        "contact": "+91 824 240 1010",
        "lead_time_days": 3,
        "categories": ["Pulses", "Cooking oil", "Beverages"],
    },
]

# 105 products across 10 required kirana categories
# Format: (name, category, purchase_price, selling_price, base_daily_demand, shelf_life_days)
PRODUCT_CATALOG: list[tuple[str, str, float, float, float, int]] = [
    # Rice (11)
    ("Sona Masoori Rice 5kg", "Rice", 275.0, 315.0, 6.2, 365),
    ("Sona Masoori Rice 10kg", "Rice", 540.0, 610.0, 3.1, 365),
    ("India Gate Classic Basmati 1kg", "Rice", 142.0, 168.0, 4.4, 365),
    ("Daawat Rozana Basmati 5kg", "Rice", 390.0, 445.0, 2.5, 365),
    ("Kolam Steam Rice 5kg", "Rice", 265.0, 305.0, 3.8, 365),
    ("Brown Basmati Rice 1kg", "Rice", 118.0, 140.0, 1.8, 300),
    ("Idli Rice Ponni 5kg", "Rice", 240.0, 280.0, 3.4, 365),
    ("Matta Boiled Rice 5kg", "Rice", 255.0, 295.0, 2.1, 365),
    ("Jeera Samba Rice 1kg", "Rice", 110.0, 130.0, 1.9, 365),
    ("Broken Rice Mogra 5kg", "Rice", 185.0, 215.0, 2.6, 300),
    ("Organic Sona Masoori 2kg", "Rice", 148.0, 175.0, 1.6, 300),
    # Cooking oil (10)
    ("Fortune Sunlite Refined Oil 1L", "Cooking oil", 132.0, 150.0, 8.5, 240),
    ("Gold Winner Sunflower Oil 1L", "Cooking oil", 136.0, 154.0, 7.2, 240),
    ("Freedom Sunflower Oil 5L Jar", "Cooking oil", 660.0, 735.0, 2.2, 240),
    ("Saffola Gold Blended Oil 1L", "Cooking oil", 172.0, 198.0, 4.1, 240),
    ("Dhara Mustard Oil 1L", "Cooking oil", 158.0, 182.0, 3.3, 270),
    ("Idhayam Gingelly Oil 500ml", "Cooking oil", 165.0, 190.0, 2.4, 270),
    ("Parachute Virgin Coconut Oil 500ml", "Cooking oil", 175.0, 205.0, 2.7, 300),
    ("Fortune Rice Bran Oil 1L", "Cooking oil", 145.0, 168.0, 3.0, 240),
    ("Gemini Groundnut Oil 1L", "Cooking oil", 178.0, 205.0, 2.9, 240),
    ("Ruchi Gold Palmolein Oil 1L", "Cooking oil", 104.0, 120.0, 5.4, 210),
    # Sugar (10)
    ("Parry's Pure White Sugar 1kg", "Sugar", 44.0, 52.0, 9.8, 365),
    ("Madhur Sulphur-Free Sugar 1kg", "Sugar", 48.0, 56.0, 7.1, 365),
    ("Madhur Pure Sugar 5kg", "Sugar", 232.0, 265.0, 2.4, 365),
    ("Organic Brown Sugar 500g", "Sugar", 52.0, 65.0, 1.9, 365),
    ("24 Mantra Jaggery Powder 500g", "Sugar", 58.0, 72.0, 2.8, 270),
    ("Desi Kolhapur Jaggery Block 1kg", "Sugar", 72.0, 88.0, 3.2, 240),
    ("Trust Classic Sugar Sachets 500g", "Sugar", 49.0, 60.0, 1.7, 365),
    ("Mishri Rock Sugar 250g", "Sugar", 32.0, 42.0, 1.5, 365),
    ("Bura Desi Khandsari Sugar 1kg", "Sugar", 64.0, 78.0, 1.8, 300),
    ("Uttam Cane Sugar 2kg", "Sugar", 88.0, 102.0, 3.5, 365),
    # Pulses (11)
    ("Tata Sampann Toor Dal 1kg", "Pulses", 156.0, 182.0, 6.4, 270),
    ("Unpolished Moong Dal 1kg", "Pulses", 132.0, 155.0, 4.9, 270),
    ("Urad Gota Whole 1kg", "Pulses", 148.0, 174.0, 4.2, 270),
    ("Chana Dal Premium 1kg", "Pulses", 94.0, 112.0, 4.6, 270),
    ("Masoor Dal Red 1kg", "Pulses", 108.0, 128.0, 3.7, 270),
    ("Kabuli Chana Bold 500g", "Pulses", 78.0, 94.0, 2.9, 300),
    ("Rajma Chitra 500g", "Pulses", 82.0, 98.0, 2.5, 300),
    ("Green Moong Whole 1kg", "Pulses", 126.0, 148.0, 2.8, 270),
    ("Kala Chana Desi 1kg", "Pulses", 88.0, 105.0, 3.4, 300),
    ("Roasted Bengal Gram Dalia 500g", "Pulses", 62.0, 76.0, 3.1, 210),
    ("Lobia White Eyed Beans 500g", "Pulses", 74.0, 90.0, 1.7, 300),
    # Biscuits (11)
    ("Parle-G Gold Biscuits 250g", "Biscuits", 21.0, 25.0, 12.4, 150),
    ("Britannia Good Day Butter 200g", "Biscuits", 33.0, 40.0, 8.9, 150),
    ("Britannia Marie Gold 250g", "Biscuits", 29.0, 35.0, 7.6, 150),
    ("Sunfeast Dark Fantasy Choco 150g", "Biscuits", 48.0, 60.0, 4.8, 140),
    ("Cadbury Oreo Vanilla Creme 120g", "Biscuits", 28.0, 35.0, 6.2, 150),
    ("Parle Monaco Classic 200g", "Biscuits", 24.0, 30.0, 5.5, 140),
    ("Britannia NutriChoice Digestive 250g", "Biscuits", 42.0, 50.0, 4.3, 150),
    ("Unibic Choco Chip Cookies 150g", "Biscuits", 36.0, 45.0, 3.2, 140),
    ("Bourbon Chocolate Cream 150g", "Biscuits", 29.0, 35.0, 5.9, 150),
    ("Krackjack Sweet & Salty 200g", "Biscuits", 24.0, 30.0, 4.7, 140),
    ("Hide & Seek Fab Choco 112g", "Biscuits", 25.0, 30.0, 4.1, 140),
    # Dairy products (10)
    ("Nandini GoodLife Toned Milk 1L", "Dairy products", 54.0, 62.0, 14.2, 60),
    ("Amul Taaza Toned Milk 1L", "Dairy products", 62.0, 70.0, 11.0, 75),
    ("Amul Pasteurised Butter 100g", "Dairy products", 49.0, 58.0, 6.8, 90),
    ("Amul Fresh Paneer Block 200g", "Dairy products", 78.0, 92.0, 5.4, 21),
    ("Nandini Thick Curd Pouch 500g", "Dairy products", 27.0, 32.0, 10.6, 12),
    ("Amul Processed Cheese Slices 200g", "Dairy products", 112.0, 132.0, 3.6, 120),
    ("Nandini Pure Cow Ghee 500ml", "Dairy products", 295.0, 335.0, 2.9, 180),
    ("Amul Mithai Mate Condensed 200g", "Dairy products", 56.0, 66.0, 2.3, 180),
    ("Nestle Milkmaid 380g", "Dairy products", 122.0, 142.0, 2.1, 180),
    ("Amul Kool Cafe Bottle 200ml", "Dairy products", 21.0, 25.0, 6.5, 90),
    # Snacks (11)
    ("Lay's India's Magic Masala 50g", "Snacks", 16.5, 20.0, 13.0, 120),
    ("Kurkure Masala Munch 75g", "Snacks", 16.5, 20.0, 10.8, 120),
    ("Haldiram's Aloo Bhujia 200g", "Snacks", 45.0, 55.0, 6.3, 140),
    ("Haldiram's Moong Dal Namkeen 200g", "Snacks", 46.0, 56.0, 5.2, 140),
    ("Bingo! Mad Angles Achaari 66g", "Snacks", 16.5, 20.0, 7.1, 120),
    ("Maggi 2-Minute Masala Noodles 280g", "Snacks", 48.0, 56.0, 9.4, 180),
    ("Yippee Magic Masala Noodles 240g", "Snacks", 42.0, 50.0, 5.6, 180),
    ("MTR Khaman Dhokla Mix 180g", "Snacks", 48.0, 58.0, 2.7, 180),
    ("Act II Butter Popcorn 90g", "Snacks", 26.0, 32.0, 4.9, 150),
    ("Bikaji Bikaneri Bhujia 400g", "Snacks", 88.0, 105.0, 3.3, 140),
    ("Balaji Simply Salted Wafers 65g", "Snacks", 16.5, 20.0, 6.4, 120),
    # Beverages (10)
    ("Tata Tea Gold 500g", "Beverages", 235.0, 275.0, 4.6, 270),
    ("Brooke Bond Red Label 500g", "Beverages", 215.0, 250.0, 5.2, 270),
    ("Bru Instant Coffee 100g", "Beverages", 168.0, 198.0, 3.8, 300),
    ("Nescafe Classic Coffee 90g", "Beverages", 265.0, 310.0, 2.9, 300),
    ("Paper Boat Aamras Drink 250ml", "Beverages", 24.0, 30.0, 6.2, 150),
    ("Real Mixed Fruit Juice 1L", "Beverages", 98.0, 118.0, 4.1, 150),
    ("Maaza Mango Drink 600ml", "Beverages", 33.0, 40.0, 8.7, 150),
    ("Sprite Lime Lemon 750ml", "Beverages", 34.0, 42.0, 7.9, 150),
    ("Bournvita Health Drink 500g", "Beverages", 198.0, 232.0, 3.1, 240),
    ("Horlicks Classic Malt 500g", "Beverages", 205.0, 240.0, 2.8, 240),
    # Personal care (11)
    ("Lifebuoy Total Soap 125g", "Personal care", 29.0, 36.0, 7.8, 365),
    ("Dettol Original Soap 125g", "Personal care", 36.0, 44.0, 6.9, 365),
    ("Santoor Sandal & Turmeric 150g", "Personal care", 34.0, 42.0, 6.2, 365),
    ("Colgate Strong Teeth Paste 200g", "Personal care", 92.0, 110.0, 5.4, 365),
    ("Closeup Red Hot Gel 150g", "Personal care", 76.0, 92.0, 4.3, 365),
    ("Clinic Plus Strong Shampoo 340ml", "Personal care", 168.0, 198.0, 3.2, 365),
    ("Head & Shoulders Cool Menthol 180ml", "Personal care", 156.0, 185.0, 2.9, 365),
    ("Parachute Coconut Hair Oil 300ml", "Personal care", 104.0, 124.0, 4.1, 365),
    ("Vaseline Intensive Lotion 200ml", "Personal care", 142.0, 168.0, 2.4, 365),
    ("Ponds Dreamflower Talc 200g", "Personal care", 98.0, 118.0, 2.2, 365),
    ("Whisper Ultra Clean Pads 15s", "Personal care", 132.0, 158.0, 3.5, 365),
    # Household products (10)
    ("Surf Excel Quick Wash 1kg", "Household products", 118.0, 138.0, 5.8, 365),
    ("Tide Plus Double Power 1kg", "Household products", 106.0, 125.0, 5.1, 365),
    ("Vim Dishwash Gel Lemon 500ml", "Household products", 92.0, 110.0, 6.0, 365),
    ("Lizol Disinfectant Citrus 500ml", "Household products", 96.0, 115.0, 4.7, 365),
    ("Harpic Power Plus Toilet 500ml", "Household products", 88.0, 105.0, 4.9, 365),
    ("Colin Glass Cleaner Spray 500ml", "Household products", 84.0, 99.0, 2.6, 365),
    ("Good Knight Gold Flash Refill 45ml", "Household products", 68.0, 82.0, 4.4, 365),
    ("Odonil Room Freshener Block 75g", "Household products", 46.0, 58.0, 3.3, 365),
    ("Scotch-Brite Scrub Pad Pack of 3", "Household products", 38.0, 48.0, 4.2, 365),
    ("Duracell AA Alkaline Pack of 4", "Household products", 132.0, 160.0, 2.3, 365),
]

# Indian Festival & Seasonal Calendar dates (month, day) -> (name, boost_factor)
FESTIVAL_WINDOWS = [
    (date(2025, 12, 25), "Christmas", 1.18),
    (date(2026, 1, 1), "New Year", 1.22),
    (date(2026, 1, 14), "Makar Sankranti / Pongal", 1.32),
    (date(2026, 1, 26), "Republic Day", 1.12),
    (date(2026, 3, 4), "Holi", 1.28),
    (date(2026, 3, 19), "Ugadi / Gudi Padwa", 1.35),
    (date(2026, 3, 21), "Eid-ul-Fitr", 1.30),
    (date(2026, 8, 15), "Independence Day", 1.14),
    (date(2026, 8, 28), "Raksha Bandhan", 1.25),
    (date(2026, 9, 14), "Ganesh Chaturthi", 1.34),
    (date(2026, 10, 20), "Dussehra / Vijayadashami", 1.36),
    (date(2026, 11, 8), "Diwali", 1.52),
]


def festival_signal(d: date) -> tuple[int, str, float]:
    """Return (is_festival_window, festival_name, multiplier) for date d."""
    best_name = ""
    best_mult = 1.0
    for f_date, f_name, f_boost in FESTIVAL_WINDOWS:
        diff = (f_date - d).days
        # Pre-festival buildup (-4 to +1 days)
        if -1 <= diff <= 4:
            decay = 1.0 - (abs(diff) * 0.14)
            mult = 1.0 + (f_boost - 1.0) * max(0.3, decay)
            if mult > best_mult:
                best_mult = mult
                best_name = f_name
    return (1 if best_mult > 1.0 else 0), best_name, best_mult


def seasonal_multiplier(category: str, month: int) -> float:
    """Category-specific seasonal demand multiplier for Indian retail."""
    if category == "Beverages":
        if month in (3, 4, 5):  # Summer cold drinks / juices
            return 1.28
        if month in (7, 8, 12):  # Monsoon / winter tea & coffee
            return 1.15
        return 0.96
    if category == "Dairy products":
        if month in (3, 4, 5):
            return 1.16
        return 1.0
    if category in ("Snacks", "Biscuits"):
        if month in (10, 11, 12):  # Festive & holiday season
            return 1.22
        if month in (6, 7, 8):  # Monsoon tea-time snacks
            return 1.12
        return 0.97
    if category in ("Cooking oil", "Sugar", "Pulses"):
        if month in (9, 10, 11):  # Heavy festive cooking
            return 1.24
        return 1.0
    if category == "Household products":
        if month in (6, 7, 8, 10):  # Monsoon hygiene & Diwali cleaning
            return 1.18
        return 0.98
    return 1.0


def match_distributor(category: str, idx: int) -> dict[str, Any]:
    candidates = [d for d in DISTRIBUTORS if category in d["categories"]]
    if not candidates:
        candidates = DISTRIBUTORS
    return candidates[idx % len(candidates)]


def generate_dataset(output_dir: Path, end_date: date = DEFAULT_END_DATE, days: int = 365) -> dict[str, Any]:
    rng = np.random.default_rng(SEED)
    output_dir.mkdir(parents=True, exist_ok=True)
    start_date = end_date - timedelta(days=days - 1)
    date_list = [start_date + timedelta(days=i) for i in range(days)]

    stores_df = pd.DataFrame(STORES)
    distributors_df = pd.DataFrame(
        [{k: v for k, v in d.items() if k != "categories"} for d in DISTRIBUTORS]
    )

    products_rows: list[dict[str, Any]] = []
    daily_sales_rows: list[dict[str, Any]] = []
    invoices_rows: list[dict[str, Any]] = []
    invoice_items_rows: list[dict[str, Any]] = []
    movements_rows: list[dict[str, Any]] = []
    price_history_rows: list[dict[str, Any]] = []

    # Target stock profile assignments for Store 1 so dashboard shows meaningful variety
    # Indices in PRODUCT_CATALOG
    critical_indices = {1, 11, 21, 31, 42, 53, 63, 74}       # 8 critical items
    low_stock_indices = {2, 12, 22, 32, 43, 54, 64, 75, 85, 95, 4, 34}  # 12 low stock items
    overstocked_indices = {5, 9, 15, 25, 36, 46, 58, 68, 78, 88, 98, 100, 102, 104}  # 14 overstocked
    price_hike_indices = {11, 12, 31, 32, 1, 73}  # 6 products with supplier price hike (+7% to +13%)
    expiring_soon_indices = {55, 56, 44, 64, 66, 77}  # 6 items expiring within 4..18 days after end_date

    invoice_counter = 1000
    movement_counter = 1
    sku_counter = 1

    for s_idx, store in enumerate(STORES):
        store_id = store["store_id"]
        # Store 1 gets all 105 products; stores 2-5 get deterministic 45-product slices
        if s_idx == 0:
            store_catalog_indices = list(range(len(PRODUCT_CATALOG)))
            store_scale = 1.0
        else:
            perm = rng.permutation(len(PRODUCT_CATALOG))
            store_catalog_indices = sorted(perm[:45].tolist())
            store_scale = float(rng.uniform(0.75, 1.15))

        # Track monthly purchase orders grouped by (distributor_id, cycle_index)
        store_invoices_map: dict[tuple[str, int], list[dict[str, Any]]] = {}

        for p_cat_idx in store_catalog_indices:
            name, category, base_buy, base_sell, base_daily, shelf_life = PRODUCT_CATALOG[p_cat_idx]
            product_id = f"PRD-{sku_counter:04d}"
            sku_counter += 1

            dist = match_distributor(category, p_cat_idx + s_idx)
            dist_id = dist["distributor_id"]

            # Store-specific price slight variance
            buy_price = round(base_buy * (1.0 + (s_idx * 0.015 if s_idx > 0 else 0.0)), 2)
            sell_price = round(base_sell * (1.0 + (s_idx * 0.015 if s_idx > 0 else 0.0)), 2)
            effective_base = base_daily * store_scale

            # Simulate 365 days of demand
            product_sales_qty: list[int] = []
            # Trend slope (some growing, some flat, some slightly declining)
            trend_slope = float(rng.uniform(-0.08, 0.22))
            if p_cat_idx in (11, 42, 53, 63, 95):  # highlight fast movers
                trend_slope = 0.25

            for day_i, d in enumerate(date_list):
                dow = d.weekday()  # 0=Mon .. 6=Sun
                is_weekend = 1 if dow >= 5 else 0
                is_fest, fest_name, fest_mult = festival_signal(d)
                seas_mult = seasonal_multiplier(category, d.month)

                # Weekend effect by category
                if category in ("Snacks", "Biscuits", "Beverages", "Dairy products"):
                    dow_mult = 1.28 if is_weekend else (0.94 if dow in (0, 1) else 1.0)
                else:
                    dow_mult = 1.15 if is_weekend else 0.98

                # Month-start salary/ration cycle boost (1st to 7th of month)
                salary_mult = 1.18 if d.day <= 7 and category in ("Rice", "Cooking oil", "Sugar", "Pulses", "Household products") else 1.0

                # Gradual trend over 365 days
                progress = day_i / max(1, days - 1)
                trend_mult = 1.0 + trend_slope * progress

                # Recent price hike dampening if hiked in last 45 days
                active_sell = sell_price
                price_mult = 1.0
                if p_cat_idx in price_hike_indices and day_i >= days - 45:
                    active_sell = round(sell_price * 1.08, 2)
                    price_mult = 0.96

                lam = max(
                    0.25,
                    effective_base * seas_mult * fest_mult * dow_mult * salary_mult * trend_mult * price_mult,
                )
                qty = int(rng.poisson(lam))
                product_sales_qty.append(qty)

                daily_sales_rows.append(
                    {
                        "sale_date": d.isoformat(),
                        "store_id": store_id,
                        "product_id": product_id,
                        "product_name": name,
                        "category": category,
                        "units_sold": qty,
                        "unit_price": active_sell,
                        "revenue": round(qty * active_sell, 2),
                        "day_of_week": dow,
                        "month": d.month,
                        "is_weekend": is_weekend,
                        "is_festival": is_fest,
                        "festival_name": fest_name,
                    }
                )

            total_sold = int(sum(product_sales_qty))
            recent_14_avg = float(np.mean(product_sales_qty[-14:]))
            avg_daily_sales = round(recent_14_avg, 2)

            # Determine desired ending stock at end_date for realism
            if s_idx == 0:
                if p_cat_idx in critical_indices:
                    target_end_stock = max(1, int(round(recent_14_avg * float(rng.uniform(0.8, 2.5)))))
                elif p_cat_idx in low_stock_indices:
                    target_end_stock = max(3, int(round(recent_14_avg * float(rng.uniform(4.0, 6.5)))))
                elif p_cat_idx in overstocked_indices:
                    target_end_stock = max(40, int(round(recent_14_avg * float(rng.uniform(38.0, 58.0)))))
                else:
                    target_end_stock = max(12, int(round(recent_14_avg * float(rng.uniform(11.0, 26.0)))))
            else:
                target_end_stock = max(5, int(round(recent_14_avg * float(rng.uniform(5.0, 32.0)))))

            # Initial stock ~15 days of demand
            initial_stock = max(15, int(round(effective_base * 15)))
            needed_purchases = max(0, total_sold + target_end_stock - initial_stock)

            # Split purchases into ~12 monthly cycles (every ~30 days)
            num_cycles = 12
            # Leave slight variation across cycles; final cycle determines ending stock
            cycle_shares = rng.dirichlet(np.ones(num_cycles) * 4.0)
            cycle_qtys = [int(round(needed_purchases * sh)) for sh in cycle_shares]
            diff = needed_purchases - sum(cycle_qtys)
            cycle_qtys[-1] = max(0, cycle_qtys[-1] + diff)

            # Record opening stock movement
            movements_rows.append(
                {
                    "movement_id": f"MOV-{movement_counter:06d}",
                    "store_id": store_id,
                    "product_id": product_id,
                    "movement_type": "OPENING_STOCK",
                    "quantity_delta": initial_stock,
                    "unit_cost": buy_price,
                    "reference": "OPENING-BALANCE",
                    "movement_date": start_date.isoformat(),
                    "notes": "Initial opening inventory balance",
                }
            )
            movement_counter += 1

            # Record price history (initial + optional recent hike)
            price_history_rows.append(
                {
                    "store_id": store_id,
                    "product_id": product_id,
                    "distributor_id": dist_id,
                    "purchase_price": buy_price,
                    "effective_date": start_date.isoformat(),
                }
            )

            latest_buy_price = buy_price
            for c_idx, p_qty in enumerate(cycle_qtys):
                if p_qty <= 0:
                    continue
                inv_day = start_date + timedelta(days=min(days - 2, c_idx * 30 + 3 + (p_cat_idx % 4)))
                c_buy = buy_price
                if p_cat_idx in price_hike_indices and c_idx >= 10:
                    hike_factor = 1.09 + (p_cat_idx % 4) * 0.015
                    c_buy = round(buy_price * hike_factor, 2)
                    latest_buy_price = c_buy
                    if c_idx == 10:
                        price_history_rows.append(
                            {
                                "store_id": store_id,
                                "product_id": product_id,
                                "distributor_id": dist_id,
                                "purchase_price": c_buy,
                                "effective_date": inv_day.isoformat(),
                            }
                        )

                store_invoices_map.setdefault((dist_id, c_idx), []).append(
                    {
                        "product_id": product_id,
                        "product_name": name,
                        "quantity": p_qty,
                        "unit_price": c_buy,
                        "inv_date": inv_day,
                    }
                )

            # Determine expiry date
            if s_idx == 0 and p_cat_idx in expiring_soon_indices:
                days_to_exp = 5 + (p_cat_idx % 14)
                expiry_dt = end_date + timedelta(days=days_to_exp)
            else:
                days_to_exp = max(25, int(shelf_life * float(rng.uniform(0.35, 0.90))))
                expiry_dt = end_date + timedelta(days=days_to_exp)

            # Exact verified ending stock
            final_stock = initial_stock + sum(cycle_qtys) - total_sold
            latest_sell_price = round(sell_price * 1.08, 2) if p_cat_idx in price_hike_indices else sell_price

            products_rows.append(
                {
                    "product_id": product_id,
                    "store_id": store_id,
                    "product_name": name,
                    "category": category,
                    "purchase_price": latest_buy_price,
                    "selling_price": latest_sell_price,
                    "available_units": final_stock,
                    "supplier": dist["name"],
                    "distributor_id": dist_id,
                    "expiry_date": expiry_dt.isoformat(),
                    "last_updated": end_date.isoformat(),
                    "average_daily_sales": avg_daily_sales,
                    "initial_stock": initial_stock,
                    "total_purchased": int(sum(cycle_qtys)),
                    "total_sold": total_sold,
                }
            )

        # Materialize distributor purchase invoices & purchase movements for this store
        for (dist_id, c_idx), items in sorted(store_invoices_map.items(), key=lambda x: (x[0][1], x[0][0])):
            invoice_counter += 1
            inv_id = f"INV-SYN-{invoice_counter}"
            inv_num = f"SYN-{store_id[-3:]}-{2026 if items[0]['inv_date'].year == 2026 else 2025}-{invoice_counter}"
            inv_date = items[0]["inv_date"].isoformat()
            dist_obj = next(d for d in DISTRIBUTORS if d["distributor_id"] == dist_id)

            subtotal = round(sum(it["quantity"] * it["unit_price"] for it in items), 2)
            tax_amount = round(subtotal * 0.05, 2)
            total_amount = round(subtotal + tax_amount, 2)
            hash_src = f"{store_id}:{inv_num}:{inv_date}:{total_amount}"
            file_hash = hashlib.sha256(hash_src.encode("utf-8")).hexdigest()

            invoices_rows.append(
                {
                    "invoice_id": inv_id,
                    "store_id": store_id,
                    "distributor_id": dist_id,
                    "distributor_name": dist_obj["name"],
                    "invoice_number": inv_num,
                    "invoice_date": inv_date,
                    "subtotal": subtotal,
                    "tax_amount": tax_amount,
                    "total_amount": total_amount,
                    "file_hash": file_hash,
                    "status": "verified",
                    "source": "synthetic_seed",
                }
            )

            for it in items:
                line_total = round(it["quantity"] * it["unit_price"], 2)
                invoice_items_rows.append(
                    {
                        "invoice_id": inv_id,
                        "store_id": store_id,
                        "product_id": it["product_id"],
                        "product_name": it["product_name"],
                        "quantity": it["quantity"],
                        "unit_price": it["unit_price"],
                        "line_total": line_total,
                    }
                )
                movements_rows.append(
                    {
                        "movement_id": f"MOV-{movement_counter:06d}",
                        "store_id": store_id,
                        "product_id": it["product_id"],
                        "movement_type": "PURCHASE",
                        "quantity_delta": it["quantity"],
                        "unit_cost": it["unit_price"],
                        "reference": inv_num,
                        "movement_date": inv_date,
                        "notes": f"Distributor purchase from {dist_obj['name']}",
                    }
                )
                movement_counter += 1

    # Also summarize monthly sales movements for movement history ledger (keep DB lightweight while consistent)
    sales_df = pd.DataFrame(daily_sales_rows)
    sales_df["sale_month"] = sales_df["sale_date"].str.slice(0, 7)
    monthly_sales = (
        sales_df.groupby(["store_id", "product_id", "sale_month"], as_index=False)
        .agg({"units_sold": "sum", "unit_price": "mean", "sale_date": "max"})
    )
    for row in monthly_sales.itertuples(index=False):
        movements_rows.append(
            {
                "movement_id": f"MOV-{movement_counter:06d}",
                "store_id": row.store_id,
                "product_id": row.product_id,
                "movement_type": "SALE",
                "quantity_delta": -int(row.units_sold),
                "unit_cost": round(float(row.unit_price), 2),
                "reference": f"POS-AGG-{row.sale_month}",
                "movement_date": row.sale_date,
                "notes": f"Aggregated POS sales for {row.sale_month}",
            }
        )
        movement_counter += 1

    products_df = pd.DataFrame(products_rows)
    invoices_df = pd.DataFrame(invoices_rows)
    invoice_items_df = pd.DataFrame(invoice_items_rows)
    movements_df = pd.DataFrame(movements_rows)
    price_history_df = pd.DataFrame(price_history_rows)

    # Save CSVs
    stores_df.to_csv(output_dir / "stores.csv", index=False)
    distributors_df.to_csv(output_dir / "distributors.csv", index=False)
    products_df.to_csv(output_dir / "products.csv", index=False)
    sales_df.drop(columns=["sale_month"]).to_csv(output_dir / "daily_sales.csv", index=False)
    invoices_df.to_csv(output_dir / "purchase_invoices.csv", index=False)
    invoice_items_df.to_csv(output_dir / "invoice_items.csv", index=False)
    movements_df.to_csv(output_dir / "inventory_movements.csv", index=False)
    price_history_df.to_csv(output_dir / "price_history.csv", index=False)

    # Consistency verification
    for row in products_df.itertuples(index=False):
        assert row.initial_stock + row.total_purchased - row.total_sold == row.available_units, (
            f"Stock mismatch for {row.product_id}"
        )

    summary = {
        "seed": SEED,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "stores": len(stores_df),
        "distributors": len(distributors_df),
        "products_total": len(products_df),
        "demo_store_products": int((products_df["store_id"] == "STR-001").sum()),
        "daily_sales_rows": len(sales_df),
        "purchase_invoices": len(invoices_df),
        "invoice_line_items": len(invoice_items_df),
        "inventory_movements": len(movements_df),
        "categories": sorted(products_df["category"].unique().tolist()),
    }
    (output_dir / "dataset_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate StockUp AI synthetic kirana dataset")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "data" / "synthetic",
    )
    parser.add_argument("--end-date", type=str, default=DEFAULT_END_DATE.isoformat())
    parser.add_argument("--days", type=int, default=365)
    args = parser.parse_args()

    result = generate_dataset(args.output_dir, date.fromisoformat(args.end_date), args.days)
    print(json.dumps(result, indent=2))
