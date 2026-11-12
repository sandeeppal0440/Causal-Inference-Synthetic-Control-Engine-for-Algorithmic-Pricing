"""Week 4 Day 4: ATE/CATE QA (subgroup counts, intervals, unstable segments, multiple comparisons)."""
import numpy as np
import pandas as pd
from qa_common import (MIN_ROWS, CONTRACTS, OWNERS, REPORTS, find_input, load_analysis_frame,
                       segment_support, save_md, row)

OVERALL = {"ate", "overall", "all"}   # segment_type values that mean the pooled effect


def bonferroni(n_tests, alpha=0.05):
    """Adjusted significance level and confidence level for n simultaneous segment estimates."""
    n = max(int(n_tests), 1)
    return alpha / n, 1 - alpha / n


def check_effects(effects, support, name="effects table"):
    out = []
    miss = [c for c in CONTRACTS["effects"] if c not in effects.columns]
    out.append(row("required_columns", name, miss or "all present", "FAIL" if miss else "PASS",
                   "Columns required by the data contract"))
    if miss:
        return out
    segs = effects[~effects["segment_type"].astype(str).str.lower().isin(OVERALL)]

    dup = int(effects.duplicated(["segment_type", "segment"]).sum())
    out.append(row("duplicate_segments", name, dup, "PASS" if dup == 0 else "FAIL", "One row per segment"))

    no_ci = int(effects[["ci_lower", "ci_upper"]].isna().any(axis=1).sum())
    out.append(row("missing_intervals", name, no_ci, "PASS" if no_ci == 0 else "FAIL",
                   "Every displayed estimate needs a confidence interval"))

    has_ci = effects.dropna(subset=["ci_lower", "ci_upper", "estimate"])
    bad_order = int((has_ci["ci_lower"] >= has_ci["ci_upper"]).sum())
    out.append(row("interval_lower_below_upper", name, bad_order, "PASS" if bad_order == 0 else "FAIL",
                   "ci_lower must be below ci_upper"))
    outside = int(((has_ci["estimate"] < has_ci["ci_lower"]) | (has_ci["estimate"] > has_ci["ci_upper"])).sum())
    out.append(row("estimate_inside_interval", name, outside, "PASS" if outside == 0 else "FAIL",
                   "The point estimate must lie inside its interval"))

    no_unit = int(effects["unit"].isna().sum() + (effects["unit"].astype(str).str.strip() == "").sum())
    out.append(row("units_stated", name, no_unit, "PASS" if no_unit == 0 else "FAIL",
                   "Every estimate must state its unit"))

    n_missing = int(effects[["n_treated", "n_control"]].isna().any(axis=1).sum())
    out.append(row("sample_counts_present", name, n_missing, "PASS" if n_missing == 0 else "FAIL",
                   "n_treated and n_control required"))
    small = int(((effects["n_treated"] < MIN_ROWS) | (effects["n_control"] < MIN_ROWS)).sum())
    out.append(row("small_samples", name, small, "PASS" if small == 0 else "WARN",
                   f"Fewer than {MIN_ROWS} treated or control rows"))

    flagged = support.set_index(["segment_type", "segment"])["flags"]
    shown = effects.set_index(["segment_type", "segment"]).index
    unsupported = [k for k in shown if k in flagged.index and "NO_SUPPORT" in flagged[k]]
    weak = [k for k in shown if k in flagged.index and flagged[k] not in ("OK",) and "NO_SUPPORT" not in flagged[k]]
    out.append(row("unsupported_segments_displayed", name, [f"{a}={b}" for a, b in unsupported] or "none",
                   "FAIL" if unsupported else "PASS", "Segments with no treated or no control rows must not be shown"))
    out.append(row("weak_support_segments_displayed", name, [f"{a}={b}" for a, b in weak] or "none",
                   "WARN" if weak else "PASS", "Small or single-treated-region segments need a caution label"))

    width = (has_ci["ci_upper"] - has_ci["ci_lower"]).abs()
    unstable = int((width > 2 * has_ci["estimate"].abs()).sum())
    out.append(row("unstable_segments", name, unstable, "PASS" if unstable == 0 else "WARN",
                   "Interval wider than twice the estimate: effect is imprecise"))
    spans_zero = int(((has_ci["ci_lower"] <= 0) & (has_ci["ci_upper"] >= 0)).sum())
    out.append(row("intervals_including_zero", name, spans_zero, "PASS" if spans_zero == 0 else "WARN",
                   "Effect not distinguishable from zero: do not describe it as an increase or decrease"))

    n_seg = len(segs)
    if n_seg > 1:
        a_adj, level = bonferroni(n_seg)
        out.append(row("multiple_comparisons", name, f"{n_seg} segments; adjusted level {level:.2%}",
                       "WARN", f"Unadjusted 95% intervals over {n_seg} segments overstate certainty "
                               f"(Bonferroni alpha {a_adj:.4f}); label segment results exploratory"))
    return out


def compare_displayed_to_source(displayed, source, tol=0.01):
    """Values shown in the app against the approved effects table."""
    out = []
    keys = ["segment_type", "segment"]
    m = displayed.merge(source, on=keys, how="left", suffixes=("_shown", "_source"), indicator=True)
    not_found = int((m["_merge"] == "left_only").sum())
    out.append(row("displayed_segments_in_source", "app vs source", not_found,
                   "PASS" if not_found == 0 else "FAIL", "Every displayed segment exists in the approved table"))
    both = m[m["_merge"] == "both"]
    for col in ["estimate", "ci_lower", "ci_upper"]:
        bad = int(((both[f"{col}_shown"] - both[f"{col}_source"]).abs() > tol).sum())
        out.append(row(f"displayed_{col}_matches_source", "app vs source", bad,
                       "PASS" if bad == 0 else "FAIL", f"Differences above {tol} flagged"))
    return out


if __name__ == "__main__":
    df = load_analysis_frame()
    support = segment_support(df)
    support.to_csv(REPORTS / "week4_day4_segment_support.csv", index=False)
    testable = support[support["flags"] == "OK"]
    a_adj, level = bonferroni(len(testable))

    results = [
        row("segments_predefined", "support table", len(support), "INFO", "Segments fixed before looking at effects"),
        row("segments_with_full_support", "support table", f"{len(testable)} of {len(support)}",
            "WARN" if len(testable) < len(support) else "PASS", "Only these may show a segment-level effect"),
        row("multiple_comparison_level", "support table",
            f"{level:.2%} intervals for {len(testable)} segments (alpha {a_adj:.4f})", "INFO",
            "Bonferroni-adjusted level if all supported segments are reported together"),
        row("estimates_rest_on_two_treated_regions", "support table", "R01 and R04", "WARN",
            "Segment effects share the same 2 treated regions, so they are not independent"),
    ]
    path = find_input("effects")
    scope = f"effects table ({OWNERS['effects']})"
    if path is None:
        results.append(row("file_delivered", scope, "not found", "PENDING",
                           "Run again when the ATE/CATE table arrives"))
        effects = None
    else:
        effects = pd.read_csv(path)
        results += check_effects(effects, support, scope)
    shown_path = find_input("displayed_estimates")
    if shown_path is None:
        results.append(row("file_delivered", f"displayed estimates ({OWNERS['displayed_estimates']})", "not found",
                           "PENDING", "Run again when the app's displayed values are exported"))
    elif effects is not None:
        results += compare_displayed_to_source(pd.read_csv(shown_path), effects)

    out = pd.DataFrame(results)
    out.to_csv(REPORTS / "week4_day4_effects_qa.csv", index=False)
    counts = out["status"].value_counts().to_dict()
    lines = ["# Week 4 Day 4: ATE/CATE QA Checklist\n", f"Results: {counts}\n",
             "## Checks\n", "| Check | Scope | Result | Status | Rule |", "|---|---|---|---|---|"]
    for r in out.itertuples():
        lines.append(f"| {r.check} | {r.scope} | {r.value} | {r.status} | {r.rule} |")
    lines += ["", "## Segment support\n", "| Segment type | Segment | Treated rows | Control rows | Treated regions | Flags |",
              "|---|---|---|---|---|---|"]
    for r in support.itertuples():
        lines.append(f"| {r.segment_type} | {r.segment} | {r.treated_rows} | {r.control_rows} | {r.treated_regions} | {r.flags} |")
    lines += ["", "## Cautions for the report\n",
              "- Show a segment effect only when the segment has full support (no NO_SUPPORT, SMALL or SINGLE_TREATED_REGION flag).",
              "- Label segment-level results exploratory and report adjusted intervals when many segments are shown.",
              "- Do not describe an interval that includes zero as an increase or decrease."]
    save_md("week4_day4_effects_qa_checklist.md", lines)
    print(out[["check", "scope", "value", "status"]].to_string(index=False))
    print("\nStatus counts:", counts)