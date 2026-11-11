"""Week 3 Day 1: automated data quality gates for causal modeling."""
import pandas as pd
from common import (KEYS, OUTCOME, TREATMENT, TREATED_REGION, DATA_START, DATA_END,
                    INTERVENTION_START, INTERVENTION_END, COVARIATES, FORBIDDEN,
                    REPORTS, load_analysis_frame, save_md)

df = load_analysis_frame()
rows = []


def gate(name, value, status, rule):
    rows.append({"gate": name, "value": value, "status": status, "rule": rule})


# 1. Required columns
required = KEYS + [OUTCOME, TREATMENT, TREATED_REGION, "analysis_period"] + COVARIATES
missing_cols = [c for c in required if c not in df.columns]
gate("required_columns_present", missing_cols or "all present",
     "FAIL" if missing_cols else "PASS", "Every key, outcome, treatment and covariate column exists")

# 2. Missingness
miss = df[required].isna().sum()
miss = miss[miss > 0]
core_missing = [c for c in miss.index if c in KEYS + [OUTCOME, TREATMENT, TREATED_REGION]]
gate("missing_core_fields", int(miss[core_missing].sum()) if core_missing else 0,
     "FAIL" if core_missing else "PASS", "Keys, outcome and treatment must have no missing values")
cov_missing = {c: f"{n} ({n / len(df):.2%})" for c, n in miss.items() if c in COVARIATES}
gate("missing_covariates", cov_missing or "none",
     "WARN" if cov_missing else "PASS", "Covariates: warn on any missing, fail above 5%")
worst = max([n / len(df) for c, n in miss.items() if c in COVARIATES], default=0)
gate("covariate_missing_above_5pct", f"{worst:.2%}", "FAIL" if worst > 0.05 else "PASS",
     "No covariate may exceed 5% missing")

# 3. Duplicate keys
dups = int(df.duplicated(KEYS).sum())
gate("duplicate_keys", dups, "PASS" if dups == 0 else "FAIL", "date + region + product must be unique")

# 4. Invalid dates
dates = pd.to_datetime(df["analysis_date"], errors="coerce")
gate("invalid_dates", int(dates.isna().sum()), "PASS" if dates.isna().sum() == 0 else "FAIL",
     "All dates must parse")
out_range = int(((dates < DATA_START) | (dates > DATA_END)).sum())
gate("dates_outside_expected_range", out_range, "PASS" if out_range == 0 else "FAIL",
     f"Dates must fall in {DATA_START} to {DATA_END}")

# 5. Invalid prices
for col in ["average_selling_price", "competitor_avg_price"]:
    bad = int((pd.to_numeric(df[col], errors="coerce").fillna(-1) <= 0).sum())
    gate(f"invalid_{col}", bad, "PASS" if bad == 0 else "FAIL", "Prices must be present and above zero")

# 6. Outcome availability
null_out = int(df[OUTCOME].isna().sum())
gate("outcome_missing", null_out, "PASS" if null_out == 0 else "FAIL", "Outcome must be present")
bad_out = int((df[OUTCOME] <= 0).sum())
gate("outcome_non_positive", bad_out, "PASS" if bad_out == 0 else "FAIL", "Revenue must be above zero")
cells = df.groupby(["analysis_period", TREATED_REGION])[OUTCOME].count()
gate("outcome_in_all_four_cells", str(cells.to_dict()),
     "PASS" if len(cells) == 4 and (cells > 0).all() else "FAIL",
     "Outcome needed for treated/control in pre and treatment periods")

# 7. Treatment consistency (leakage of treatment timing)
d = dates
in_window = (d >= INTERVENTION_START) & (d <= INTERVENTION_END)
should = ((df[TREATED_REGION] == 1) & in_window).astype(int)
mismatch = int((df[TREATMENT] != should).sum())
gate("treatment_flag_matches_calendar", mismatch, "PASS" if mismatch == 0 else "FAIL",
     "treatment_active = treated region AND inside 2026-07-01..2026-08-31")
pre_treated = int(((d < INTERVENTION_START) & (df[TREATMENT] == 1)).sum())
gate("treatment_active_before_intervention", pre_treated, "PASS" if pre_treated == 0 else "FAIL",
     "No treated rows before the intervention date")

# 8. Leakage
used_forbidden = [c for c in COVARIATES if c in FORBIDDEN]
gate("forbidden_variable_used_as_covariate", used_forbidden or "none",
     "FAIL" if used_forbidden else "PASS", "Post-treatment/outcome-derived variables are banned")
suspicious = []
for c in COVARIATES:
    x = pd.to_numeric(df[c], errors="coerce")
    for target in [OUTCOME, TREATMENT]:
        if abs(x.corr(df[target])) > 0.95:
            suspicious.append(f"{c}~{target}")
gate("covariate_near_copy_of_outcome_or_treatment", suspicious or "none",
     "FAIL" if suspicious else "PASS", "|correlation| above 0.95 suggests leakage")

out = pd.DataFrame(rows)
out.to_csv(REPORTS / "week3_day1_gate_results.csv", index=False)

counts = out["status"].value_counts().to_dict()
lines = ["# Week 3 Day 1: Causal Modeling Data Quality Gates\n",
         f"Rows checked: **{len(df):,}**. Results: {counts}\n",
         "| Gate | Result | Status | Rule |", "|---|---|---|---|"]
for r in out.itertuples():
    lines.append(f"| {r.gate} | {r.value} | {r.status} | {r.rule} |")
lines += ["", "**Checklist rule:** any FAIL blocks causal modeling; WARN needs a documented decision."]
save_md("week3_day1_validation_checklist.md", lines)

print(out[["gate", "value", "status"]].to_string(index=False))
print("\nStatus counts:", counts)
print("Saved: reports/week3_day1_gate_results.csv and week3_day1_validation_checklist.md")