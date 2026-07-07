"""Generate the retail star-schema CSVs for the Power BI showcase.

Deterministic (seeded). Shapes chosen to make the DAX interesting:
  * 3 full years -> real time intelligence (YoY needs year 1 as baseline)
  * stores opening mid-history -> same-store sales is a real measure,
    not a copy of total sales
  * regional price/volume differences -> RLS demo shows visibly different
    numbers per role
  * a returns fact at different grain -> multi-fact model, no bidirectional
    filter shortcuts
"""

import csv
import pathlib
import random
from datetime import date, timedelta

rng = random.Random(20260707)
OUT = pathlib.Path(__file__).parent / "data"
OUT.mkdir(exist_ok=True)

REGIONS = {"Northeast": 1.15, "South": 0.95, "Midwest": 0.90, "West": 1.20}
CATEGORIES = {
    "Electronics": (80, 900), "Home & Kitchen": (15, 250),
    "Apparel": (10, 120), "Sports": (12, 300), "Beauty": (6, 90),
}
START, END = date(2023, 1, 1), date(2025, 12, 31)

# ---- dim_store: 15 stores, 5 open mid-history ----
stores = []
for i in range(15):
    region = list(REGIONS)[i % 4]
    opened = START if i < 10 else date(2024, rng.randint(3, 9), 1)
    stores.append({"store_id": f"S{i+1:03d}", "store_name": f"Store {i+1:02d}",
                   "region": region, "opened_date": opened.isoformat()})
with open(OUT / "dim_store.csv", "w", newline="") as f:
    w = csv.DictWriter(f, stores[0].keys()); w.writeheader(); w.writerows(stores)

# ---- dim_product: 200 products ----
products = []
for i in range(200):
    cat = list(CATEGORIES)[i % 5]
    lo, hi = CATEGORIES[cat]
    price = round(rng.uniform(lo, hi), 2)
    products.append({
        "product_id": f"P{i+1:04d}",
        "product_name": f"{cat.split(' ')[0]} Item {i+1:03d}",
        "category": cat,
        "subcategory": f"{cat} - Line {(i % 4) + 1}",
        "unit_price": price,
        "unit_cost": round(price * rng.uniform(0.45, 0.7), 2),
    })
with open(OUT / "dim_product.csv", "w", newline="") as f:
    w = csv.DictWriter(f, products[0].keys()); w.writeheader(); w.writerows(products)

# ---- fact_sales ----
n_rows = 0
with open(OUT / "fact_sales.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["sale_id", "sale_date", "store_id", "product_id",
                "customer_id", "quantity", "gross_amount", "discount_amount"])
    d = START
    sale_id = 1
    while d <= END:
        # seasonality: Nov-Dec spike, summer dip; weekend lift; YoY growth
        base = 55
        month_f = {11: 1.6, 12: 1.9, 1: 0.8, 7: 0.85, 8: 0.85}.get(d.month, 1.0)
        dow_f = 1.35 if d.weekday() >= 5 else 1.0
        growth = 1.0 + 0.12 * ((d - START).days / 365)
        for s in stores:
            if date.fromisoformat(s["opened_date"]) > d:
                continue
            lam = base / 15 * month_f * dow_f * growth * REGIONS[s["region"]]
            for _ in range(max(0, int(rng.gauss(lam, lam ** 0.5)))):
                p = products[rng.randrange(200)]
                qty = rng.choices([1, 2, 3, 4], weights=[70, 18, 8, 4])[0]
                gross = round(p["unit_price"] * qty, 2)
                disc = round(gross * rng.choice([0, 0, 0, 0.05, 0.1, 0.2]), 2)
                w.writerow([sale_id, d.isoformat(), s["store_id"],
                            p["product_id"], f"C{rng.randint(1, 6000):05d}",
                            qty, gross, disc])
                sale_id += 1
                n_rows += 1
        d += timedelta(days=1)

# ---- fact_returns: ~4% of sales return within 30 days ----
with open(OUT / "fact_sales.csv") as f:
    sales = list(csv.DictReader(f))
with open(OUT / "fact_returns.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["return_id", "return_date", "sale_id", "store_id",
                "product_id", "quantity_returned", "refund_amount", "reason"])
    rid = 1
    for s in sales:
        if rng.random() < 0.04:
            rd = date.fromisoformat(s["sale_date"]) + timedelta(days=rng.randint(1, 30))
            if rd <= END:
                w.writerow([rid, rd.isoformat(), s["sale_id"], s["store_id"],
                            s["product_id"], s["quantity"],
                            s["gross_amount"],
                            rng.choice(["defective", "wrong_size", "changed_mind",
                                        "not_as_described"])])
                rid += 1

print(f"fact_sales: {n_rows} rows; returns: {rid-1}; stores 15; products 200")
