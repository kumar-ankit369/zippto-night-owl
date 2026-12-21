"""Build the self-contained static dashboard data bundle (docs/data/orders_bundle.js).

Everything in the static dashboard is computed in the browser from order-level
typed arrays; the bundle is ~7 MB of base64-encoded little-endian arrays plus
curated results (answers, experiment, forecast, DQ log) for the narrative panels.
"""
import base64
import json
import os

import duckdb
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
os.makedirs("docs/data", exist_ok=True)

LAUNCH = pd.Timestamp("2026-09-28")
con = duckdb.connect("data/processed/zippto.duckdb", read_only=True)

delivered = con.execute("SELECT * FROM delivered WHERE is_post_launch").fetchdf()
cancelled = con.execute("""
    SELECT order_id, customer_id, store_id, city, ts_ist, status, gmv, discount, delivery_fee, promo_code,
           promised_minutes, delivered_minutes, order_date, hour_ist, is_night, exp_week, experiment_group,
           night_enabled, refund_amt, net_gmv
    FROM orders WHERE is_post_launch AND status = 'CANCELLED'
""").fetchdf()
stores = con.execute("SELECT store_id, city, night_enabled FROM stores ORDER BY city, store_id").fetchdf()
customers = con.execute("SELECT customer_id, city, signup_date FROM customers ORDER BY customer_id").fetchdf()
experiment = con.execute("SELECT customer_id, experiment_group FROM experiment").fetchdf()
pre = con.execute("""
    SELECT customer_id, COUNT(*) AS pre_orders, SUM(CASE WHEN is_night THEN 0 ELSE 1 END) AS pre_day
    FROM delivered WHERE NOT is_post_launch GROUP BY 1
""").fetchdf()
con.close()

CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
BANDS = ["Night 00-04", "Morning 06-12", "Afternoon 12-16", "Evening 16-20", "Late 20-24", "Closed 04-06"]


def band_idx(h):
    h = np.asarray(h)
    return np.select([h <= 3, h <= 5, h <= 11, h <= 15, h <= 19, h >= 20], [0, 5, 1, 2, 3, 4], default=5).astype(np.uint8)


# ---- order frame: delivered + cancelled, post-launch
d = delivered.copy()
d["status_flag"] = 1
c = cancelled.copy()
c["status_flag"] = 0
c["is_night"] = c["hour_ist"].isin([0, 1, 2, 3])
for col in ["hour_ist", "exp_week", "experiment_group", "refund_amt", "delivered_minutes", "promised_minutes"]:
    if col not in c:
        c[col] = np.nan
o = pd.concat([d, c], ignore_index=True)
o["ts_ist"] = pd.to_datetime(o["ts_ist"])
o["order_date"] = pd.to_datetime(o["order_date"])
o["day_idx"] = (o["order_date"] - LAUNCH).dt.days.clip(0, 55).astype(int)
o["week_idx"] = o["exp_week"].clip(1, 8).fillna(1).astype(int)
o["hour"] = o["hour_ist"].astype(int)
o["status_flag"] = o["status_flag"].astype(int)
cities = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
store_ids = sorted(stores.store_id.tolist())
store_index = {s: i for i, s in enumerate(store_ids)}
cust_ids = customers.customer_id.tolist()
cust_index = {c_: i for i, c_ in enumerate(cust_ids)}
city_index = {c_: i for i, c_ in enumerate(cities)}

o["cust"] = o["customer_id"].map(cust_index).astype("uint16")
o["store"] = o["store_id"].map(store_index).astype("uint8")
o["city"] = o["city"].map(city_index).astype("uint8")
o["grp"] = (o["experiment_group"] == "free_delivery").fillna(False).astype("uint8")
o["band"] = band_idx(o["hour"].values)
o["gmv"] = o["gmv"].astype("float32")
o["discount"] = o["discount"].astype("float32")
o["refund"] = o["refund_amt"].fillna(0).astype("float32")
o["fee"] = o["delivery_fee"].fillna(0).astype("uint8")
o["rider"] = np.where(o["hour"] <= 3, 58, np.where((o["hour"] >= 4) & (o["hour"] <= 5), 42, np.where(o["hour"] >= 22, 42, 34))).astype("uint8")
o["del_min"] = o["delivered_minutes"].fillna(255).astype("float32")
o["prom"] = o["promised_minutes"].fillna(0).astype("uint8")
promo_map = {"NONE": 0, "NIGHT15": 1, "SAVE15": 2}
o["promo"] = o["promo_code"].fillna("NONE").map(promo_map).fillna(0).astype("uint8")
o = o.sort_values(["ts_ist", "order_id"]).reset_index(drop=True)
N = len(o)

# ---- customer-level arrays
cu = customers.copy()
cu["cust"] = np.arange(len(cu))
cu["city_i"] = cu["city"].map(city_index).fillna(0).astype("uint8")
cu = cu.merge(experiment, on="customer_id", how="left")
cu["grp"] = (cu["experiment_group"] == "free_delivery").astype("uint8")
cu = cu.merge(pre, on="customer_id", how="left").fillna({"pre_orders": 0, "pre_day": 0})
cu = cu.sort_values("cust")


def b64(arr, dtype):
    a = np.ascontiguousarray(np.asarray(arr).astype(dtype))
    return base64.b64encode(a.tobytes()).decode("ascii")


def arr_info(name, values, dtype):
    return dict(name=name, dtype=dtype, b64=b64(values, dtype))


orders_bundle = {
    "n": int(N),
    "cust": arr_info("cust", o["cust"].values, "<u2"),
    "store": arr_info("store", o["store"].values, "u1"),
    "city": arr_info("city", o["city"].values, "u1"),
    "week": arr_info("week", o["week_idx"].values, "u1"),
    "day": arr_info("day", o["day_idx"].values, "u1"),
    "hour": arr_info("hour", o["hour"].values, "u1"),
    "status": arr_info("status", o["status_flag"].values, "u1"),
    "grp": arr_info("grp", o["grp"].values, "u1"),
    "band": arr_info("band", o["band"].values, "u1"),
    "gmv": arr_info("gmv", o["gmv"].values, "<f4"),
    "discount": arr_info("discount", o["discount"].values, "<f4"),
    "refund": arr_info("refund", o["refund"].values, "<f4"),
    "fee": arr_info("fee", o["fee"].values, "u1"),
    "rider": arr_info("rider", o["rider"].values, "u1"),
    "delMin": arr_info("delMin", o["del_min"].values, "<f4"),
    "prom": arr_info("prom", o["prom"].values, "u1"),
    "promo": arr_info("promo", o["promo"].values, "u1"),
}
customers_bundle = {
    "n": int(len(cu)),
    "grp": arr_info("grp", cu["grp"].values, "u1"),
    "city": arr_info("city", cu["city_i"].values, "u1"),
    "preOrders": arr_info("preOrders", cu["pre_orders"].values, "<u2"),
    "preDay": arr_info("preDay", cu["pre_day"].values, "<u2"),
}

results = json.load(open("answers/results.json"))
exp = json.load(open("answers/experiment_results.json"))
dq = json.load(open("answers/dq_audit.json"))

meta = {
    "title": "Zippto Night Owl",
    "subtitle": "Are late-night orders making or losing money? 56 nights since launch (28 Sep - 22 Nov 2026)",
    "launch": "2026-09-28",
    "lastNight": "2026-11-22",
    "cities": cities,
    "bands": BANDS,
    "band_ranges": [[0, 3], [6, 11], [12, 15], [16, 19], [20, 23], [4, 5]],
    "stores": stores.to_dict(orient="records"),
    "store_ids": store_ids,
    "week_labels": [f"W{w} ({(LAUNCH + pd.Timedelta(days=7*(w-1))).strftime('%d %b')}-{(LAUNCH + pd.Timedelta(days=7*w-1)).strftime('%d %b')})" for w in range(1, 9)],
    "constants": {"GM": 0.22, "PKG": 7.0, "STORE": 2300.0, "NIGHT_FEE": 25.0, "DAY_FEE": 15.0},
    "dq": dq,
    "cleaning": results["cleaning"],
    "answers": results["answers"],
    "pnl": results["pnl"],
    "experiment": exp,
    "halo": results["halo"],
    "forecast": results["forecast"],
    "forecast_weekly": results["forecast_weekly"],
    "forecast_daily": pd.read_csv("answers/forecast_daily.csv").to_dict(orient="records"),
    "weekly_meta": results["weekly"],
    "refund_stats": results["refund_stats"],
    "sql_headlines": {
        "q5_breakeven": results["sql"]["Q5"],
        "q5b_stores": results["sql"]["Q5b"],
        "q7b_lateness": results["sql"]["Q7b"],
        "q9b_return": results["sql"]["Q9b"],
    },
}
bundle = {"meta": meta, "stores": stores.to_dict(orient="records"), "orders": orders_bundle, "customers": customers_bundle}
out = "docs/data/orders_bundle.js"
with open(out, "w", encoding="utf-8") as f:
    f.write("window.ZIPPTO_DATA = ")
    json.dump(bundle, f, separators=(",", ":"), default=float)
    f.write(";\n")
print("wrote", out, f"{os.path.getsize(out)/1e6:.2f} MB; orders={N:,} delivered={int((o.status_flag==1).sum()):,} cancelled={int((o.status_flag==0).sum()):,}")
print("stores:", stores.to_dict(orient="records"))
print("customers with pre orders:", int((cu.pre_orders > 0).sum()))
