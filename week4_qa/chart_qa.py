"""Week 4 Day 3: chart QA (date alignment, missing periods, duplicates, units, plotted vs source)."""
import numpy as np
import pandas as pd
from qa_common import (OUTCOME, DATA_START, DATA_END, INTERVENTION_START, REVENUE_TOL, OWNERS,
                       REPORTS, find_input, load_analysis_frame, save_md, row)

TREATED_UNITS = ("R01", "R04")


def build_actual_series(df, regions=TREATED_UNITS):
    """Daily actual revenue for the treated regions, straight from the source panel."""
    s = df[df["region_id"].isin(regions)].groupby("analysis_date")[OUTCOME].sum().reset_index()
    s.columns = ["date", "actual_revenue"]
    s["unit_id"] = "treated_" + "_".join(regions)
    return s


def source_by_unit(df):
    """Source revenue by date for every region and for the treated group."""
    reg = (df.groupby(["analysis_date", "region_id"])[OUTCOME].sum().reset_index()
           .rename(columns={"analysis_date": "date", "region_id": "unit_id", OUTCOME: "source_revenue"}))
    treated = build_actual_series(df).rename(columns={"actual_revenue": "source_revenue"})
    return pd.concat([reg, treated], ignore_index=True)[["date", "unit_id", "source_revenue"]]


def _norm_period(value):
    return "pre" if str(value).strip().lower().startswith("pre") else "post"


def check_series(chart, name):
    """Checks that apply to any chart table (reference or Mohamed's counterfactual export)."""
    out = []
    need = ["date", "unit_id", "actual_revenue"]
    miss = [c for c in need if c not in chart.columns]
    out.append(row("required_chart_columns", name, miss or "all present", "FAIL" if miss else "PASS",
                   "date, unit_id and actual_revenue must exist"))
    if miss:
        return out
    d = pd.to_datetime(chart["date"], errors="coerce")
    out.append(row("invalid_dates", name, int(d.isna().sum()), "PASS" if d.notna().all() else "FAIL",
                   "All dates must parse"))
    dup = int(chart.assign(_d=d).duplicated(["_d", "unit_id"]).sum())
    out.append(row("duplicate_points", name, dup, "PASS" if dup == 0 else "FAIL",
                   "One point per date and unit"))
    gaps = []
    for unit, g in chart.assign(_d=d).groupby("unit_id"):
        days = pd.date_range(g["_d"].min(), g["_d"].max())
        gaps.append(len(days.difference(g["_d"].dropna().unique())))
    out.append(row("missing_periods", name, int(sum(gaps)), "PASS" if sum(gaps) == 0 else "FAIL",
                   "No skipped days between the first and last date of each unit"))
    covers = d.min() <= pd.Timestamp(DATA_START) and d.max() >= pd.Timestamp(DATA_END)
    out.append(row("covers_full_window", name, f"{d.min().date()} to {d.max().date()}",
                   "PASS" if covers else "WARN", f"Expected {DATA_START} to {DATA_END}"))
    for col in [c for c in ["actual_revenue", "synthetic_revenue"] if c in chart.columns]:
        bad = int((pd.to_numeric(chart[col], errors="coerce").fillna(-1) <= 0).sum())
        out.append(row(f"non_positive_{col}", name, bad, "PASS" if bad == 0 else "FAIL",
                       "Revenue values must be above zero"))
    if {"synthetic_revenue", "gap"} <= set(chart.columns):
        diff = (chart["actual_revenue"] - chart["synthetic_revenue"] - chart["gap"]).abs()
        bad = int((diff > REVENUE_TOL).sum())
        out.append(row("gap_equals_actual_minus_synthetic", name, bad, "PASS" if bad == 0 else "FAIL",
                       "gap = actual_revenue - synthetic_revenue"))
    if {"gap", "cumulative_gap"} <= set(chart.columns):
        bad = 0
        for unit, g in chart.assign(_d=d).sort_values("_d").groupby("unit_id"):
            step = g["cumulative_gap"].diff().iloc[1:] - g["gap"].iloc[1:]
            bad += int((step.abs() > REVENUE_TOL).sum())
        out.append(row("cumulative_gap_reconciles", name, bad, "PASS" if bad == 0 else "FAIL",
                       "Each cumulative_gap step equals that day's gap"))
    if "period" in chart.columns:
        expected = np.where(d < pd.Timestamp(INTERVENTION_START), "pre", "post")
        bad = int((chart["period"].map(_norm_period).values != expected).sum())
        out.append(row("period_labels_match_dates", name, bad, "PASS" if bad == 0 else "FAIL",
                       f"Dates before {INTERVENTION_START} are pre, others post"))
    return out


def compare_to_source(chart, source, name, tol=0.01):
    """Plotted actual values against the source table (same date and unit)."""
    out = []
    c = chart.assign(date=pd.to_datetime(chart["date"], errors="coerce").dt.strftime("%Y-%m-%d"))
    s = source.assign(date=pd.to_datetime(source["date"]).dt.strftime("%Y-%m-%d"))
    m = c.merge(s, on=["date", "unit_id"], how="left")
    unmatched = int(m["source_revenue"].isna().sum())
    out.append(row("chart_points_found_in_source", name, f"{unmatched} unmatched of {len(m)}",
                   "PASS" if unmatched == 0 else "FAIL", "Every plotted point exists in the source table"))
    m = m.dropna(subset=["source_revenue"])
    if len(m):
        ratio = float((m["actual_revenue"] / m["source_revenue"]).median())
        if abs(ratio - 1) <= 0.001:
            status, note = "PASS", "same units"
        elif 900 <= ratio <= 1100 or 0.0009 <= ratio <= 0.0011:
            status, note = "FAIL", "values differ by about 1000x (thousands vs units?)"
        else:
            status, note = "WARN", "values differ in scale"
        out.append(row("units_match_source", name, f"median ratio {ratio:.4f}", status, note))
        bad = int(((m["actual_revenue"] - m["source_revenue"]).abs() > tol).sum())
        out.append(row("plotted_values_match_source", name, f"{bad} mismatched of {len(m)}",
                       "PASS" if bad == 0 else "FAIL", f"Differences above {tol} flagged"))
    return out


if __name__ == "__main__":
    df = load_analysis_frame()
    source = source_by_unit(df)
    results = []

    ref = build_actual_series(df)
    results += check_series(ref, "reference actual series (panel)")
    results += compare_to_source(ref, source, "reference actual series (panel)")

    # Product-level series: every region + product should have a point for every day
    expected = pd.MultiIndex.from_product([sorted(df["region_id"].unique()), sorted(df["product_id"].unique()),
                                           pd.date_range(DATA_START, DATA_END)])
    have = pd.MultiIndex.from_frame(pd.DataFrame({"r": df["region_id"], "p": df["product_id"],
                                                  "d": pd.to_datetime(df["analysis_date"])}))
    gap_points = expected.difference(have)
    results.append(row("product_region_series_gaps", "product-level charts", f"{len(gap_points)} missing points",
                       "WARN" if len(gap_points) else "PASS",
                       "A chart for the affected region + product will show a gap: " +
                       "; ".join(f"{r}/{p}/{d.date()}" for r, p, d in gap_points)))

    path = find_input("counterfactual")
    scope = f"counterfactual export ({OWNERS['counterfactual']})"
    if path is None:
        results.append(row("file_delivered", scope, "not found", "PENDING",
                           "Run again when the actual-vs-synthetic export arrives"))
    else:
        cf = pd.read_csv(path)
        results += check_series(cf, scope)
        results += compare_to_source(cf, source, scope)

    out = pd.DataFrame(results)
    out.to_csv(REPORTS / "week4_day3_chart_qa_results.csv", index=False)
    log = out[out["status"].isin(["WARN", "FAIL", "PENDING"])].copy()
    log.insert(0, "issue_id", [f"C{i:02d}" for i in range(1, len(log) + 1)])
    log["owner"] = np.where(log["scope"].str.contains("counterfactual"), OWNERS["counterfactual"], "Nandini Ashok Bhole")
    log.to_csv(REPORTS / "week4_day3_chart_issue_log.csv", index=False)

    counts = out["status"].value_counts().to_dict()
    lines = ["# Week 4 Day 3: Chart QA Results\n", f"Results: {counts}\n",
             "| Check | Scope | Result | Status | Rule |", "|---|---|---|---|---|"]
    for r in out.itertuples():
        lines.append(f"| {r.check} | {r.scope} | {r.value} | {r.status} | {r.rule} |")
    lines += ["", "## Issue log\n", "| ID | Check | Status | Owner |", "|---|---|---|---|"]
    for r in log.itertuples():
        lines.append(f"| {r.issue_id} | {r.check} | {r.status} | {r.owner} |")
    lines += ["", "The reference series is built from the source panel to test the checks. "
              "The real actual-vs-synthetic export is checked as soon as it is delivered."]
    save_md("week4_day3_chart_qa_report.md", lines)
    print(out[["check", "scope", "value", "status"]].to_string(index=False))
    print("\nStatus counts:", counts)