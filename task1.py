"""
TASK 1 - Load, explore and merge the data
Usage:  python task1_load_explore_merge.py [DATA_DIR] [OUT_DIR]
Output: merged_df.csv, 3 plots, task1_report.txt
"""
import sys, os, io
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("task1_output")
OUT.mkdir(parents=True, exist_ok=True)
T0 = 104                                   # last pre-treatment week
log = io.StringIO()
def say(*a):
    print(*a); print(*a, file=log)

# ---------------------------------------------------------------- 1. LOAD
panel = pd.read_csv(DATA / "market_week_panel.csv", parse_dates=["week_start"])
attrs = pd.read_csv(DATA / "market_attributes.csv", parse_dates=["treatment_start_date"])
comp = pd.read_csv(DATA / "competitor_pricing_telemetry.csv", parse_dates=["week_start"])
for d in (panel, attrs, comp):
    d["market_id"] = d["market_id"].astype("category")
say(f"panel {panel.shape} | attrs {attrs.shape} | competitor {comp.shape}")

# ---------------------------------------------------------------- 2. INTEGRITY CHECKS
checks = {
    "panel key (market, week) unique": not panel.duplicated(["market_id", "week_start"]).any(),
    "panel is balanced (60 x 130)": panel.groupby("market_id", observed=True).size().eq(130).all()
                                    and panel.market_id.nunique() == 60,
    "competitor key unique": not comp.duplicated(["market_id", "week_start", "competitor"]).any(),
    "every attrs market is in panel": set(attrs.market_id) == set(panel.market_id),
    "weeks evenly spaced (7d)": panel.groupby("market_id", observed=True).week_start
                                     .apply(lambda s: (s.diff().dropna() == pd.Timedelta(days=7)).all()).all(),
    "no negative revenue/orders": (panel[["revenue_usd", "orders"]] >= 0).all().all(),
    "revenue ~= orders x AOV (<1% err)": ((panel.revenue_usd - panel.orders * panel.avg_order_value_usd).abs()
                                         / panel.revenue_usd.clip(lower=1)).max() < 0.01,
    "8 treated markets": attrs.treated_market.sum() == 8,
    "16 neighbour markets": attrs.adjacent_to_treated.sum() == 16,
}
for k, v in checks.items():
    say(f"  [{'PASS' if v else 'FAIL'}] {k}")
assert all(checks.values()), "Integrity check failed"

# ---------------------------------------------------------------- 3. head() / describe()
pd.set_option("display.width", 200); pd.set_option("display.max_columns", 30)
say(panel.head(5).to_string()); say(attrs.head(3).to_string()); say(comp.head(5).to_string())
say(panel[["orders", "revenue_usd", "avg_unit_price_usd", "discount_rate", "conversion_rate",
           "marketing_spend_usd", "competitor_price_index", "price_change_pct"]].describe().round(3).T.to_string())
say(attrs.drop(columns=["market_id", "region", "treatment_start_date"]).describe().round(2).T.to_string())

# ---------------------------------------------------------------- 4. MISSING VALUES
for name, d in [("panel", panel), ("attrs", attrs.drop(columns="treatment_start_date")), ("competitor", comp)]:
    m = d.isna().sum(); m = m[m > 0]
    say(f"{name}: " + ("none" if m.empty else ", ".join(f"{c}={n} ({n/len(d):.2%})" for c, n in m.items())))

# ---------------------------------------------------------------- 5. COMPETITOR AGGREGATION (handles gaps)
g = comp.groupby(["market_id", "week_start"], observed=True)
comp_w = g.agg(comp_price_mean=("competitor_price_usd", "mean"),
               comp_price_min=("competitor_price_usd", "min"),
               comp_promo_share=("promo_flag", "mean"),
               comp_in_stock=("in_stock_rate", "mean"),
               n_comp_reporting=("competitor_price_usd", "count")).reset_index()

# ---------------------------------------------------------------- 6. MERGE
n0 = len(panel)
df = (panel.merge(attrs.drop(columns=["treatment_start_date"]), on="market_id", how="left", validate="m:1")
           .merge(comp_w, on=["market_id", "week_start"], how="left", validate="1:1"))
assert len(df) == n0 == 7800, "merge changed row count"

df = df.sort_values(["market_id", "week_index"]).reset_index(drop=True)
df["comp_price_missing_flag"] = df.comp_price_mean.isna().astype(int)
fill_cols = ["comp_price_mean", "comp_price_min", "comp_in_stock", "comp_promo_share"]
df[fill_cols] = df.groupby("market_id", observed=True)[fill_cols].ffill()   # past values only
df[fill_cols] = df.groupby("market_id", observed=True)[fill_cols].bfill()   # only if gap at week 1

df["period"] = np.where(df.week_index <= T0, "pre", "post")
df["log_revenue"] = np.log(df.revenue_usd)
df["rel_price_vs_comp"] = df.avg_unit_price_usd / df.comp_price_mean
df["group"] = np.select([df.treated_market == 1, df.adjacent_to_treated == 1],
                        ["treated", "neighbour(excluded)"], "donor")
assert df.isna().sum().sum() == 0, "unexpected NaNs after merge"
say(f"df shape: {df.shape}"); say(df.groupby("group").market_id.nunique().to_string())
df.to_csv(OUT / "merged_df.csv", index=False)

# ---------------------------------------------------------------- 7. PRE-PERIOD BALANCE
pre = df[df.period == "pre"]
say(pre.groupby("group").agg(mean_weekly_revenue=("revenue_usd", "mean"),
                             mean_population=("population", "mean"),
                             mean_comp_density=("competitor_density", "mean")).round(2).to_string())

# ---------------------------------------------------------------- 8. PLOTS
treated_ids = attrs.loc[attrs.treated_market == 1, "market_id"].astype(str).tolist()
donor_ids = attrs.loc[(attrs.treated_market == 0) & (attrs.adjacent_to_treated == 0), "market_id"].astype(str).tolist()
start_date = df.loc[df.week_index == T0 + 1, "week_start"].iloc[0]
rng = np.random.default_rng(0)
show_t, show_d = treated_ids[:4], list(rng.choice(donor_ids, 4, replace=False))

fig, ax = plt.subplots(1, 2, figsize=(15, 4.8))
for ax_, ids, title in [(ax[0], show_t, "Treated markets"), (ax[1], show_d, "Donor markets")]:
    for m in ids:
        s = df[df.market_id == m]
        ax_.plot(s.week_start, s.revenue_usd / 1e3, lw=1.3, label=m)
    ax_.axvline(start_date, color="k", ls="--", lw=1)
    ax_.set_title(f"Weekly revenue - {title}"); ax_.set_ylabel("Revenue ($ thousands)")
    ax_.legend(fontsize=8); ax_.grid(alpha=.25)
plt.tight_layout(); plt.savefig(OUT / "plot1_weekly_revenue_markets.png", dpi=130); plt.close()

fig, ax = plt.subplots(figsize=(11, 4.8))
for grp, col in [("treated", "tab:red"), ("donor", "tab:blue"), ("neighbour(excluded)", "tab:gray")]:
    s = df[df.group == grp].groupby("week_start").revenue_usd.sum()
    ax.plot(s.index, 100 * s / s[s.index < start_date].mean(), color=col, lw=1.6, label=grp)
ax.axvline(start_date, color="k", ls="--", lw=1)
ax.set_title("Group total revenue, indexed (pre-period mean = 100)"); ax.legend(); ax.grid(alpha=.25)
plt.tight_layout(); plt.savefig(OUT / "plot2_group_index_treated_vs_donor.png", dpi=130); plt.close()

with open(OUT / "task1_report.txt", "w") as f:
    f.write(log.getvalue())
say(f"Saved to {OUT}")