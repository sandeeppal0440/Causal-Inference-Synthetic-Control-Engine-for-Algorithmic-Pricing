"""
Day 1 dataset generator - regional transaction ingestion for the algorithmic-pricing causal project.

Creates (in OUT dir):
  transactions.csv            one row per order line (INR + USD), ~1-3% realistically messy
  competitor_prices.csv       weekly competitor prices per region/product (INR + USD), a few gaps/defects
  market_master.csv           region reference table (state, tier, aliases ...)
  product_master.csv          product reference table
  fx_rates.csv                daily INR per USD (simulated path anchored to the real trend)
  treatment_config.csv        (Day 3) treated regions + launch date + neighbours
  ground_truth_validation_only.csv   expected counterfactual revenue (NEVER a feature)
  data_quality_issues_key.csv  exactly which rows were corrupted and what the pipeline should do

Everything is SIMULATED (not real company data), but built from realistic mechanics:
weekend/festival demand, regional festivals, monsoon dip, competitor-linked pricing (confounding),
product elasticities, UPI/COD payments, repeat customers, a rolling INR depreciation path,
and a dynamic-pricing launch in 5 regions on 2026-04-01 with a KNOWN effect.
"""
import sys, os
import numpy as np, pandas as pd

OUT = sys.argv[1] if len(sys.argv) > 1 else "day1_dataset"
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(2026)

START, END, LAUNCH = pd.Timestamp("2024-10-01"), pd.Timestamp("2026-09-30"), pd.Timestamp("2026-04-01")
days = pd.date_range(START, END, freq="D")
T = len(days); d = np.arange(T); t0 = (LAUNCH - START).days
wk = d // 7; W = wk.max() + 1


def ar1(n, phi, sd):
    x = np.zeros(n)
    for k in range(1, n):
        x[k] = phi * x[k - 1] + rng.normal(0, sd)
    return x


# ------------------------------------------------------------------ master data
MK = [  # region, state, zone, tier, approx market population (lakh), price level, aliases
    ("Mangaluru", "Karnataka", "coastal", 2, 7.0, 1.02, ["Mangalore"]),
    ("Udupi", "Karnataka", "coastal", 3, 3.0, 0.98, []),
    ("Karwar", "Karnataka", "coastal", 3, 1.6, 0.96, []),
    ("Shivamogga", "Karnataka", "inland", 3, 3.5, 0.96, ["Shimoga"]),
    ("Hubballi", "Karnataka", "inland", 2, 10.0, 0.99, ["Hubli", "Hubli-Dharwad"]),
    ("Belagavi", "Karnataka", "inland", 2, 6.5, 0.98, ["Belgaum"]),
    ("Mysuru", "Karnataka", "inland", 2, 9.0, 1.00, ["Mysore"]),
    ("Bengaluru", "Karnataka", "metro", 1, 130.0, 1.08, ["Bangalore", "Bengaluru Urban"]),
    ("Davanagere", "Karnataka", "inland", 3, 4.5, 0.96, ["Davangere"]),
    ("Ballari", "Karnataka", "inland", 3, 4.1, 0.95, ["Bellary"]),
    ("Kalaburagi", "Karnataka", "inland", 3, 5.4, 0.95, ["Gulbarga"]),
    ("Tumakuru", "Karnataka", "inland", 3, 3.0, 0.96, ["Tumkur"]),
    ("Kochi", "Kerala", "coastal", 2, 21.0, 1.04, ["Cochin", "Ernakulam"]),
    ("Kozhikode", "Kerala", "coastal", 2, 10.0, 1.01, ["Calicut"]),
    ("Kannur", "Kerala", "coastal", 3, 6.0, 0.99, ["Cannanore"]),
    ("Thrissur", "Kerala", "coastal", 2, 9.0, 1.00, ["Trichur"]),
    ("Thiruvananthapuram", "Kerala", "coastal", 2, 17.0, 1.02, ["Trivandrum"]),
    ("Panaji", "Goa", "coastal", 3, 1.2, 1.04, ["Panjim"]),
    ("Coimbatore", "Tamil Nadu", "inland", 2, 22.0, 1.01, ["Kovai"]),
    ("Madurai", "Tamil Nadu", "inland", 2, 15.0, 0.98, []),
    ("Hyderabad", "Telangana", "metro", 1, 100.0, 1.06, []),
    ("Visakhapatnam", "Andhra Pradesh", "coastal", 2, 20.0, 1.00, ["Vizag", "Vishakhapatnam"]),
    ("Vijayawada", "Andhra Pradesh", "inland", 2, 14.0, 0.98, ["Bezawada"]),
    ("Pune", "Maharashtra", "metro", 1, 70.0, 1.07, ["Poona"]),
]
TREATED = ["Mangaluru", "Bengaluru", "Kochi", "Coimbatore", "Visakhapatnam"]
NEIGHBOURS = ["Udupi", "Tumakuru", "Thrissur", "Madurai"]       # next to a treated region (spillover)
M = len(MK)
region = [m[0] for m in MK]; state = np.array([m[1] for m in MK]); zone = np.array([m[2] for m in MK])
tier = np.array([m[3] for m in MK]); level = np.array([m[5] for m in MK])
treated = np.isin(region, TREATED).astype(float); neigh = np.isin(region, NEIGHBOURS).astype(float)

inc_z = rng.normal(0, .5, M) + np.select([tier == 1, tier == 2], [0.8, 0.0], -0.6)
urban = np.clip(np.select([tier == 1, tier == 2], [85, 65], 50) + rng.normal(0, 6, M), 25, 98).round(1)
comp_dens = np.clip(0.55 + 0.12 * inc_z + rng.normal(0, .07, M) + 0.05 * (tier == 1), 0.2, 0.95).round(3)
scale = np.select([tier == 1, tier == 2], [72.0, 34.0], 17.0) * rng.lognormal(0, .10, M)   # tx / day

pd.DataFrame({"region": region, "state": state, "zone": zone, "tier": tier,
              "approx_market_population_lakh": [m[4] for m in MK], "income_index": inc_z.round(3),
              "urbanization_pct": urban, "competitor_density": comp_dens,
              "aliases": ["|".join(m[6]) for m in MK]}).to_csv(f"{OUT}/market_master.csv", index=False)

PR = [  # id, name, category, base price INR, extra-qty mean, elasticity, demand share, festival sensitivity
    ("P001", "Basmati Rice 5kg", "Grocery", 520, 0.25, -0.75, .19, .25),
    ("P002", "Sunflower Oil 1L", "Grocery", 165, 0.50, -0.80, .19, .25),
    ("P003", "Tea Powder 500g", "Grocery", 260, 0.40, -0.70, .14, .25),
    ("P004", "Detergent Powder 1kg", "Home Care", 210, 0.40, -0.90, .12, .30),
    ("P005", "Mobile Charger 20W", "Electronics", 499, 0.05, -1.70, .09, .50),
    ("P006", "Bluetooth Earphones", "Electronics", 1299, 0.05, -1.90, .07, .50),
    ("P007", "Cotton T-Shirt", "Apparel", 449, 0.35, -1.40, .15, .60),
    ("P008", "Mixer Grinder 500W", "Appliances", 3199, 0.02, -1.30, .05, .45),
]
P = len(PR)
pid = [p[0] for p in PR]; pname = [p[1] for p in PR]; base_p = np.array([p[3] for p in PR], float)
q_p = np.array([p[4] for p in PR]); e_p = np.array([p[5] for p in PR]); share = np.array([p[6] for p in PR])
sens = np.array([p[7] for p in PR])
pd.DataFrame({"product_id": pid, "product": pname, "category": [p[2] for p in PR],
              "reference_price_inr": base_p}).to_csv(f"{OUT}/product_master.csv", index=False)

# ------------------------------------------------------------------ fx (simulated path, anchored to real trend)
anchors = [("2024-10-01", 84.05), ("2025-01-01", 85.60), ("2025-07-22", 86.30),
           ("2026-01-01", 90.20), ("2026-07-22", 96.50), ("2026-09-30", 96.40)]
ax = [(pd.Timestamp(a) - START).days for a, _ in anchors]
fx = np.round(np.interp(d, ax, [v for _, v in anchors]) + ar1(T, .9, .06), 4)
pd.DataFrame({"date": days.strftime("%Y-%m-%d"), "inr_per_usd": fx}).to_csv(f"{OUT}/fx_rates.csv", index=False)

# ------------------------------------------------------------------ demand drivers
macro = ar1(T, .97, .012)
fg = {z: ar1(T, .98, .012) for z in ("metro", "coastal", "inland")}
load = rng.normal(1, .25, M); fe = rng.normal(0, .12, M)
weekend = np.asarray(days.dayofweek >= 5).astype(float)
monsoon = np.asarray(days.month.isin([6, 7, 8, 9])).astype(float)
coastal = (zone == "coastal").astype(float)
L0 = (np.log(scale)[:, None] + fe[:, None] + 0.0004 * d[None, :]
      + load[:, None] * np.stack([fg[z] for z in zone]) + 0.6 * macro[None, :]
      + 0.17 * weekend[None, :] - 0.07 * coastal[:, None] * monsoon[None, :])

FEST = [  # date, states (None = all), peak   (approximate festival dates)
    ("2024-10-12", None, .5), ("2024-10-31", None, .9), ("2024-12-25", None, .35),
    ("2025-01-14", ["Karnataka", "Andhra Pradesh", "Telangana", "Tamil Nadu"], .6),
    ("2025-03-30", ["Karnataka", "Andhra Pradesh", "Telangana"], .6), ("2025-03-31", None, .3),
    ("2025-08-27", ["Maharashtra", "Karnataka", "Goa", "Andhra Pradesh", "Telangana"], .6),
    ("2025-09-05", ["Kerala"], 1.0), ("2025-10-02", None, .5), ("2025-10-20", None, .9),
    ("2025-12-25", None, .35), ("2026-01-14", ["Karnataka", "Andhra Pradesh", "Telangana", "Tamil Nadu"], .6),
    ("2026-03-19", ["Karnataka", "Andhra Pradesh", "Telangana"], .6), ("2026-03-21", None, .3),
    ("2026-08-26", ["Kerala"], 1.0), ("2026-09-14", ["Maharashtra", "Karnataka", "Goa", "Andhra Pradesh", "Telangana"], .6)]
fest = np.zeros((M, T))
for dt, sts, pk in FEST:
    dn = (pd.Timestamp(dt) - START).days
    bump = pk * np.exp(-0.5 * ((d - dn) / 3.0) ** 2)
    rows = np.ones(M, bool) if sts is None else np.isin(state, sts)
    fest[rows] += bump
fest = np.clip(fest, 0, 1); fest_flag = fest > 0.3

# ------------------------------------------------------------------ competitor index and prices
comp_cf = np.exp(0.45 * macro[None, :] + np.array([ar1(T, .95, .008) for _ in range(M)]) + 0.0003 * d[None, :])
infl = np.exp(0.045 * d / 365)
ref = base_p[None, :, None] * level[:, None, None] * infl[None, None, :]            # [M,P,T]


def week_mean(x):
    out = np.zeros((x.shape[0], W))
    for w in range(W):
        out[:, w] = x[:, wk == w].mean(1)
    return out


def prev_week_daily(x):                                    # prices follow LAST week's competitor level
    w = week_mean(x); prev = np.concatenate([np.ones((M, 1)), w[:, :-1]], axis=1)
    return prev, prev[:, wk]


prev_cf_w, prev_cf_d = prev_week_daily(comp_cf)
list_cf = np.rint(ref * (1 + 0.25 * (prev_cf_d[:, None, :] - 1)))

# ------------------------------------------------------------------ treatment (known, built-in effect)
e_mp = np.clip(e_p[None, :] * (1 - 0.10 * inc_z[:, None]), -2.3, -0.5)
gap_w = prev_cf_w - 1
u_w = np.clip(0.2 * (1.1 - np.abs(e_mp))[:, :, None] + 0.5 * gap_w[:, None, :]
              + rng.normal(0, .01, (M, P, W)), -0.12, 0.15)
ramp = np.clip((d - t0 + 1) / 14, 0, 1)
u_d = u_w[:, :, wk] * ramp[None, None, :] * treated[:, None, None]
ubar = u_d.mean(1); ubar_l = np.zeros_like(ubar); ubar_l[:, 14:] = ubar[:, :-14]
comp_obs = comp_cf * (1 + 0.3 * ubar_l)                    # competitors react after ~2 weeks
_, prev_obs_d = prev_week_daily(comp_obs)
list_obs = np.rint(ref * (1 + 0.25 * (prev_obs_d[:, None, :] - 1)) * (1 + u_d))
conv = treated[:, None] * ramp[None, :] * (0.015 + 0.04 * comp_dens)[:, None]
spill = np.exp(-0.02 * neigh[:, None] * ramp[None, :])

lam_base = np.exp(L0)[:, None, :] * share[None, :, None] * (1 + sens[None, :, None] * fest[:, None, :])
lam_cf = lam_base * (list_cf / ref) ** e_mp[:, :, None] * comp_cf[:, None, :] ** 0.35
lam_obs = (lam_base * (list_obs / ref) ** e_mp[:, :, None] * comp_obs[:, None, :] ** 0.35
           * (1 + conv)[:, None, :] * spill[:, None, :])

DISC = np.array([0, 5, 10, 15, 20, 25])
PN = np.array([.55, .20, .15, .07, .025, .005]); PF = np.array([.35, .20, .20, .15, .08, .02])
ed_n, ed_f = 1 - (DISC * PN).sum() / 100, 1 - (DISC * PF).sum() / 100
edisc = np.where(fest_flag, ed_f, ed_n)
exp_cf = (lam_cf * list_cf * edisc[:, None, :] * (1 + q_p)[None, :, None]).sum(1)      # [M,T] expected revenue
exp_obs = (lam_obs * list_obs * edisc[:, None, :] * (1 + q_p)[None, :, None]).sum(1)

gt = pd.DataFrame({"date": np.tile(days.strftime("%Y-%m-%d"), M), "region": np.repeat(region, T),
                   "expected_revenue_inr_observed": exp_obs.ravel().round(2),
                   "expected_revenue_inr_counterfactual": exp_cf.ravel().round(2)})
gt["true_effect_pct"] = (100 * (gt.expected_revenue_inr_observed / gt.expected_revenue_inr_counterfactual - 1)).round(3)
gt.to_csv(f"{OUT}/ground_truth_validation_only.csv", index=False)
pd.DataFrame({"region": region, "treated": treated.astype(int), "adjacent_to_treated": neigh.astype(int),
              "launch_date": np.where(treated == 1, LAUNCH.strftime("%Y-%m-%d"), "")}
             ).to_csv(f"{OUT}/treatment_config.csv", index=False)

# ------------------------------------------------------------------ transactions (clean, typed)
counts = rng.poisson(lam_obs)
flat = np.repeat(np.arange(M * P * T), counts.ravel())
mi, pi, ti = flat // (P * T), (flat // T) % P, flat % T
N0 = len(flat)
listp = list_obs[mi, pi, ti]; ff = fest_flag[mi, ti]
cdf_n, cdf_f = np.cumsum(PN), np.cumsum(PF)
cdf = np.where(ff[:, None], cdf_f[None, :], cdf_n[None, :])
disc = DISC[np.minimum((rng.random(N0)[:, None] >= cdf).sum(1), 5)]
qty = 1 + rng.poisson(q_p[pi])
price = np.round(listp * (1 - disc / 100), 2)
revenue = np.round(price * qty, 2)
hw = np.array([.5, .3, .2, .2, .3, .5, 1, 2, 3.5, 4.5, 5.5, 6, 6.5, 6, 5.5, 5, 5, 5.5, 6.5, 7.5, 8, 7, 4.5, 2.])
hour = rng.choice(24, N0, p=hw / hw.sum()); sec_in_hour = rng.integers(0, 3600, N0)
secs = hour * 3600 + sec_in_hour
order = np.argsort(ti * 86400 + secs, kind="stable")
mi, pi, ti, listp, disc, qty, price, revenue, secs = (a[order] for a in (mi, pi, ti, listp, disc, qty, price, revenue, secs))
fxr = fx[ti]
pool = np.maximum(np.rint(0.8 * np.bincount(mi, minlength=M)), 50)
cust = (pool[mi] * rng.random(N0) ** 1.5).astype(int)
df = pd.DataFrame({
    "transaction_id": [f"TXN{k+1:09d}" for k in range(N0)],
    "date": days[ti].strftime("%Y-%m-%d"),
    "order_time": [f"{s//3600:02d}:{(s%3600)//60:02d}:{s%60:02d}" for s in secs],
    "region": np.array(region)[mi], "product_id": np.array(pid)[pi], "product": np.array(pname)[pi],
    "channel": rng.choice(["app", "web", "store_pickup"], N0, p=[.58, .27, .15]),
    "payment_method": rng.choice(["UPI", "Card", "COD", "Wallet", "NetBanking"], N0, p=[.52, .18, .20, .07, .03]),
    "customer_id": ["C" + str(a).zfill(2) + "-" + str(b).zfill(5) for a, b in zip(mi, cust)],
    "list_price_inr": listp.astype(int), "discount_pct": disc, "price_inr": price, "quantity": qty,
    "revenue_inr": revenue, "fx_inr_per_usd": fxr,
    "price_usd": np.round(price / fxr, 4), "revenue_usd": np.round(revenue / fxr, 2)})

# ------------------------------------------------------------------ inject realistic data-quality problems
raw = df.copy()
fmt = {"list_price_inr": "{:d}", "discount_pct": "{:d}", "price_inr": "{:.2f}", "quantity": "{:d}",
       "revenue_inr": "{:.2f}", "fx_inr_per_usd": "{:.4f}", "price_usd": "{:.4f}", "revenue_usd": "{:.2f}"}
for c, f in fmt.items():
    raw[c] = [f.format(v) for v in df[c]]
cols = {c: raw[c].to_numpy(dtype=object).copy() for c in raw.columns}
canon = df.region.to_numpy()
ALIAS = {m[0]: m[6] for m in MK}

SPEC = [("date_format", .004, "repair"), ("region_name", .015, "repair"), ("price_format", .0015, "repair"),
        ("missing_price", .0025, "repair"), ("unknown_region", .0005, "reject"), ("missing_region", .001, "reject"),
        ("missing_price_and_revenue", .0005, "reject"), ("invalid_quantity", .0008, "reject"),
        ("revenue_mismatch", .001, "reject"), ("date_out_of_range", .0003, "reject"), ("invalid_date", .0003, "reject"),
        ("invalid_price", .0005, "reject"), ("invalid_discount", .0003, "reject"), ("usd_inr_mismatch", .0005, "reject"),
        ("zero_price_kept", .0005, "keep_warning")]
perm = rng.permutation(N0); cur = 0; key = []
sel = {}
for name, frac, action in SPEC:
    n = int(round(frac * N0)); sel[name] = perm[cur:cur + n]; cur += n
    key += [(int(i), name, action) for i in sel[name]]

for i in sel["date_format"]:
    cols["date"][i] = pd.Timestamp(cols["date"][i]).strftime("%d/%m/%Y")
for i in sel["region_name"]:
    opts = ALIAS[canon[i]] + [canon[i].lower(), canon[i].upper(), " " + canon[i] + " "]
    cols["region"][i] = opts[rng.integers(len(opts))]
for i in sel["price_format"]:
    p = float(cols["price_inr"][i]); cols["price_inr"][i] = (f"₹{p:,.2f}" if rng.random() < .6 else f"Rs. {p:,.2f}")
for i in sel["missing_price"]:
    cols["price_inr"][i] = ""
for i in sel["unknown_region"]:
    cols["region"][i] = rng.choice(["Unknown", "Test Market", "Warehouse-Central", "N/A"])
for i in sel["missing_region"]:
    cols["region"][i] = ""
for i in sel["missing_price_and_revenue"]:
    cols["price_inr"][i] = ""; cols["revenue_inr"][i] = ""
for i in sel["invalid_quantity"]:
    cols["quantity"][i] = rng.choice(["0", "-1", "-2", "abc", ""])
for i in sel["revenue_mismatch"]:
    cols["revenue_inr"][i] = f"{float(cols['revenue_inr'][i]) * 10:.2f}"
for i in sel["date_out_of_range"]:
    cols["date"][i] = rng.choice(["2027-03-14", "2019-05-02", "2031-01-01"])
for i in sel["invalid_date"]:
    cols["date"][i] = rng.choice(["N/A", "31/02/2025", "00-00-0000"])
for i in sel["invalid_price"]:                              # refund-looking negative line, consistent across columns
    for c in ("price_inr", "revenue_inr", "price_usd", "revenue_usd"):
        cols[c][i] = "-" + cols[c][i]
for i in sel["invalid_discount"]:
    cols["discount_pct"][i] = rng.choice(["150", "-10", "101"])
for i in sel["usd_inr_mismatch"]:
    cols["price_usd"][i] = f"{float(cols['price_usd'][i]) * 10:.4f}"
for i in sel["zero_price_kept"]:                            # free-sample promo: legitimate zero price
    cols["price_inr"][i] = "0.00"; cols["revenue_inr"][i] = "0.00"; cols["price_usd"][i] = "0.0000"
    cols["revenue_usd"][i] = "0.00"; cols["discount_pct"][i] = "100"

raw = pd.DataFrame(cols)
n_dup = int(round(.003 * N0)); dup_src = perm[cur:cur + n_dup]
raw["_order"] = np.arange(N0, dtype=float); raw["_uid"] = np.arange(N0)
dups = raw.iloc[dup_src].copy(); dups["_order"] += 0.5
raw = pd.concat([raw, dups], ignore_index=True).sort_values("_order", kind="stable").reset_index(drop=True)
raw["_row"] = np.arange(1, len(raw) + 1)
first_row = raw[~raw.duplicated("_uid")].set_index("_uid")["_row"]
copy_row = raw[raw.duplicated("_uid")].set_index("_uid")["_row"]
key_rows = [(int(first_row[u]), "transactions.csv", n, a) for u, n, a in key]
key_rows += [(int(copy_row[u]), "transactions.csv", "duplicate_transaction_id", "reject") for u in dup_src]
raw.drop(columns=["_order", "_uid", "_row"]).to_csv(f"{OUT}/transactions.csv", index=False, encoding="utf-8")

# ------------------------------------------------------------------ competitor telemetry (weekly)
mondays = pd.date_range("2024-10-07", END, freq="W-MON"); K = len(mondays)
dm = np.array([(m - START).days for m in mondays])
cw = np.stack([comp_obs[:, a:min(a + 7, T)].mean(1) for a in dm], axis=1)               # [M,K]
OFF = np.array([0.04, -0.03, 0.0]); CN = ["Competitor A", "Competitor B", "Competitor C"]
noise = np.zeros((M, P, 3, K)); noise[..., 0] = rng.normal(0, .015, (M, P, 3))
for k in range(1, K):
    noise[..., k] = 0.8 * noise[..., k - 1] + rng.normal(0, .015, (M, P, 3))
promo = rng.random((M, P, 3, K)) < (0.10 + 0.10 * fest_flag[:, dm])[:, None, None, :]
cp = (base_p[None, :, None, None] * level[:, None, None, None] * infl[dm][None, None, None, :]
      * cw[:, None, None, :] * (1 + OFF)[None, None, :, None] * np.exp(noise) * np.where(promo, 0.92, 1.0))
mm, pp, cc, kk = np.meshgrid(np.arange(M), np.arange(P), np.arange(3), np.arange(K), indexing="ij")
mm, pp, cc, kk = (a.ravel() for a in (mm, pp, cc, kk))
cdf_ = pd.DataFrame({"date": mondays[kk].strftime("%Y-%m-%d"), "region": np.array(region)[mm],
                     "product_id": np.array(pid)[pp], "competitor": np.array(CN)[cc],
                     "competitor_price_inr": np.round(cp.ravel(), 2), "fx_inr_per_usd": fx[dm[kk]],
                     "promo_flag": promo.ravel().astype(int),
                     "in_stock_rate": np.round(np.clip(rng.normal(.93, .04, len(mm)), .6, 1), 3)})
cdf_["competitor_price_usd"] = np.round(cdf_.competitor_price_inr / cdf_.fx_inr_per_usd, 4)
cdf_ = cdf_[["date", "region", "product_id", "competitor", "competitor_price_inr", "competitor_price_usd",
             "fx_inr_per_usd", "promo_flag", "in_stock_rate"]].astype(object)
NC = len(cdf_); cperm = rng.permutation(NC); cc_cur = 0; ckey_sel = {}
for name, frac, action in [("region_name", .01, "repair"), ("missing_price", .01, "keep_warning"),
                           ("missing_stock_rate", .004, "keep_warning"), ("non_positive_price", .001, "reject")]:
    n = int(round(frac * NC)); ckey_sel[name] = (cperm[cc_cur:cc_cur + n], action); cc_cur += n
creg = cdf_["region"].to_numpy(dtype=object).copy(); cpr = cdf_["competitor_price_inr"].to_numpy(dtype=object).copy()
cst = cdf_["in_stock_rate"].to_numpy(dtype=object).copy()
for i in ckey_sel["region_name"][0]:
    o = ALIAS[creg[i]] + [creg[i].lower(), creg[i].upper(), " " + creg[i] + " "]; creg[i] = o[rng.integers(len(o))]
for i in ckey_sel["missing_price"][0]:
    cpr[i] = ""
for i in ckey_sel["missing_stock_rate"][0]:
    cst[i] = ""
for i in ckey_sel["non_positive_price"][0]:
    cpr[i] = rng.choice(["0", "-12.5"])
cdf_["region"], cdf_["competitor_price_inr"], cdf_["in_stock_rate"] = creg, cpr, cst
cdf_["_uid"] = np.arange(NC); cdf_["_order"] = np.arange(NC, dtype=float)
cdup_src = cperm[cc_cur:cc_cur + int(round(.002 * NC))]
cd2 = cdf_.iloc[cdup_src].copy(); cd2["_order"] += .5
cdf_ = pd.concat([cdf_, cd2], ignore_index=True).sort_values("_order", kind="stable").reset_index(drop=True)
cdf_["_row"] = np.arange(1, len(cdf_) + 1)
cfirst = cdf_[~cdf_.duplicated("_uid")].set_index("_uid")["_row"]; ccopy = cdf_[cdf_.duplicated("_uid")].set_index("_uid")["_row"]
for name, (idx, action) in ckey_sel.items():
    key_rows += [(int(cfirst[u]), "competitor_prices.csv", name, action) for u in idx]
key_rows += [(int(ccopy[u]), "competitor_prices.csv", "duplicate_key", "reject") for u in cdup_src]
cdf_.drop(columns=["_uid", "_order", "_row"]).to_csv(f"{OUT}/competitor_prices.csv", index=False, encoding="utf-8")

pd.DataFrame(key_rows, columns=["row_number", "source_file", "issue", "expected_action"]
             ).sort_values(["source_file", "row_number"]).to_csv(f"{OUT}/data_quality_issues_key.csv", index=False)

# ------------------------------------------------------------------ summary
post = (d >= t0)
att = 100 * (exp_obs[treated == 1][:, post].sum() / exp_cf[treated == 1][:, post].sum() - 1)
print(f"transactions {len(raw):,} rows | competitor {len(cdf_):,} rows | regions {M} | products {P} | days {T}")
print(f"true expected ATT on treated post revenue: {att:.2f}%   launch {LAUNCH.date()} (day {t0}, {T - t0} post days)")
print("injected issues:", pd.DataFrame(key_rows).groupby([1, 2]).size().to_dict())
print(f"avg order line: INR {df.revenue_inr.mean():.0f} (USD {df.revenue_usd.mean():.2f}) | fx range {fx.min():.1f}-{fx.max():.1f}")
