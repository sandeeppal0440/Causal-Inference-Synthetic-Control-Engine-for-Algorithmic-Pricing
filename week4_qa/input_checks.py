"""Week 4 Day 1: input and model-output QA checklist for the causal pricing app."""
import pandas as pd
from qa_common import (KEYS, OUTCOME, TREATMENT, TREATED_REGION, DATA_START, DATA_END, MAX_MISSING,
                       CONTRACTS, TEAM_INPUTS, OWNERS, REPORTS, find_input, load_analysis_frame,
                       segment_support, save_md, row)

df = load_analysis_frame()
rows = []

# ---------- A. Inputs (final analysis panel) ----------
required = KEYS + ["category", "analysis_period", TREATED_REGION, TREATMENT, OUTCOME,
                   "average_selling_price", "competitor_avg_price"]
missing_cols = [c for c in required if c not in df.columns]
rows.append(row("required_columns", "panel", missing_cols or "all present",
                "FAIL" if missing_cols else "PASS", "Every required column exists"))

dups = int(df.duplicated(KEYS).sum())
rows.append(row("unique_keys", "panel", dups, "PASS" if dups == 0 else "FAIL",
                "date + region + product unique"))

share = df[required].isna().mean()
worst = share.max()
rows.append(row("missingness", "panel", f"max {worst:.2%}", "FAIL" if worst > MAX_MISSING else "PASS",
                f"No required column above {MAX_MISSING:.0%} missing"))

for col in [OUTCOME, "average_selling_price", "competitor_avg_price"]:
    bad = int((pd.to_numeric(df[col], errors="coerce").fillna(-1) <= 0).sum())
    rows.append(row(f"non_positive_{col}", "panel", bad, "PASS" if bad == 0 else "FAIL",
                    "Prices and revenue must be above zero"))

dates = pd.to_datetime(df["analysis_date"], errors="coerce")
rows.append(row("dates_valid_and_in_range", "panel",
                int(dates.isna().sum() + ((dates < DATA_START) | (dates > DATA_END)).sum()),
                "PASS" if dates.notna().all() and dates.between(DATA_START, DATA_END).all() else "FAIL",
                f"Dates parse and fall in {DATA_START} to {DATA_END}"))

# Date continuity: every region + product should have one row for every day
expected_days = pd.date_range(DATA_START, DATA_END)
full = pd.MultiIndex.from_product([sorted(df["region_id"].unique()), sorted(df["product_id"].unique()),
                                   expected_days], names=["region_id", "product_id", "date"])
have = pd.MultiIndex.from_frame(pd.DataFrame({"region_id": df["region_id"], "product_id": df["product_id"],
                                              "date": dates}))
gaps = full.difference(have).to_frame(index=False)
gaps.to_csv(REPORTS / "week4_day1_date_gaps.csv", index=False)
rows.append(row("date_continuity", "panel", f"{len(gaps)} missing of {len(full):,}",
                "PASS" if len(gaps) == 0 else "WARN",
                "One row per region, product and day (gaps listed in week4_day1_date_gaps.csv)"))

sup = segment_support(df)
weak = sup[sup["flags"] != "OK"]
rows.append(row("subgroup_minimum_sizes", "panel", f"{len(weak)} of {len(sup)} segments flagged",
                "WARN" if len(weak) else "PASS",
                "Each segment needs 100+ treated and 100+ control rows and 2+ treated regions"))

# ---------- B. Model outputs delivered by teammates ----------
for name, cols in CONTRACTS.items():
    path = find_input(name)
    scope = f"{name} ({OWNERS[name]})"
    if path is None:
        rows.append(row("file_delivered", scope, f"not found: {TEAM_INPUTS[name]}", "PENDING",
                        "Run again when the file arrives"))
        continue
    f = pd.read_csv(path)
    miss = [c for c in cols if c not in f.columns]
    rows.append(row("schema_matches_contract", scope, miss or "all columns present",
                    "FAIL" if miss else "PASS", "Required columns: " + ", ".join(cols)))
    if not miss:
        null_share = f[cols].isna().mean().max()
        rows.append(row("missing_in_required_columns", scope, f"max {null_share:.2%}",
                        "FAIL" if null_share > MAX_MISSING else "PASS", "Required columns mostly filled"))

out = pd.DataFrame(rows)
out.to_csv(REPORTS / "week4_day1_input_checks.csv", index=False)
counts = out["status"].value_counts().to_dict()

lines = ["# Week 4 Day 1: Input and Model-Output QA Checklist\n",
         f"Rows checked: **{len(df):,}**. Results: {counts}\n",
         "## Checklist results\n", "| Check | Scope | Result | Status | Rule |", "|---|---|---|---|---|"]
for r in out.itertuples():
    lines.append(f"| {r.check} | {r.scope} | {r.value} | {r.status} | {r.rule} |")
lines += ["", "## Data contract for teammate files\n", "| File | Owner | Required columns | Expected path |", "|---|---|---|---|"]
for name, cols in CONTRACTS.items():
    lines.append(f"| {name} | {OWNERS[name]} | {', '.join(cols)} | `{TEAM_INPUTS[name]}` |")
lines += ["", "## Units and conventions\n",
          "- Revenue and prices are in the currency of the source panel; the units must be stated in every file.",
          "- Dates are `YYYY-MM-DD`; periods are `pre` before 2026-07-01 and `post` from 2026-07-01.",
          "- Treated regions: R01 and R04. Control candidates: R02, R03, R05, R06, R07, R08.",
          "", "## Status meanings\n",
          "- **PASS** meets the rule. **WARN** needs a documented decision. **FAIL** blocks use in the app.",
          "- **PENDING** means the teammate file has not arrived, so the check is not yet run.",
          "", "## Sign-off\n", "- QA reviewer: Nandini Ashok Bhole", "- Source owner sign-off: ____________"]
save_md("week4_day1_qa_checklist.md", lines)

print(out[["check", "scope", "value", "status"]].to_string(index=False))
print("\nStatus counts:", counts)
print(gaps.to_string(index=False))