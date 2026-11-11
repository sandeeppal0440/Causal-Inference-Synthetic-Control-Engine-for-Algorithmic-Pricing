"""Week 3 Day 3: subgroup support for CATE (sizes, missingness, treatment support, leakage)."""
import numpy as np
import pandas as pd
from common import (TREATED_REGION, TREATMENT, OUTCOME, COVARIATES, FORBIDDEN, REPORTS,
                    load_analysis_frame, save_md)

MIN_ROWS = 100          # minimum treated rows AND minimum control rows (treatment window)
MIN_TREATED_REGIONS = 2  # fewer than this means the effect rests on a single region

df = load_analysis_frame()

# ---------- Predefined segments (set BEFORE looking at effects) ----------
df["income_tier"] = np.where(df["region_income_index"] >= 1.0, "high_income", "low_income")
df["competitor_promo_day"] = np.where(df["any_competitor_promo_flag"] == 1, "promo", "no_promo")
df["day_type"] = np.where(df["weekend_flag"] == 1, "weekend", "weekday")
SEGMENT_COLUMNS = ["region_id", "product_id", "category", "income_tier",
                   "competitor_promo_day", "day_type"]

window = df[df["analysis_period"] == "treatment-period"]
rows = []
for seg in SEGMENT_COLUMNS:
    for value, g in df.groupby(seg):
        w = window[window[seg] == value]
        treated = int((w[TREATMENT] == 1).sum())
        control = int((w[TREATMENT] == 0).sum())
        treated_regions = int(w.loc[w[TREATMENT] == 1, "region_id"].nunique())
        control_regions = int(w.loc[w[TREATMENT] == 0, "region_id"].nunique())
        miss = float(g[COVARIATES + [OUTCOME]].isna().mean().max())
        flags = []
        if treated == 0 or control == 0:
            flags.append("NO_SUPPORT")
        else:
            if treated < MIN_ROWS or control < MIN_ROWS:
                flags.append("SMALL")
            if treated_regions < MIN_TREATED_REGIONS:
                flags.append("SINGLE_TREATED_REGION")
        if miss > 0.05:
            flags.append("HIGH_MISSING")
        rows.append({"segment_type": seg, "segment": value, "rows_total": len(g),
                     "treated_rows_window": treated, "control_rows_window": control,
                     "treated_regions": treated_regions, "control_regions": control_regions,
                     "max_covariate_missing": round(miss, 4),
                     "flags": ";".join(flags) if flags else "OK"})
out = pd.DataFrame(rows)
out.to_csv(REPORTS / "week3_day3_subgroup_support.csv", index=False)
flagged = out[out["flags"] != "OK"]
flagged.to_csv(REPORTS / "week3_day3_flagged_segments.csv", index=False)

# ---------- Leakage checks on the segment definitions ----------
checks = []
used = [c for c in SEGMENT_COLUMNS if c in FORBIDDEN]
checks.append(("segment_uses_forbidden_variable", used or "none", "FAIL" if used else "PASS"))
# region, product, category and income tier must not change over time for the same unit
for seg, unit in [("category", "product_id"), ("income_tier", "region_id")]:
    changing = int((df.groupby(unit)[seg].nunique() > 1).sum())
    checks.append((f"{seg}_constant_within_{unit}", changing, "PASS" if changing == 0 else "FAIL"))
# segments must not be built from the outcome, treatment or banned variables
SOURCES = ["region_id", "product_id", "category", "region_income_index",
           "any_competitor_promo_flag", "weekend_flag"]
bad_src = [c for c in SOURCES if c in FORBIDDEN or c in (OUTCOME, TREATMENT)]
checks.append(("segment_source_columns_allowed", bad_src or "none", "FAIL" if bad_src else "PASS"))
checks = pd.DataFrame(checks, columns=["check", "value", "status"])
checks.to_csv(REPORTS / "week3_day3_segment_leakage_checks.csv", index=False)

# ---------- Report ----------
counts = out["flags"].apply(lambda f: f.split(";")[0]).value_counts().to_dict()
lines = ["# Week 3 Day 3: Subgroup Support Report\n",
         f"Thresholds: at least **{MIN_ROWS}** treated and **{MIN_ROWS}** control rows in the treatment window; "
         f"at least **{MIN_TREATED_REGIONS}** treated regions.\n",
         f"Segments checked: **{len(out)}**. Flag summary (first flag): {counts}\n",
         "| Segment type | Segment | Treated rows | Control rows | Treated regions | Flags |",
         "|---|---|---|---|---|---|"]
for r in out.itertuples():
    lines.append(f"| {r.segment_type} | {r.segment} | {r.treated_rows_window} | {r.control_rows_window} | "
                 f"{r.treated_regions} | {r.flags} |")
lines += ["", "## Leakage checks\n"] + [f"- {r.check}: {r.value} ({r.status})" for r in checks.itertuples()]
lines += ["", "## Interpretation\n",
          "- **Region segments:** each region is either fully treated or fully control, so no region has both arms. "
          "A region-level CATE cannot be compared within the region.",
          "- **Single treated region:** where only R01 or R04 supplies treated rows, the segment effect rests on one region.",
          "- **Only 2 treated regions:** even unflagged segments rest on R01 and R04, so uncertainty must allow for clustering by region.",
          "- **Competitor promo day** comes from competitor data and could react to the treatment; treat that segment with caution.",
          "- Report only segments that are not flagged, and show uncertainty for all of them."]
save_md("week3_day3_subgroup_support_report.md", lines)

print(out.to_string(index=False))
print("\nLeakage checks:\n", checks.to_string(index=False))
print("\nFlag summary:", counts)