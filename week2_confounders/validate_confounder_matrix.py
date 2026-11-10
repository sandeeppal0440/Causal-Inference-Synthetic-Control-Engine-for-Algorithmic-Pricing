"""Day 3: validate the confounder matrix before it goes to DML."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
REPORTS = HERE / "reports"
REPORTS.mkdir(exist_ok=True)

KEYS = ["analysis_date", "region_id", "product_id"]
OUTCOME, TREATMENT = "total_revenue", "treatment_active"
NOT_FEATURES = KEYS + ["is_treated_region", "analysis_period", OUTCOME, TREATMENT]
# Variables that must NEVER be confounders (affected by treatment or part of the outcome)
FORBIDDEN = ["average_selling_price", "price_gap_vs_competitor", "relative_price_index",
             "treatment_intensity", "network_exposure", "total_units", "transaction_count",
             "average_revenue", "treated_revenue", "control_revenue", "outcome"]

m = pd.read_csv(HERE / "outputs" / "dml_feature_matrix.csv")
panel = pd.read_csv(ROOT / "outputs" / "week2_day5_final_modeling_panel.csv")
features = [c for c in m.columns if c not in NOT_FEATURES]
rows = []


def add(check, value, status, note=""):
    rows.append({"check": check, "value": value, "status": status, "note": note})


add("row_count_matches_panel", f"{len(m)} vs {len(panel)}", "PASS" if len(m) == len(panel) else "FAIL")
dups = int(m.duplicated(KEYS).sum())
add("duplicate_keys", dups, "PASS" if dups == 0 else "FAIL")
miss = int(m[features + [OUTCOME, TREATMENT]].isna().sum().sum())
add("missing_values_in_matrix", miss, "PASS" if miss == 0 else "FAIL")
leak = [c for c in FORBIDDEN if c in m.columns]
add("forbidden_variables_present", leak or "none", "PASS" if not leak else "FAIL",
    "Post-treatment or outcome-derived variables must not be controlled for")
const = [c for c in features if m[c].nunique() <= 1]
add("constant_columns", const or "none", "PASS" if not const else "FAIL")
add("treatment_values", sorted(m[TREATMENT].unique().tolist()), "PASS" if set(m[TREATMENT]) <= {0, 1} else "FAIL")
pre_active = int(m[(m["analysis_period"] == "pre-treatment") & (m[TREATMENT] == 1)].shape[0])
add("treatment_active_in_pre_period", pre_active, "PASS" if pre_active == 0 else "FAIL")

# Collinearity: pairs of confounders with |correlation| > 0.9 (dummies excluded)
num = [c for c in features if not c.startswith("cat_")]
corr = m[num].corr().abs()
pairs = [(a, b, round(corr.loc[a, b], 3)) for i, a in enumerate(num) for b in num[i + 1:] if corr.loc[a, b] > 0.9]
add("highly_correlated_pairs_gt_0.9", pairs or "none", "PASS" if not pairs else "WARN")

# Balance: standardized mean difference, treated vs control regions, PRE period only
pre = m[m["analysis_period"] == "pre-treatment"]
t, c = pre[pre["is_treated_region"] == 1], pre[pre["is_treated_region"] == 0]
bal = []
for col in num:
    sd = np.sqrt((t[col].var() + c[col].var()) / 2)
    smd = (t[col].mean() - c[col].mean()) / sd if sd > 0 else 0.0
    bal.append({"variable": col, "treated_mean": round(t[col].mean(), 3),
                "control_mean": round(c[col].mean(), 3), "std_mean_diff": round(smd, 3),
                "imbalanced_gt_0.25": abs(smd) > 0.25})
bal = pd.DataFrame(bal)
bal.to_csv(REPORTS / "confounder_balance_pre_period.csv", index=False)
n_imb = int(bal["imbalanced_gt_0.25"].sum())
add("imbalanced_confounders_gt_0.25", n_imb, "INFO",
    "Imbalance is why these variables must be controlled; see balance CSV")

out = pd.DataFrame(rows)
out.to_csv(REPORTS / "confounder_matrix_validation.csv", index=False)
print(out.to_string(index=False))
print("\nBalance (pre-treatment):")
print(bal.to_string(index=False))