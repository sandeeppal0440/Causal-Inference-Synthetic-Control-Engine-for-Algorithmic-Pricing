"""Day 4: DML input diagnostics (cross-fitted partialling-out).

Checks (1) overlap, (2) stability of the effect across learners, and
(3) a placebo test inside the pre-treatment period (true effect should be ~0).
Requires: pip install scikit-learn
"""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.model_selection import KFold
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

HERE = Path(__file__).resolve().parent
REPORTS = HERE / "reports"
REPORTS.mkdir(exist_ok=True)

KEYS = ["analysis_date", "region_id", "product_id"]
OUTCOME, TREATMENT = "total_revenue", "treatment_active"
NOT_FEATURES = KEYS + ["is_treated_region", "analysis_period", OUTCOME, TREATMENT]
SEED = 42

m = pd.read_csv(HERE / "outputs" / "dml_feature_matrix.csv")
features = [c for c in m.columns if c not in NOT_FEATURES]


def learner(name):
    if name == "ridge":
        return make_pipeline(StandardScaler(), Ridge(alpha=1.0))
    return RandomForestRegressor(n_estimators=60, min_samples_leaf=20, n_jobs=-1, random_state=SEED)


def dml_theta(df, d_col, name, folds=5):
    """Cross-fitted partialling-out estimate of the effect of d_col on revenue."""
    X, y, d = df[features].values, df[OUTCOME].values, df[d_col].values.astype(float)
    ry, rd = np.zeros(len(df)), np.zeros(len(df))
    for tr, te in KFold(folds, shuffle=True, random_state=SEED).split(X):
        ry[te] = y[te] - learner(name).fit(X[tr], y[tr]).predict(X[te])
        rd[te] = d[te] - learner(name).fit(X[tr], d[tr]).predict(X[te])
    theta = (rd * ry).sum() / (rd ** 2).sum()
    psi = (ry - theta * rd) * rd
    se = np.sqrt((psi ** 2).sum()) / (rd ** 2).sum()
    return theta, se


rows = []

# 1. Overlap: how well do confounders predict treatment?
X, d = m[features].values, m[TREATMENT].values
prop = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(X, d).predict_proba(X)[:, 1]
outside = float(((prop < 0.01) | (prop > 0.99)).mean())
rows.append(("overlap_propensity_min_max", f"{prop.min():.4f} to {prop.max():.4f}", "INFO"))
rows.append(("share_propensity_outside_0.01_0.99", f"{outside:.2%}", "PASS" if outside < 0.05 else "WARN"))

# 2. Effect estimate under two learners (stability)
est = {}
for name in ["ridge", "random_forest"]:
    th, se = dml_theta(m, TREATMENT, name)
    est[name] = th
    rows.append((f"dml_effect_{name}", f"{th:.2f} (SE {se:.2f})", "INFO"))
gap = abs(est["ridge"] - est["random_forest"])
rows.append(("learner_gap_abs", f"{gap:.2f}", "PASS" if gap < 10 else "WARN"))

# 3. Placebo: pre-treatment data only, fake treatment starts 2026-04-01
pre = m[m["analysis_period"] == "pre-treatment"].copy()
pre["placebo"] = ((pre["is_treated_region"] == 1) & (pre["analysis_date"] >= "2026-04-01")).astype(int)
for name in ["ridge", "random_forest"]:
    th, se = dml_theta(pre, "placebo", name)
    ok = abs(th / se) < 1.96
    rows.append((f"placebo_effect_{name}", f"{th:.2f} (SE {se:.2f})", "PASS" if ok else "WARN"))

out = pd.DataFrame(rows, columns=["check", "value", "status"])
out.to_csv(REPORTS / "dml_diagnostics.csv", index=False)
print(out.to_string(index=False))
print("\nSaved: week2_confounders/reports/dml_diagnostics.csv")