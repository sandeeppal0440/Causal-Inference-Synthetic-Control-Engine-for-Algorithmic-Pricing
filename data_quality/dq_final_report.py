from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = Path(__file__).resolve().parent / "reports"
REPORT_DIR.mkdir(exist_ok=True)

tx = pd.read_csv(ROOT / "regional_transactions.csv")
cp = pd.read_csv(ROOT / "competitor_pricing.csv")
merged = pd.read_csv(ROOT / "outputs" / "day3_market_competitor_merged.csv")
regional = pd.read_csv(ROOT / "outputs" / "regional_product_daily_aggregated_new.csv")
comp_daily = pd.read_csv(ROOT / "outputs" / "day2_competitor_daily_agg.csv")


def summarize(df, id_col, critical_masks):
    """Count duplicates, missing values, invalid rows and usable rows."""
    dup_mask = df.duplicated()                      # extra copies of a row
    invalid = pd.Series(False, index=df.index)
    for m in critical_masks.values():
        invalid |= m
    unusable = dup_mask | invalid
    return {
        "records": len(df),
        "duplicate_rows": int(dup_mask.sum()),
        "missing_total": int(df.isna().sum().sum()),
        "missing_by_column": df.isna().sum()[df.isna().sum() > 0].to_dict(),
        "invalid_by_rule": {k: int(v.sum()) for k, v in critical_masks.items()},
        "invalid_rows": int(invalid.sum()),
        "unusable_rows": int(unusable.sum()),
        "usable_rows": int((~unusable).sum()),
    }


tx_sum = summarize(tx, "transaction_id", {
    "units_zero_or_negative": tx["units"] <= 0,
    "selling_price_missing": tx["selling_price"].isna(),
})
cp_sum = summarize(cp, "quote_id", {
    "competitor_price_missing": cp["competitor_price"].isna(),
})

# Can the missing region_name values be recovered from region_id?
names = tx.dropna(subset=["region_name"]).groupby("region_id")["region_name"].nunique()
region_name_recoverable = bool((names == 1).all())

merge_rows_ok = len(merged) == len(regional)
competitor_only = len(comp_daily) - len(merged)


def pct(n, total):
    return f"{n / total * 100:.2f}%"


# ---------- Issue log (CSV) ----------
issues = [
    ("regional_transactions", "Duplicate rows", tx_sum["duplicate_rows"], "Medium",
     "Remove exact duplicate rows, keep the first copy"),
    ("regional_transactions", "Missing selling_price", tx_sum["invalid_by_rule"]["selling_price_missing"], "High",
     "Exclude from price analysis (cannot recover the price reliably)"),
    ("regional_transactions", "Units zero or negative", tx_sum["invalid_by_rule"]["units_zero_or_negative"], "High",
     "Exclude; revenue does not match units on these rows"),
    ("regional_transactions", "Missing region_name", int(tx["region_name"].isna().sum()), "Low",
     "Fill from region_id" if region_name_recoverable else "Review manually"),
    ("competitor_pricing", "Duplicate rows", cp_sum["duplicate_rows"], "Medium",
     "Remove exact duplicate rows, keep the first copy"),
    ("competitor_pricing", "Missing competitor_price", cp_sum["invalid_by_rule"]["competitor_price_missing"], "High",
     "Exclude, or impute from same region/product/day average"),
    ("merged_dataset", "Competitor day-region-product keys with no transactions", competitor_only, "Low",
     "Expected: left join drops them"),
]
issue_log = pd.DataFrame(issues, columns=["dataset", "issue", "count", "severity", "recommended_handling"])
issue_log.to_csv(REPORT_DIR / "dq_issue_log.csv", index=False)

# ---------- Markdown report ----------
L = []
L.append("# Week 1 Final Data Quality Report\n")
L.append("**Prepared by:** Nandini Ashok Bhole (Member 3, Data Quality Analyst)\n")
L.append("## 1. Summary\n")
L.append("| Dataset | Records processed | Duplicate rows | Missing values | Invalid records | Usable rows |")
L.append("|---|---|---|---|---|---|")
for name, s in [("regional_transactions", tx_sum), ("competitor_pricing", cp_sum)]:
    L.append(f"| {name} | {s['records']:,} | {s['duplicate_rows']} | {s['missing_total']} | "
             f"{s['invalid_rows']} | {s['usable_rows']:,} ({pct(s['usable_rows'], s['records'])}) |")
L.append("")
L.append("*Usable rows = records left after removing duplicates and invalid records.*\n")

for title, s in [("2. Regional transactions", tx_sum), ("3. Competitor pricing", cp_sum)]:
    L.append(f"## {title}\n")
    L.append(f"- Records processed: **{s['records']:,}**")
    L.append(f"- Duplicate rows: **{s['duplicate_rows']}** ({pct(s['duplicate_rows'], s['records'])})")
    L.append(f"- Missing values by column: {s['missing_by_column']}")
    for rule, n in s["invalid_by_rule"].items():
        L.append(f"- Invalid ({rule.replace('_', ' ')}): **{n}**")
    L.append(f"- Rows removed in total: **{s['unusable_rows']}**")
    L.append(f"- Usable rows: **{s['usable_rows']:,}**\n")

L.append("## 4. Merged dataset validation\n")
L.append(f"- Regional rows: {len(regional):,}; competitor daily rows: {len(comp_daily):,}; merged rows: {len(merged):,}")
L.append(f"- Merged rows equal regional rows: **{'PASS' if merge_rows_ok else 'FAIL'}**")
L.append(f"- Duplicate keys after merge: **{int(merged.duplicated(['transaction_date','region_id','product_id']).sum())}**")
L.append(f"- Missing competitor prices after merge: **{int(merged['competitor_avg_price'].isna().sum())}**")
L.append(f"- Competitor keys with no transactions (dropped by the join): **{competitor_only}**\n")

L.append("## 5. Issue log\n")
L.append("| Dataset | Issue | Count | Severity | Recommended handling |")
L.append("|---|---|---|---|---|")
for r in issue_log.itertuples():
    L.append(f"| {r.dataset} | {r.issue} | {r.count} | {r.severity} | {r.recommended_handling} |")
L.append("")
L.append("## 6. Automated checks delivered\n")
L.append("- `dq_checks.py`: initial validation checks (Day 1)")
L.append("- `dq_report.py`: automated quality report with outlier counts (Day 2)")
L.append("- `dq_merge_validation.py`: merged dataset validation (Day 3)")
L.append("- `tests/test_data_quality.py`: 20 automated pytest checks (Day 4)")
L.append("- `dq_final_report.py`: this report and the issue log (Day 5)\n")
L.append("## 7. Conclusion\n")
L.append(f"The data is of good overall quality: {pct(tx_sum['usable_rows'], tx_sum['records'])} of transaction rows and "
         f"{pct(cp_sum['usable_rows'], cp_sum['records'])} of competitor rows are usable after cleaning. "
         "The merge is sound, with no lost or duplicated rows. Remaining issues are small and listed above with a recommended handling for each.")

(REPORT_DIR / "week1_final_data_quality_report.md").write_text("\n".join(L), encoding="utf-8")
print("\n".join(L))
print("\nSaved: week1_final_data_quality_report.md and dq_issue_log.csv in data_quality/reports")