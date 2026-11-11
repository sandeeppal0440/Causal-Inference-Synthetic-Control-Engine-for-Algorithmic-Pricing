"""Week 3 Day 2: treatment/control overlap, covariate balance and propensity support.

Requires: pip install scikit-learn matplotlib
"""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from common import (TREATED_REGION, TREATMENT, OUTCOME, COVARIATES, REPORTS,
                    load_analysis_frame, save_md)

df = load_analysis_frame()
pre = df[df["analysis_period"] == "pre-treatment"].copy()   # compare BEFORE treatment starts

# ---------- 1. Sample sizes ----------
sizes = (df.groupby(["analysis_period", TREATED_REGION])
         .agg(rows=(OUTCOME, "size"), regions=("region_id", "nunique"),
              products=("product_id", "nunique"), dates=("analysis_date", "nunique"))
         .reset_index())
sizes["group"] = np.where(sizes[TREATED_REGION] == 1, "treated regions", "control regions")
sizes.to_csv(REPORTS / "week3_day2_sample_sizes.csv", index=False)

# ---------- 2. Covariate balance (standardized mean difference, pre-period) ----------
t, c = pre[pre[TREATED_REGION] == 1], pre[pre[TREATED_REGION] == 0]
bal = []
for col in COVARIATES:
    sd = np.sqrt((t[col].var() + c[col].var()) / 2)
    smd = (t[col].mean() - c[col].mean()) / sd if sd > 0 else 0.0
    status = "OK" if abs(smd) < 0.1 else ("WARN" if abs(smd) < 0.25 else "SEVERE")
    bal.append({"covariate": col, "treated_mean": round(t[col].mean(), 3),
                "control_mean": round(c[col].mean(), 3),
                "std_mean_diff": round(smd, 3), "balance_status": status})
bal = pd.DataFrame(bal)
bal.to_csv(REPORTS / "week3_day2_covariate_balance.csv", index=False)

# ---------- 3. Propensity-score support (is the unit in a treated region?) ----------
X = pre[COVARIATES].copy()
X = X.fillna(X.median())
model = make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=2000))
model.fit(X, pre[TREATED_REGION])
pre["ps"] = model.predict_proba(X)[:, 1]
lo = max(pre.loc[pre[TREATED_REGION] == 1, "ps"].min(), pre.loc[pre[TREATED_REGION] == 0, "ps"].min())
hi = min(pre.loc[pre[TREATED_REGION] == 1, "ps"].max(), pre.loc[pre[TREATED_REGION] == 0, "ps"].max())
pre["in_support"] = (pre["ps"] >= lo) & (pre["ps"] <= hi)

ps_summary = (pre.groupby(TREATED_REGION)["ps"]
              .describe(percentiles=[0.05, 0.5, 0.95]).round(4).reset_index())
ps_summary.to_csv(REPORTS / "week3_day2_propensity_summary.csv", index=False)

# ---------- 4. Unsupported areas (by region) ----------
areas = (pre.groupby(["region_id", TREATED_REGION])
         .agg(rows=("ps", "size"), mean_ps=("ps", "mean"),
              share_in_common_support=("in_support", "mean")).round(3).reset_index())
areas["flag"] = np.where(areas["share_in_common_support"] < 0.5, "UNSUPPORTED", "ok")
areas.to_csv(REPORTS / "week3_day2_unsupported_areas.csv", index=False)

# ---------- 5. Plots ----------
fig, ax = plt.subplots(figsize=(7, 5))
ax.barh(bal["covariate"], bal["std_mean_diff"].clip(-5, 5))
for x in (-0.25, -0.1, 0.1, 0.25):
    ax.axvline(x, linestyle="--", linewidth=0.8)
ax.set_xlabel("Standardized mean difference (treated - control), pre-period; clipped at +/-5")
ax.set_title("Covariate balance")
fig.tight_layout()
fig.savefig(REPORTS / "week3_day2_balance_plot.png", dpi=120)
plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 4))
for g, label in [(1, "treated regions"), (0, "control regions")]:
    ax.hist(pre.loc[pre[TREATED_REGION] == g, "ps"], bins=30, alpha=0.6, label=label)
ax.set_xlabel("Propensity score (pre-treatment data)")
ax.set_ylabel("Rows")
ax.set_title("Propensity-score overlap")
ax.legend()
fig.tight_layout()
fig.savefig(REPORTS / "week3_day2_propensity_overlap.png", dpi=120)
plt.close(fig)

# ---------- 6. Summary report ----------
severe = bal[bal["balance_status"] == "SEVERE"]["covariate"].tolist()
share_t = pre.loc[pre[TREATED_REGION] == 1, "in_support"].mean()
share_c = pre.loc[pre[TREATED_REGION] == 0, "in_support"].mean()
lines = ["# Week 3 Day 2: Overlap and Balance Diagnostics\n",
         "## Sample sizes\n", "| Period | Group | Rows | Regions | Products | Dates |", "|---|---|---|---|---|---|"]
for r in sizes.itertuples():
    lines.append(f"| {r.analysis_period} | {r.group} | {r.rows:,} | {r.regions} | {r.products} | {r.dates} |")
lines += ["", "## Balance (pre-treatment)\n",
          f"- Severely imbalanced covariates (|SMD| > 0.25): **{severe or 'none'}**",
          "- Rows are region-day-product, so region-level variables repeat; SMD values are large by construction.",
          "", "## Propensity-score support\n",
          f"- Common support range: {lo:.4f} to {hi:.4f}",
          f"- Treated rows inside support: **{share_t:.1%}**; control rows inside support: **{share_c:.1%}**",
          f"- Regions flagged UNSUPPORTED: **{areas.loc[areas.flag == 'UNSUPPORTED', 'region_id'].tolist() or 'none'}**",
          "", "## Warnings\n",
          "- Only 2 regions (R01, R04) are treated, so treatment is almost perfectly predicted by region traits.",
          "- Estimates for areas outside common support are extrapolation, not comparison.",
          "- Plots: `week3_day2_balance_plot.png`, `week3_day2_propensity_overlap.png`."]
save_md("week3_day2_overlap_balance_report.md", lines)

print(sizes[["analysis_period", "group", "rows", "regions"]].to_string(index=False))
print("\nBalance:\n", bal.to_string(index=False))
print(f"\nCommon support: {lo:.4f} to {hi:.4f} | treated in support {share_t:.1%} | control in support {share_c:.1%}")
print(areas.to_string(index=False))
print("\nSaved reports in week3_data_quality/reports")