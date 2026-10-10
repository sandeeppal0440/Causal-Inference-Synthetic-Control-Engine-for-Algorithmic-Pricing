"""
Synthetic-but-realistic dataset for:
  Causal Inference & Synthetic Control Engine for Algorithmic Pricing

Design principles
-----------------
* 60 regional marketplaces, 130 weeks (104 pre-treatment, 26 post-treatment).
* 8 markets adopt the dynamic-pricing algorithm at week 105 (NON-random selection:
  bigger / more competitive markets are picked -> confounding, so naive DiD is biased).
* Outcomes follow an interactive-fixed-effects model (unit FE x common time factors),
  which is exactly the structure Synthetic Control assumes.
* Competitor prices influence our legacy price AND demand (confounder for DML),
  and competitors react to the algorithm after ~2 weeks (mediator / feedback).
* 14 neighbouring donor markets receive a small negative spillover (SUTVA violation),
  flagged so they can be excluded from the donor pool or used in sensitivity analysis.
* TRUE counterfactual revenue is stored separately (ground_truth.csv) for validation only.
"""
import numpy as np, pandas as pd, os

rng = np.random.default_rng(2026)
OUT = "/mnt/user-data/outputs/pricing_causal_dataset"
os.makedirs(OUT, exist_ok=True)

N, T, T0 = 60, 130, 104            # markets, weeks, #pre-treatment weeks
dates = pd.date_range("2023-10-02", periods=T, freq="W-MON")
woy = dates.isocalendar().week.values.astype(int)
t_idx = np.arange(T)

# ------------------------------------------------------------------ static market attributes
regions = np.repeat(["North", "South", "East", "West", "Central"], N // 5)
tier_p = {"North": .5, "South": .6, "East": .35, "West": .65, "Central": .3}
region_income = {"North": 0.1, "South": 0.4, "East": -0.4, "West": 0.5, "Central": -0.3}
mk = pd.DataFrame({"market_id": [f"MKT_{i+1:03d}" for i in range(N)], "region": regions})
mk["population"] = np.clip(rng.lognormal(np.log(650_000), 0.55, N), 150_000, 3_000_000).round(-3).astype(int)
inc_z = np.array([region_income[r] for r in regions]) + rng.normal(0, .8, N)
mk["median_income_usd"] = (38_000 * np.exp(0.35 * inc_z)).round(-2).astype(int)
mk["urbanization_pct"] = np.clip(55 + 15 * inc_z + rng.normal(0, 10, N), 20, 98).round(1)
mk["tourism_index"] = np.clip(rng.beta(2, 5, N) * 100 + 5 * (regions == "West"), 0, 100).round(1)
urb_z = (mk.urbanization_pct - mk.urbanization_pct.mean()) / mk.urbanization_pct.std()
mk["competitor_density"] = np.clip(0.5 + 0.18 * urb_z + 0.08 * inc_z + rng.normal(0, .1, N), 0.1, 1.0).round(3)
mk["seller_density_per_10k"] = np.clip(12 + 5 * urb_z + rng.normal(0, 2, N), 4, 40).round(1)
mk["baseline_price_usd"] = np.clip(18 + 6 * inc_z + rng.normal(0, 2.0, N), 10, 45).round(2)
mk["basket_size"] = np.clip(1.5 + 0.15 * urb_z + rng.normal(0, .12, N), 1.1, 2.2).round(3)
# true own-price elasticity (higher income / urban => less elastic); NEVER shown to modeller
elast = -np.clip(1.25 - 0.28 * inc_z - 0.12 * urb_z + rng.normal(0, .18, N), 0.55, 2.0)

pop_z = (np.log(mk.population) - np.log(mk.population).mean()) / np.log(mk.population).std()
comp_z = (mk.competitor_density - mk.competitor_density.mean()) / mk.competitor_density.std()

# ------------------------------------------------------------------ treatment assignment (non-random)
score = 0.8 * pop_z + 0.6 * comp_z + rng.normal(0, .7, N)
treated_idx = np.argsort(-score.values)[:8]
treated = np.zeros(N, bool); treated[treated_idx] = True
neighbor = np.zeros(N, bool)
for i in treated_idx:                          # 2 same-region untreated neighbours each
    cand = [j for j in np.where((regions == regions[i]) & ~treated & ~neighbor)[0]]
    for j in rng.choice(cand, size=min(2, len(cand)), replace=False):
        neighbor[j] = True
mk["treated_market"] = treated.astype(int)
mk["adjacent_to_treated"] = neighbor.astype(int)
mk["treatment_start_date"] = np.where(treated, dates[T0].strftime("%Y-%m-%d"), "")

# ------------------------------------------------------------------ common time factors
def ar1(n, phi, sd):
    x = np.zeros(n)
    for k in range(1, n):
        x[k] = phi * x[k - 1] + rng.normal(0, sd)
    return x

holiday = np.isin(woy, [43, 44, 45, 46, 51, 52, 1]).astype(int)    # festive / year-end
f_trend = 0.0012 * t_idx + ar1(T, .97, .006)
f_season = np.sin(2 * np.pi * t_idx / 52) + .35 * np.cos(2 * np.pi * t_idx / 52)
f_macro = ar1(T, .85, .02)                                          # demand/macro shock
fuel_idx = (100 * np.exp(0.5 * f_macro + ar1(T, .9, .01) + 0.0007 * t_idx)).round(2)

# market loadings (cluster by region -> synthetic control can find good donors)
reg_codes = pd.factorize(regions)[0]
L_trend = 0.8 + 0.25 * reg_codes / 4 + rng.normal(0, .15, N)
L_seas = 0.10 + 0.04 * np.sin(reg_codes) + 0.03 * (mk.tourism_index.values / 50) + rng.normal(0, .01, N)
L_macro = 1.0 + rng.normal(0, .25, N)
fe = rng.normal(0, .12, N)

# per-market covariates over time
temp_base = {"North": 24, "South": 29, "East": 27, "West": 28, "Central": 26}
weather = np.array([[temp_base[regions[i]] + 6 * np.sin(2 * np.pi * (t - 14) / 52) + rng.normal(0, 1.8)
                     for t in t_idx] for i in range(N)])
event = (rng.random((N, T)) < 0.06).astype(int)
mkt_spend = np.array([mk.population[i] * 0.011 * np.exp(0.15 * f_season + rng.normal(0, .12, T))
                      * (1.15 if treated[i] else 1.0) for i in range(N)]).round(0)

# competitor price index (market-level, relative to market's baseline); sticky + macro-driven
comp_shock = np.array([ar1(T, .9, .012) for _ in range(N)])
comp_idx_cf = np.exp(0.45 * f_macro + comp_shock + 0.0004 * t_idx)  # counterfactual (no competitor reaction)

# ------------------------------------------------------------------ treatment effect machinery
ramp = np.clip((t_idx - T0 + 1) / 4, 0, 1)                 # 4-week algorithm learning ramp
ramp[:T0] = 0
comp_density_c = np.clip(comp_z.values, -1, 2)
conv_lift_i = 0.015 + 0.012 * comp_density_c                # non-price conversion gain (per market)
spill = -0.015                                              # log-orders spillover on neighbours

noise = np.array([ar1(T, .4, .022) for _ in range(N)])
sess_noise = rng.normal(0, .03, (N, T))

rows, gt_rows = [], []
sim = {}
for i in range(N):
    base_p = mk.baseline_price_usd[i]
    e = elast[i]
    # legacy price follows lagged competitor index with partial pass-through (confounding)
    lag_c = np.r_[1.0, comp_idx_cf[i][:-1]]
    legacy_p = base_p * (1 + 0.30 * (lag_c - 1)) * np.exp(rng.normal(0, .004, T))
    # algorithm's price move: elasticity-aware + competitor-gap aware
    gap = lag_c - 1
    u = np.zeros(T)
    if treated[i]:
        u = ramp * np.clip(0.20 * (1.1 - abs(e)) + 0.5 * gap + rng.normal(0, .01, T), -0.12, 0.15)
    price_obs = legacy_p * (1 + u)
    # competitors react to algorithm with 2-week lag
    u_lag2 = np.r_[0, 0, u[:-2]]
    comp_idx_obs = comp_idx_cf[i] * (1 + 0.35 * u_lag2)

    def log_orders(price, comp_idx, conv, sp):
        base = (np.log(mk.population[i] * 0.0042) + fe[i] + L_trend[i] * f_trend
                + L_seas[i] * f_season + L_macro[i] * 0.6 * f_macro
                + 0.12 * holiday + 0.07 * event[i] + 0.004 * (weather[i] - 27)
                + 0.05 * np.log(mkt_spend[i] / mkt_spend[i].mean())
                + 0.03 * (woy == 1) * 0)
        return (base + e * np.log(price / base_p) + 0.35 * np.log(comp_idx)
                + conv + sp + noise[i])

    conv = ramp * conv_lift_i[i] if treated[i] else np.zeros(T)
    sp = ramp * spill if neighbor[i] else np.zeros(T)
    lo_obs = log_orders(price_obs, comp_idx_obs, conv, sp)
    lo_cf = log_orders(legacy_p, comp_idx_cf[i], 0, 0)
    mu_obs, mu_cf = np.exp(lo_obs), np.exp(lo_cf)
    # shared Poisson draw via quantile coupling to keep noise identical
    z = rng.random(T)
    from scipy.stats import poisson
    orders = poisson.ppf(z, mu_obs); orders_cf = poisson.ppf(z, mu_cf)
    aov = price_obs * mk.basket_size[i] * np.exp(rng.normal(0, .004, T))
    aov_cf = legacy_p * mk.basket_size[i] * np.exp(rng.normal(0, .0, T)) * (aov / (price_obs * mk.basket_size[i]))
    revenue, revenue_cf = orders * aov, orders_cf * aov_cf

    sessions = np.exp(np.log(orders_cf / 0.085) + sess_noise[i])        # exogenous traffic
    sellers = mk.seller_density_per_10k[i] * mk.population[i] / 10_000 * (1 + 0.3 * u) \
              * np.exp(rng.normal(0, .02, T))
    discount = np.clip(0.06 + 0.05 * (holiday) - 0.8 * np.minimum(u, 0) + rng.normal(0, .01, T), 0, .35)

    # competitor telemetry
    for t in range(T):
        rows.append(dict(
            market_id=mk.market_id[i], week_start=dates[t].strftime("%Y-%m-%d"), week_index=t + 1,
            orders=int(orders[t]), avg_order_value_usd=round(aov[t], 2), revenue_usd=round(revenue[t], 2),
            avg_unit_price_usd=round(price_obs[t], 3), discount_rate=round(discount[t], 4),
            sessions=int(sessions[t]), conversion_rate=round(orders[t] / sessions[t], 4),
            active_sellers=int(round(sellers[t])), marketing_spend_usd=int(mkt_spend[i][t]),
            temperature_c=round(weather[i][t], 1), holiday_flag=int(holiday[t]),
            local_event_flag=int(event[i][t]), fuel_price_index=fuel_idx[t],
            competitor_price_index=round(comp_idx_obs[t], 4),
            dynamic_pricing_active=int(treated[i] and t >= T0),
            price_change_pct=round(100 * u[t], 3),
        ))
        gt_rows.append(dict(market_id=mk.market_id[i], week_start=dates[t].strftime("%Y-%m-%d"),
                            revenue_observed_usd=round(revenue[t], 2),
                            revenue_counterfactual_usd=round(revenue_cf[t], 2),
                            true_effect_usd=round(revenue[t] - revenue_cf[t], 2),
                            true_effect_pct=round(100 * (revenue[t] / revenue_cf[t] - 1), 3),
                            true_elasticity=round(e, 3),
                            is_treated_post=int(treated[i] and t >= T0),
                            is_spillover_affected_post=int(neighbor[i] and t >= T0)))
    sim[i] = dict(comp_idx=comp_idx_obs, price=price_obs, base=base_p)

panel = pd.DataFrame(rows)
gt = pd.DataFrame(gt_rows)

# ------------------------------------------------------------------ competitor telemetry (3 rivals / market)
comp_rows = []
offs = {"CompA": 0.04, "CompB": -0.03, "CompC": 0.00}
for i in range(N):
    for name, off in offs.items():
        own = ar1(T, .8, .015)
        price = mk.baseline_price_usd[i] * sim[i]["comp_idx"] * (1 + off) * np.exp(own)
        promo = (rng.random(T) < (0.10 + 0.08 * holiday)).astype(int)
        price = price * (1 - 0.08 * promo)
        stock = np.clip(rng.normal(0.93, .04, T), .6, 1.0)
        for t in range(T):
            comp_rows.append((mk.market_id[i], dates[t].strftime("%Y-%m-%d"), name,
                              round(price[t], 3), promo[t], round(stock[t], 3)))
comp = pd.DataFrame(comp_rows, columns=["market_id", "week_start", "competitor", "competitor_price_usd",
                                        "promo_flag", "in_stock_rate"])
# realistic telemetry gaps (~0.8% scraper failures)
miss = rng.random(len(comp)) < 0.008
comp.loc[miss, "competitor_price_usd"] = np.nan
comp.loc[rng.random(len(comp)) < 0.004, "in_stock_rate"] = np.nan

# ------------------------------------------------------------------ transaction-level sample
cats = ["Grocery", "Electronics", "Fashion", "Home", "Services"]
cat_p = [.35, .15, .20, .15, .15]
tx = panel[["market_id", "week_start", "orders", "avg_order_value_usd", "discount_rate", "dynamic_pricing_active"]].copy()
tx["n"] = np.maximum(1, (tx.orders * 0.0055).round()).astype(int)
tx = tx.loc[tx.index.repeat(tx.n)].reset_index(drop=True)
tx["order_id"] = ["TX%08d" % k for k in range(len(tx))]
tx["order_timestamp"] = pd.to_datetime(tx.week_start) + pd.to_timedelta(rng.integers(0, 7 * 24 * 60, len(tx)), unit="m")
tx["category"] = rng.choice(cats, len(tx), p=cat_p)
tx["channel"] = rng.choice(["app", "web", "partner"], len(tx), p=[.62, .28, .10])
tx["order_value_usd"] = (tx.avg_order_value_usd * rng.lognormal(-0.06, .35, len(tx))).round(2)
tx["units"] = np.clip(rng.poisson(1.4, len(tx)) + 1, 1, 12)
tx = tx[["order_id", "order_timestamp", "market_id", "category", "channel", "units",
         "order_value_usd", "discount_rate"]]

# ------------------------------------------------------------------ save
mk.drop(columns=[]).to_csv(f"{OUT}/market_attributes.csv", index=False)
panel.to_csv(f"{OUT}/market_week_panel.csv", index=False)
comp.to_csv(f"{OUT}/competitor_pricing_telemetry.csv", index=False)
tx.to_csv(f"{OUT}/transactions_sample.csv", index=False)
gt.to_csv(f"{OUT}/ground_truth_VALIDATION_ONLY.csv", index=False)

# ------------------------------------------------------------------ sanity report
post = gt[gt.is_treated_post == 1]
att_pct = 100 * (post.revenue_observed_usd.sum() / post.revenue_counterfactual_usd.sum() - 1)
print(f"panel rows {len(panel):,} | competitor rows {len(comp):,} | tx rows {len(tx):,}")
print(f"TRUE ATT (revenue lift %, treated post): {att_pct:.2f}%  | mean weekly $ effect {post.true_effect_usd.mean():,.0f}")
nb = gt[gt.is_spillover_affected_post == 1]
print(f"spillover on neighbours: {100*(nb.revenue_observed_usd.sum()/nb.revenue_counterfactual_usd.sum()-1):.2f}%")
print("treated:", list(mk.market_id[treated]))
p = panel.merge(mk[["market_id", "treated_market"]], on="market_id")
p["post"] = (p.week_index > T0).astype(int)
g = p.groupby(["treated_market", "post"]).revenue_usd.mean().unstack()
print("naive DiD (levels, $):", (g.loc[1, 1] - g.loc[1, 0]) - (g.loc[0, 1] - g.loc[0, 0]))
print("pre-period avg revenue treated vs donors:", g[0].round(0).to_dict())