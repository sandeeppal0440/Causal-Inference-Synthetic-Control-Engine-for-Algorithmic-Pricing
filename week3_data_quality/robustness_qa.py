"""Week 3 Day 4: automated robustness QA across subsets and specifications.

Requires: pip install scikit-learn
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from common import (TREATED_REGION, TREATMENT, OUTCOME, COVARIATES, REPORTS,
                    load_analysis_frame, save_md)

MIN_ROWS = 100           # minimum treated rows and control rows in the treatment window
MAX_MISSING = 0.05       # maximum share missing in any covariate
MAX_OUTLIER_SHARE = 0.10
MIN_SUPPORT = 0.50       # minimum share of rows inside propensity common support

df = load_analysis_frame()


def outlier_mask(d):
    """Revenue outliers by the IQR rule, computed within each product."""
    def flag(s):
        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        return (s < q1 - 1.5 * (q3 - q1)) | (s > q3 + 1.5 * (q3 - q1))
    return d.groupby("product_id")[OUTCOME].transform(flag)


is_outlier = outlier_mask(df)

# ---------- Subsets / alternate specifications ----------
SUBSETS = {
    "full_sample": lambda d: d,
    "pre_treatment_only": lambda d: d[d["analysis_period"] == "pre-treatment"],
    "treatment_window_only": lambda d: d[d["analysis_period"] == "treatment-period"],
    "short_pre_window_last_90_days": lambda d: d[d["analysis_date"] >= "2026-04-02"],
    "exclude_region_R01": lambda d: d[d["region_id"] != "R01"],
    "exclude_region_R04": lambda d: d[d["region_id"] != "R04"],
    "exclude_missing_marketing_spend": lambda d: d.dropna(subset=["marketing_spend"]),
    "exclude_revenue_outliers": lambda d: d[~is_outlier.loc[d.index]],
    "weekdays_only": lambda d: d[d["weekend_flag"] == 0],
    "exclude_competitor_promo_days": lambda d: d[d["any_competitor_promo_flag"] == 0],
}
for cat in sorted(df["category"].unique()):
    SUBSETS[f"category_{cat}"] = (lambda c: (lambda d: d[d["category"] == c]))(cat)


def support_share(d):
    """Share of rows inside propensity common support (treated-region vs control-region)."""
    base = d[d["analysis_period"] == "pre-treatment"]
    d = base if len(base) else d          # subsets without pre-period rows use all rows
    if d[TREATED_REGION].nunique() < 2:
        return 0.0
    X = d[COVARIATES].fillna(d[COVARIATES].median())
    m = make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=2000)).fit(X, d[TREATED_REGION])
    ps = pd.Series(m.predict_proba(X)[:, 1], index=d.index)
    t, c = ps[d[TREATED_REGION] == 1], ps[d[TREATED_REGION] == 0]
    lo, hi = max(t.min(), c.min()), min(t.max(), c.max())
    return float(((ps >= lo) & (ps <= hi)).mean()) if hi >= lo else 0.0


rows = []
for name, fn in SUBSETS.items():
    rec = {"subset": name}
    try:
        d = fn(df)
        w = d[d["analysis_period"] == "treatment-period"]
        treated = int((w[TREATMENT] == 1).sum())
        control = int((w[TREATMENT] == 0).sum())
        miss = float(d[COVARIATES + [OUTCOME]].isna().mean().max()) if len(d) else 1.0
        out_share = float(is_outlier.loc[d.index].mean()) if len(d) else 0.0
        support = support_share(d) if len(d) else 0.0
        failures = []
        if treated < MIN_ROWS:
            failures.append(f"treated_rows<{MIN_ROWS}")
        if control < MIN_ROWS:
            failures.append(f"control_rows<{MIN_ROWS}")
        if miss > MAX_MISSING:
            failures.append("missing>5%")
        warns = []
        if out_share > MAX_OUTLIER_SHARE:
            warns.append("outliers>10%")
        if support < MIN_SUPPORT:
            warns.append("weak_overlap")
        rec.update({"rows": len(d), "treated_rows_window": treated, "control_rows_window": control,
                    "treated_regions": int(d.loc[d[TREATED_REGION] == 1, "region_id"].nunique()),
                    "max_covariate_missing": round(miss, 4), "outlier_share": round(out_share, 4),
                    "support_share": round(support, 3),
                    "status": "FAIL" if failures else ("WARN" if warns else "PASS"),
                    "failures": ";".join(failures) or "none", "warnings": ";".join(warns) or "none"})
    except Exception as e:  # a crash in a check is itself a validation failure
        rec.update({"status": "FAIL", "failures": f"error: {type(e).__name__}", "warnings": "none"})
    rows.append(rec)

out = pd.DataFrame(rows)
out.to_csv(REPORTS / "week3_day4_robustness_qa.csv", index=False)

counts = out["status"].value_counts().to_dict()
lines = ["# Week 3 Day 4: Robustness QA Summary\n",
         f"Subsets checked: **{len(out)}**. Results: {counts}\n",
         f"Gates: treated and control rows >= {MIN_ROWS}, covariate missing <= {MAX_MISSING:.0%} (FAIL); "
         f"outlier share <= {MAX_OUTLIER_SHARE:.0%} and propensity support >= {MIN_SUPPORT:.0%} (WARN).\n",
         "| Subset | Rows | Treated | Control | Treated regions | Support | Status | Failures | Warnings |",
         "|---|---|---|---|---|---|---|---|---|"]
for r in out.itertuples():
    lines.append(f"| {r.subset} | {getattr(r, 'rows', '')} | {getattr(r, 'treated_rows_window', '')} | "
                 f"{getattr(r, 'control_rows_window', '')} | {getattr(r, 'treated_regions', '')} | "
                 f"{getattr(r, 'support_share', '')} | {r.status} | {r.failures} | {r.warnings} |")
lines += ["", "## Notes\n",
          "- Subsets that drop R01 or R04 leave a single treated region, so their estimates would rest on one region.",
          "- The pre-treatment-only subset has no treated rows by design, so it fails the sample gate for effect estimation "
          "(it is valid only for placebo and balance checks).",
          "- WARN on overlap is expected across all subsets: treatment follows region traits."]
save_md("week3_day4_robustness_qa_summary.md", lines)

print(out[["subset", "rows", "treated_rows_window", "control_rows_window", "support_share",
           "status", "failures", "warnings"]].to_string(index=False))
print("\nStatus counts:", counts)