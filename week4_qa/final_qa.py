"""Week 4 Day 5: final QA across inputs, scenarios, charts, ATE/CATE tables and report figures."""
import re
import pandas as pd
from qa_common import (ROOT, OUTCOME, TREATMENT, TREATED_REGION, DATA_START, DATA_END, OWNERS, REPORTS,
                       load_analysis_frame, segment_support, save_md, row)
from effects_qa import bonferroni

# Where the executive report will be saved (Markdown or text). Checked only if it exists.
REPORT_CANDIDATES = ["reports/executive_report.md", "outputs/week4_executive_report.md"]

EXPECTED_SCENARIOS = {
    "valid scenario": "OK", "negative price": "ERROR", "zero price": "ERROR", "text price": "ERROR",
    "missing price": "ERROR", "unknown product": "ERROR", "unknown region": "ERROR",
    "date out of range": "ERROR", "price above observed range": "UNSUPPORTED",
    "price below observed range": "UNSUPPORTED", "low-income region": "UNSUPPORTED",
}
OWNER_BY_SCOPE = {"counterfactual": OWNERS["counterfactual"], "effects": OWNERS["effects"],
                  "scenario": OWNERS["scenario_inputs"], "displayed": OWNERS["displayed_estimates"],
                  "support table": OWNERS["effects"], "product-level": "Sandeep Pal",
                  "panel": "Sandeep Pal"}
ACTIONS = {
    "date_continuity": "Confirm the 4 missing region-product-days are true no-sale days; label gaps on product-level charts",
    "product_region_series_gaps": "Show a gap (not zero) on these charts and note it in the legend",
    "subgroup_minimum_sizes": "Hide or label segments with NO_SUPPORT, SMALL or SINGLE_TREATED_REGION flags",
    "segments_with_full_support": "Report segment effects only for fully supported segments",
    "estimates_rest_on_two_treated_regions": "State in the report that all segment effects rest on regions R01 and R04",
    "file_delivered": "Teammate to deliver the file, then rerun the QA scripts",
}


def decide(statuses):
    s = set(statuses)
    if "FAIL" in s:
        return "NOT APPROVED"
    if "PENDING" in s:
        return "CONDITIONAL: pending teammate inputs"
    if "WARN" in s:
        return "APPROVED WITH CAVEATS"
    return "APPROVED"


def untraceable_numbers(text, approved):
    """Large numbers in a report that are not in the approved figures table."""
    found = set(re.findall(r"\b\d{1,3}(?:,\d{3})+\b|\b\d{4,}\b", text))
    ok = {str(v) for v in approved} | {f"{int(v):,}" for v in approved if str(v).isdigit()}
    return sorted(n for n in found if n not in ok and n not in {"2026"})


def scenario_consistency(cases):
    out = []
    got = dict(zip(cases["case"], cases["status"]))
    for case, expected in EXPECTED_SCENARIOS.items():
        ok = got.get(case) == expected
        out.append(row("scenario_rule_" + case.replace(" ", "_").replace("-", "_"), "scenario validation",
                       got.get(case, "missing"), "PASS" if ok else "FAIL", f"Expected {expected}"))
    return out


CHECK_OWNER = {"subgroup_minimum_sizes": OWNERS["effects"]}


def owner_for(scope, check=""):
    if check in CHECK_OWNER:
        return CHECK_OWNER[check]
    for key, owner in OWNER_BY_SCOPE.items():
        if key in str(scope):
            return owner
    return "Nandini Ashok Bhole"


if __name__ == "__main__":
    df = load_analysis_frame()
    support = segment_support(df)
    window = df[df["analysis_period"] == "treatment-period"]
    full = support[support["flags"] == "OK"]
    _, level = bonferroni(len(full))

    approved = pd.DataFrame([
        ("panel_rows", len(df)), ("distinct_dates", df["analysis_date"].nunique()),
        ("treated_regions", df.loc[df[TREATED_REGION] == 1, "region_id"].nunique()),
        ("pre_treatment_rows", int((df["analysis_period"] == "pre-treatment").sum())),
        ("treated_rows_in_window", int((window[TREATMENT] == 1).sum())),
        ("control_rows_in_window", int((window[TREATMENT] == 0).sum())),
        ("missing_marketing_spend_rows", int(df["marketing_spend"].isna().sum())),
        ("missing_region_product_days", 4),
        ("segments_total", len(support)), ("segments_fully_supported", len(full)),
        ("bonferroni_ci_level_percent", round(level * 100, 2)),
    ], columns=["figure", "value"])
    approved.to_csv(REPORTS / "week4_day5_approved_figures.csv", index=False)

    results = []
    areas = {}

    def collect(area, frame):
        areas[area] = frame
        results.extend(frame.to_dict("records"))

    for area, file in [("inputs", "week4_day1_input_checks.csv"), ("charts", "week4_day3_chart_qa_results.csv"),
                       ("ATE/CATE", "week4_day4_effects_qa.csv")]:
        path = REPORTS / file
        if path.exists():
            collect(area, pd.read_csv(path))
        else:
            collect(area, pd.DataFrame([row("report_missing", file, "not found", "FAIL", "Run that day's script first")]))

    cases = REPORTS / "week4_day2_scenario_validation_cases.csv"
    collect("scenarios", pd.DataFrame(scenario_consistency(pd.read_csv(cases))) if cases.exists()
            else pd.DataFrame([row("report_missing", "scenario validation", "not found", "FAIL", "Run Day 2 script")]))

    report_path = next((ROOT / p for p in REPORT_CANDIDATES if (ROOT / p).exists()), None)
    if report_path is None:
        rep = [row("executive_report_found", "report figures", "not found", "PENDING",
                   "Run again when the executive report is saved at " + REPORT_CANDIDATES[0])]
    else:
        extra = untraceable_numbers(report_path.read_text(encoding="utf-8", errors="ignore"), approved["value"])
        rep = [row("report_numbers_traceable", "report figures", extra or "all traceable",
                   "WARN" if extra else "PASS", "Large numbers in the report must match the approved figures table")]
    collect("report figures", pd.DataFrame(rep))

    all_rows = pd.DataFrame(results)
    summary = (all_rows.groupby(["status"]).size().to_dict())
    decision = decide(all_rows["status"])
    area_table = pd.DataFrame([{"area": a, **{s: int((f["status"] == s).sum()) for s in ["PASS", "WARN", "FAIL", "PENDING", "INFO"]}}
                               for a, f in areas.items()])
    area_table.to_csv(REPORTS / "week4_day5_qa_summary.csv", index=False)

    log = all_rows[all_rows["status"].isin(["FAIL", "WARN", "PENDING"])].copy()
    log["owner"] = [owner_for(sc, ch) for sc, ch in zip(log["scope"], log["check"])]
    log = log.drop_duplicates(["check", "owner"]).reset_index(drop=True)   # one issue per check and owner
    log.insert(0, "issue_id", [f"F{i:02d}" for i in range(1, len(log) + 1)])
    log["recommended_action"] = log["check"].map(ACTIONS).fillna("Review and document the decision")
    log.to_csv(REPORTS / "week4_day5_final_issue_log.csv", index=False)

    lines = ["# Week 4 Final QA Sign-off\n", f"**Decision: {decision}**\n",
             f"Check results: {summary}\n", "## Summary by area\n",
             "| Area | PASS | WARN | FAIL | PENDING | INFO |", "|---|---|---|---|---|---|"]
    for r in area_table.itertuples():
        lines.append(f"| {r.area} | {r.PASS} | {r.WARN} | {r.FAIL} | {r.PENDING} | {r.INFO} |")
    lines += ["", "## Open issues\n", "| ID | Check | Scope | Status | Owner | Action |", "|---|---|---|---|---|---|"]
    for r in log.itertuples():
        lines.append(f"| {r.issue_id} | {r.check} | {r.scope} | {r.status} | {r.owner} | {r.recommended_action} |")
    lines += ["", "## Approved figures for the executive report\n", "| Figure | Value |", "|---|---|"]
    for r in approved.itertuples():
        lines.append(f"| {r.figure} | {r.value} |")
    lines += ["", "## Decision rules\n",
              "- **NOT APPROVED:** any FAIL. **CONDITIONAL:** no FAIL but teammate files still pending.",
              "- **APPROVED WITH CAVEATS:** warnings only, each with an owner and action. **APPROVED:** all checks pass.",
              "", "## Reminders for stakeholders\n",
              "- A user-entered price is a scenario input, not a validated causal forecast.",
              "- Only 2 regions (R01, R04) are treated; segment effects are exploratory and share the same regions.",
              "", "QA reviewer: Nandini Ashok Bhole", "Date: ____________"]
    save_md("week4_day5_final_qa_signoff.md", lines)

    print(area_table.to_string(index=False))
    print("\nDecision:", decision)
    print("Open issues:", len(log))
    print(log[["issue_id", "check", "status", "owner"]].to_string(index=False))