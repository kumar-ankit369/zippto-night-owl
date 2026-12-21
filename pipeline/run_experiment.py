"""M4 — free-delivery experiment readout.
Reads the cleaned warehouse, runs randomisation checks, ITT effects with CIs,
novelty (weekly event study), robustness checks, power and a P&L what-if.
Writes answers/experiment_results.json and answers/experiment_*.csv.
"""
import json, os, re
import duckdb
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
from stats_helpers import mean_diff_ci, prop_diff_ci, smd, welch_p, chi2_p, mde_proportion, mde_mean

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
rng = np.random.default_rng(42)

con = duckdb.connect("data/processed/zippto.duckdb", read_only=True)
delivered = con.execute("SELECT * FROM delivered").fetchdf()
orders = con.execute("SELECT * FROM orders").fetchdf()
exp = con.execute("SELECT * FROM experiment").fetchdf()
customers = con.execute("SELECT * FROM customers").fetchdf()
stores = con.execute("SELECT * FROM stores").fetchdf()
con.close()

delivered["order_date"] = pd.to_datetime(delivered["order_date"])
orders["order_date"] = pd.to_datetime(orders["order_date"])
LAUNCH = pd.Timestamp("2026-09-28")
post = delivered[delivered.is_post_launch].copy()
pre = delivered[~delivered.is_post_launch].copy()

A = exp.copy()
A["treated"] = (A.experiment_group == "free_delivery").astype(int)
A = A.merge(customers, on="customer_id", how="left")
A["tenure_days"] = (LAUNCH - pd.to_datetime(A.signup_date)).dt.days
A["cust_city"] = A.city

# ------------------------------------------------------------------ SRM + balance
n_t, n_c = int(A.treated.sum()), int((1 - A.treated).sum())
srm_chi2 = (n_t - len(A) / 2) ** 2 / (len(A) / 2) + (n_c - len(A) / 2) ** 2 / (len(A) / 2)
srm_p = float(1 - stats.chi2.cdf(srm_chi2, 1))

pre_c = pre.groupby("customer_id").agg(pre_orders=("order_id", "size"), pre_aov=("gmv", "mean")).reset_index()
A = A.merge(pre_c, on="customer_id", how="left").fillna({"pre_orders": 0})
A["any_pre"] = (A.pre_orders > 0).astype(int)
balance = []
for col, label in [("pre_orders", "Pre-period orders per customer (8 wks)"), ("pre_aov", "Pre-period AOV (Rs)"),
                   ("any_pre", "Ordered at least once pre-launch"), ("tenure_days", "Tenure at launch (days)")]:
    x = A.loc[A.treated == 1, col].dropna(); y = A.loc[A.treated == 0, col].dropna()
    balance.append(dict(covariate=label, control_mean=float(y.mean()), treat_mean=float(x.mean()),
                        diff=float(x.mean() - y.mean()), smd=smd(x, y), p_value=welch_p(x, y)))
ct = pd.crosstab(A.cust_city, A.treated)
chi2c, pc, _, _ = stats.chi2_contingency(ct)
bal_df = pd.DataFrame(balance)
bal_df.to_csv("answers/experiment_balance.csv", index=False)

# ------------------------------------------------------------------ manipulation check
post = post.merge(A[["customer_id", "treated"]], on="customer_id", how="left")
manip = post.groupby(["experiment_group", "is_night"]).agg(orders=("order_id", "size"), zero_fee_share=("delivery_fee", lambda s: float((s == 0).mean())), mean_fee=("delivery_fee", "mean")).reset_index()

# ------------------------------------------------------------------ customer-level outcomes
post["night_flag"] = post.is_night.astype(int)
post["day_flag"] = (~post.is_night).astype(int)
post["night_gmv_v"] = np.where(post.is_night, post.gmv, 0.0)
post["night_cm_v"] = np.where(post.is_night, post.cm, 0.0)
post["day_cm_v"] = np.where(~post.is_night, post.cm, 0.0)
post["night_week_v"] = np.where(post.is_night, post.exp_week, np.nan)
n_agg = post.groupby("customer_id").agg(
    night_orders=("night_flag", "sum"), total_orders=("order_id", "size"), day_orders=("day_flag", "sum"),
    night_gmv=("night_gmv_v", "sum"), night_cm=("night_cm_v", "sum"), day_cm=("day_cm_v", "sum"), total_cm=("cm", "sum"),
    night_active_weeks=("night_week_v", "nunique")).reset_index()
CUST = A.merge(n_agg, on="customer_id", how="left").fillna(0)
CUST["any_night"] = (CUST.night_orders > 0).astype(int)
CUST["any_total"] = (CUST.total_orders > 0).astype(int)
T, K = CUST[CUST.treated == 1], CUST[CUST.treated == 0]

outcomes = {
    "night_trial_conversion": prop_diff_ci(int(T.any_night.sum()), len(T), int(K.any_night.sum()), len(K)),
    "night_orders_per_customer": mean_diff_ci(T.night_orders, K.night_orders),
    "any_order_conversion": prop_diff_ci(int(T.any_total.sum()), len(T), int(K.any_total.sum()), len(K)),
    "total_orders_per_customer": mean_diff_ci(T.total_orders, K.total_orders),
    "day_orders_per_customer": mean_diff_ci(T.day_orders, K.day_orders),
    "night_gmv_per_customer": mean_diff_ci(T.night_gmv, K.night_gmv),
    "night_cm_per_customer": mean_diff_ci(T.night_cm, K.night_cm),
    "day_cm_per_customer": mean_diff_ci(T.day_cm, K.day_cm),
    "total_cm_per_customer": mean_diff_ci(T.total_cm, K.total_cm),
}
# conditional frequency + weekly active weeks
tn = T[T.any_night == 1].night_orders; kn = K[K.any_night == 1].night_orders
outcomes["night_orders_per_night_active_customer"] = mean_diff_ci(tn, kn)
outcomes["night_active_weeks_per_customer"] = mean_diff_ci(T.night_active_weeks, K.night_active_weeks)
out_units = {"night_trial_conversion": "percentage points (rate)", "any_order_conversion": "percentage points (rate)"}
out_rows = []
labels = {
    "night_trial_conversion": "Night trial conversion (share with >=1 night order)",
    "night_orders_per_customer": "Night orders per assigned customer (ITT)",
    "night_orders_per_night_active_customer": "Night orders per night-active customer",
    "night_active_weeks_per_customer": "Weeks with a night order per customer",
    "any_order_conversion": "Any-order conversion (share ordering at all)",
    "total_orders_per_customer": "Total orders per assigned customer",
    "day_orders_per_customer": "Day orders per assigned customer (spillover)",
    "night_gmv_per_customer": "Night GMV per assigned customer (Rs)",
    "night_cm_per_customer": "Night contribution margin per assigned customer (Rs)",
    "day_cm_per_customer": "Day contribution margin per assigned customer (Rs)",
    "total_cm_per_customer": "Total contribution margin per assigned customer (Rs)",
}
for k, v in outcomes.items():
    row = dict(metric=k, label=labels[k], **v)
    row.setdefault("mean_treat", row.get("rate_treat")); row.setdefault("mean_control", row.get("rate_control"))
    out_rows.append(row)
pd.DataFrame(out_rows).to_csv("answers/experiment_outcomes.csv", index=False)

# adjusted (regression) + CUPED
theta = float(np.cov(CUST.night_orders, CUST.pre_orders)[0, 1] / CUST.pre_orders.var())
CUST["cuped_night_orders"] = CUST.night_orders - theta * (CUST.pre_orders - CUST.pre_orders.mean())
cuped = mean_diff_ci(CUST.loc[CUST.treated == 1, "cuped_night_orders"], CUST.loc[CUST.treated == 0, "cuped_night_orders"])
adj = {}
for outcome in ["any_night", "night_orders", "night_cm", "total_cm", "day_orders"]:
    m = smf.ols(f"{outcome} ~ treated + pre_orders + tenure_days + C(cust_city)", data=CUST).fit(cov_type="HC1")
    adj[outcome] = dict(coef=float(m.params["treated"]), se=float(m.bse["treated"]), p=float(m.pvalues["treated"]),
                        ci_low=float(m.conf_int().loc["treated", 0]), ci_high=float(m.conf_int().loc["treated", 1]))

# ------------------------------------------------------------------ order-level (AOV, CM/order)
n = post[post.is_night].copy()
n["treated"] = (n.experiment_group == "free_delivery").astype(int)
order_level = {}
for col in ["gmv", "net_gmv", "discount", "delivery_fee", "net_revenue", "cm_before_store", "cm", "rider_cost", "store_cost"]:
    m = smf.ols(f"{col} ~ treated", data=n).fit(cov_type="cluster", cov_kwds={"groups": n.customer_id})
    order_level[col] = dict(control_mean=float(n.loc[n.treated == 0, col].mean()), treat_mean=float(n.loc[n.treated == 1, col].mean()),
                            diff=float(m.params["treated"]), se=float(m.bse["treated"]), p=float(m.pvalues["treated"]),
                            ci_low=float(m.conf_int().loc["treated", 0]), ci_high=float(m.conf_int().loc["treated", 1]))
order_level["refund_rate"] = prop_diff_ci(int(n.loc[n.treated == 1, "is_refunded"].sum()), int(n.treated.sum()),
                                           int(n.loc[n.treated == 0, "is_refunded"].sum()), int((1 - n.treated).sum()))
order_level["night_orders"] = dict(control=int((1 - n.treated).sum()), treat=int(n.treated.sum()))

# heterogeneity by city
het = []
for city in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]:
    s = CUST[CUST.city == city]
    r = mean_diff_ci(s.loc[s.treated == 1, "night_orders"], s.loc[s.treated == 0, "night_orders"])
    het.append(dict(city=city, **r))
pd.DataFrame(het).to_csv("answers/experiment_city_heterogeneity.csv", index=False)

# ------------------------------------------------------------------ novelty: weekly
assigned_t = set(A.loc[A.treated == 1, "customer_id"]); assigned_c = set(A.loc[A.treated == 0, "customer_id"])
weekly = []
for w in range(1, 9):
    pw = post[post.exp_week == w]
    row = {"exp_week": w, "week_start": str((LAUNCH + pd.Timedelta(days=7 * (w - 1))).date())}
    for arm, ids, grp in [("t", assigned_t, "free_delivery"), ("c", assigned_c, "control")]:
        x = pw[(pw.experiment_group == grp) & pw.is_night]
        row[f"night_orders_{arm}"] = int(len(x))
        row[f"night_active_{arm}"] = int(x.customer_id.nunique())
        row[f"conv_{arm}"] = x.customer_id.nunique() / len(ids)
        row[f"orders_per_customer_{arm}"] = len(x) / len(ids)
        row[f"cm_per_customer_{arm}"] = x.cm.sum() / len(ids)
        row[f"aov_{arm}"] = float(x.gmv.mean()) if len(x) else np.nan
    weekly.append(row)
W = pd.DataFrame(weekly)
conv_ci = [prop_diff_ci(int(r.night_active_t), n_t, int(r.night_active_c), n_c) for r in W.itertuples()]
ord_ci = [mean_diff_ci(np.zeros(1), np.zeros(1)) for _ in range(0)]  # placeholder
# per-customer weekly orders: SE via Poisson-ish variance from binary/multiplicity
w_se = []
for w in range(1, 9):
    x1 = post[(post.exp_week == w) & post.is_night & (post.experiment_group == "free_delivery")].groupby("customer_id").size().reindex(list(assigned_t), fill_value=0)
    x0 = post[(post.exp_week == w) & post.is_night & (post.experiment_group == "control")].groupby("customer_id").size().reindex(list(assigned_c), fill_value=0)
    w_se.append(mean_diff_ci(x1.values, x0.values))
W["conv_diff_pp"] = [100 * c["diff"] for c in conv_ci]
W["conv_ci_low_pp"] = [100 * c["ci_low"] for c in conv_ci]
W["conv_ci_high_pp"] = [100 * c["ci_high"] for c in conv_ci]
W["conv_p"] = [c["p_value"] for c in conv_ci]
W["orders_per_customer_diff"] = [c["diff"] for c in w_se]
W["orders_ci_low"] = [c["ci_low"] for c in w_se]
W["orders_ci_high"] = [c["ci_high"] for c in w_se]
W["orders_p"] = [c["p_value"] for c in w_se]
W["night_orders_lift_pct"] = 100 * (W["night_orders_t"] / W["night_orders_c"] - 1)
W.to_csv("answers/experiment_weekly.csv", index=False)

# event-study regression on the FULL customer x week panel (zeros included), cluster by customer
panel = post.groupby(["customer_id", "exp_week"]).agg(night_orders=("is_night", "sum")).reset_index()
full_idx = pd.MultiIndex.from_product([A.customer_id.values, range(1, 9)], names=["customer_id", "exp_week"])
cw = panel.set_index(["customer_id", "exp_week"]).reindex(full_idx, fill_value=0).reset_index()
cw = cw.merge(A[["customer_id", "treated", "pre_orders"]], on="customer_id", how="left")
es = smf.ols("night_orders ~ C(exp_week) + treated:C(exp_week)", data=cw).fit(cov_type="cluster", cov_kwds={"groups": cw.customer_id})
es_rows = []
tk = []
for k in es.params.index:
    if not k.startswith("treated"):
        continue
    m = re.search(r"\[(\d+)\]$", k)
    if m:
        tk.append((int(m.group(1)), k))
tk.sort()
es_rows = [dict(exp_week=w, coef=float(es.params[k]), se=float(es.bse[k]), p=float(es.pvalues[k]),
                ci_low=float(es.conf_int().loc[k, 0]), ci_high=float(es.conf_int().loc[k, 1])) for w, k in tk]
es_keys = [k for _, k in tk]
tr = smf.ols("night_orders ~ C(exp_week) + treated + treated:exp_week", data=cw).fit(cov_type="cluster", cov_kwds={"groups": cw.customer_id})
trend = dict(coef=float(tr.params["treated:exp_week"]), se=float(tr.bse["treated:exp_week"]), p=float(tr.pvalues["treated:exp_week"]),
             ci_low=float(tr.conf_int().loc["treated:exp_week", 0]), ci_high=float(tr.conf_int().loc["treated:exp_week", 1]))
w1_w2 = (W.loc[0, "orders_per_customer_diff"] + W.loc[1, "orders_per_customer_diff"]) / 2
w7_w8 = (W.loc[6, "orders_per_customer_diff"] + W.loc[7, "orders_per_customer_diff"]) / 2
# joint test W1..W6 == 0
R = np.zeros((6, len(es.params)))
for i in range(6):
    R[i, list(es.params.index).index(es_keys[i])] = 1
joint_p = float(es.wald_test(R, scalar=True).pvalue)

# ------------------------------------------------------------------ robustness checks
rob = {}
# 1) raw, uncleaned data: naive night (raw hour 0-3, no dedupe, refund rows kept)
raw = pd.read_csv("data/orders.csv")
raw["ts"] = pd.to_datetime(raw.created_at.str.replace("Z", "", regex=False), format="mixed")
raw["up"] = raw.created_at.str.endswith("Z")
raw["night_naive"] = raw.ts.dt.hour.isin([0, 1, 2, 3])
rn = raw[~raw.is_test & (raw.status == "DELIVERED") & raw.night_naive].merge(exp, on="customer_id", how="left")
rc = rn.groupby("experiment_group").agg(orders=("order_id", "size"), cust=("customer_id", "nunique"))
rob["raw_uncleaned_night_orders_per_customer"] = dict(
    control=float(rc.loc["control", "orders"] / n_c), treat=float(rc.loc["free_delivery", "orders"] / n_t),
    lift_pct=float(100 * ((rc.loc["free_delivery", "orders"] / n_t) / (rc.loc["control", "orders"] / n_c) - 1)))
# 2) pre-active customers only (ordered at least once pre-launch)
pa = CUST[CUST.pre_orders > 0]
rob["pre_active_customers"] = mean_diff_ci(pa.loc[pa.treated == 1, "night_orders"], pa.loc[pa.treated == 0, "night_orders"])
# 3) AOV winsorised at 1/99 pct
lo, hi = n.gmv.quantile([0.01, 0.99])
n["gmv_w"] = n.gmv.clip(lo, hi)
mw = smf.ols("gmv_w ~ treated", data=n).fit(cov_type="cluster", cov_kwds={"groups": n.customer_id})
rob["aov_winsorised"] = dict(diff=float(mw.params["treated"]), se=float(mw.bse["treated"]), p=float(mw.pvalues["treated"]),
                             ci_low=float(mw.conf_int().loc["treated", 0]), ci_high=float(mw.conf_int().loc["treated", 1]))
# 4) permutation test on primary outcome (night orders / customer)
obs = T.night_orders.mean() - K.night_orders.mean()
vals = CUST.night_orders.values; lab = CUST.treated.values; n_t_ = lab.sum(); n_ = len(lab)
perm = np.empty(2000)
for i in range(2000):
    idx = rng.permutation(n_)
    perm[i] = vals[idx[:n_t_]].mean() - vals[idx[n_t_:]].mean()
rob["permutation_test"] = dict(observed_diff=float(obs), p_value=float((np.abs(perm) >= abs(obs)).mean()), n_permutations=2000)
# 5) MDE
p_base = float(K.any_night.mean())
rob["power"] = dict(conversion_baseline=float(p_base), n_per_arm=int(n_c), mde_conversion_pp=100 * mde_proportion(p_base, n_c),
                    sd_night_orders=float(CUST.night_orders.std()), mde_night_orders_per_customer=mde_mean(float(CUST.night_orders.std()), n_c))

# ------------------------------------------------------------------ P&L scenarios (8 weeks, 56 nights)
def store_cost_for(df_orders, keep_cities):
    """Rs 2,300 per night-enabled store-night, spread over that store-night's delivered night orders."""
    x = df_orders[df_orders.is_night & df_orders.city.isin(keep_cities)].copy()
    sn = x.groupby(["store_id", "order_date"]).order_id.transform("size")
    x["sc"] = 2300.0 / sn
    return x

def pnl(x, fee_control_all=False):
    fee = x.delivery_fee + np.where(fee_control_all & (x.experiment_group == "free_delivery"), 25.0, 0.0)
    net_rev = 0.22 * (x.net_gmv - x.discount) + fee
    n_nights = (x.store_id.str.cat(x.order_date.astype(str))).nunique() if len(x) else 0
    store_cost = n_nights * 2300.0
    cm = net_rev.sum() - x.rider_cost.sum() - x.packaging_cost.sum() - store_cost
    return dict(orders=int(len(x)), gmv=float(x.gmv.sum()), net_revenue=float(net_rev.sum()), rider=float(x.rider_cost.sum()),
                packaging=float(x.packaging_cost.sum()), store_cost=float(store_cost), cm=float(cm), cm_per_order=float(cm / len(x)) if len(x) else 0.0)

scen = []
scen.append(dict(scenario="A. Status quo (free delivery for half, all 4 cities)", **pnl(n, False)))
scen.append(dict(scenario="B. Charge Rs 25 night fee to everyone (all 4 cities)", **pnl(n, True)))
scen.append(dict(scenario="C. Charge Rs 25 fee + exit Gurugram & Hyderabad at night", **pnl(n[n.city.isin(["Bengaluru", "Mumbai"])], True)))
scen.append(dict(scenario="D. Gurugram & Hyderabad night P&L (status quo subset)", **pnl(n[n.city.isin(["Gurugram", "Hyderabad"])], False)))
scen.append(dict(scenario="E. Bengaluru & Mumbai night P&L at Rs 25 fee", **pnl(n[n.city.isin(["Bengaluru", "Mumbai"])], True)))
S = pd.DataFrame(scen)
S.to_csv("answers/experiment_scenarios.csv", index=False)

res = dict(
    srm=dict(n_control=n_c, n_treat=n_t, chi2=float(srm_chi2), p_value=srm_p),
    balance=balance, city_balance=dict(chi2=float(chi2c), p_value=float(pc), table=ct.to_dict()),
    manipulation_check=manip.to_dict(orient="records"),
    outcomes=outcomes, adjusted=adj, cuped=dict(theta=theta, **cuped), order_level=order_level,
    heterogeneity=het, weekly=W.to_dict(orient="records"), event_study=es_rows, trend=trend,
    w1_w2_avg=float(w1_w2), w7_w8_avg=float(w7_w8), joint_w1_w6_p=joint_p,
    robustness=rob, scenarios=scen, mde_conv_pp=100 * mde_proportion(p_base, n_c),
)
json.dump(res, open("answers/experiment_results.json", "w"), indent=2, default=float)

print("SRM: n_treat=%d n_ctrl=%d chi2=%.3f p=%.3f" % (n_t, n_c, srm_chi2, srm_p))
print("\n--- BALANCE ---"); print(pd.DataFrame(balance).round(3).to_string(index=False))
print("\n--- OUTCOMES ---"); print(pd.DataFrame(out_rows)[["label", "mean_treat", "mean_control", "diff", "ci_low", "ci_high", "p_value", "rel_lift_pct"]].round(4).to_string(index=False))
print("\n--- ADJUSTED ---"); print(pd.DataFrame(adj).T.round(4))
print("\n--- ORDER LEVEL ---"); print(pd.DataFrame({k: v for k, v in order_level.items() if isinstance(v, dict)}).T[["control_mean", "treat_mean", "diff", "ci_low", "ci_high", "p"]].round(2))
print("\n--- WEEKLY ---"); print(W[["exp_week", "night_orders_c", "night_orders_t", "night_orders_lift_pct", "orders_per_customer_diff", "orders_ci_low", "orders_ci_high", "conv_diff_pp", "conv_ci_low_pp", "conv_ci_high_pp", "cm_per_customer_c", "cm_per_customer_t"]].round(4).to_string(index=False))
print("\nTREND", trend, "joint p", joint_p, "W1-W2", w1_w2, "W7-W8", w7_w8)
print("\n--- ROBUSTNESS ---"); print(json.dumps(rob, indent=1, default=float))
print("\n--- SCENARIOS ---"); print(S.round(0).to_string(index=False))
print("\n--- HETEROGENEITY ---"); print(pd.DataFrame(het).round(4).to_string(index=False))
