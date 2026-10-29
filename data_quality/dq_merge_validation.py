from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = Path(__file__).resolve().parent / "reports"
REPORT_DIR.mkdir(exist_ok=True)

KEYS = ["transaction_date", "region_id", "product_id"]

regional = pd.read_csv(ROOT / "outputs" / "regional_product_daily_aggregated_new.csv")
competitor = pd.read_csv(ROOT / "outputs" / "day2_competitor_daily_agg.csv")
competitor = competitor.rename(columns={"quote_date": "transaction_date"})
merged = pd.read_csv(ROOT / "outputs" / "day3_market_competitor_merged.csv")

results = []


def record(check, value, status, note=""):
    results.append({"check": check, "value": value, "status": status, "note": note})


# 1. Row count changes
record("regional_rows", len(regional), "INFO")
record("competitor_rows", len(competitor), "INFO")
record("merged_rows", len(merged), "INFO")
record("merged_rows_equal_regional_rows", len(merged) == len(regional),
       "PASS" if len(merged) == len(regional) else "FAIL",
       "A left join must not add or lose transaction rows")

# 2. Duplicates created by the join
dup_keys = int(merged.duplicated(subset=KEYS).sum())
record("duplicate_keys_after_merge", dup_keys, "PASS" if dup_keys == 0 else "FAIL",
       "Each date + region + product should appear once")

# 3. Missing competitor prices
missing_price = int(merged["competitor_avg_price"].isna().sum())
pct = round(missing_price / len(merged) * 100, 2)
record("missing_competitor_avg_price", missing_price,
       "PASS" if missing_price == 0 else "WARN", f"{pct}% of merged rows")

status_counts = merged["competitor_merge_status"].value_counts().to_dict()
record("merge_status_counts", str(status_counts), "INFO")

# 4. Unmatched keys in each direction
reg_keys = regional[KEYS].drop_duplicates()
comp_keys = competitor[KEYS].drop_duplicates()
comp_only = comp_keys.merge(reg_keys, on=KEYS, how="left", indicator=True)
comp_only = comp_only[comp_only["_merge"] == "left_only"].drop(columns="_merge")
reg_only = reg_keys.merge(comp_keys, on=KEYS, how="left", indicator=True)
reg_only = reg_only[reg_only["_merge"] == "left_only"].drop(columns="_merge")
record("regional_keys_without_competitor", len(reg_only),
       "PASS" if len(reg_only) == 0 else "WARN")
record("competitor_keys_without_transactions", len(comp_only),
       "PASS" if len(comp_only) == 0 else "WARN",
       "Competitor quotes with no matching transactions are dropped by the join")
comp_only.to_csv(REPORT_DIR / "dq_merge_competitor_only_keys.csv", index=False)

# 5. Date and region consistency
dates = pd.to_datetime(merged["transaction_date"], errors="coerce")
record("invalid_dates_in_merged", int(dates.isna().sum()),
       "PASS" if dates.isna().sum() == 0 else "FAIL")
record("date_range", f"{dates.min().date()} to {dates.max().date()}", "INFO")

bad_regions = set(merged["region_id"]) - set(regional["region_id"])
record("regions_not_in_source", len(bad_regions),
       "PASS" if not bad_regions else "FAIL")
bad_products = set(merged["product_id"]) - set(regional["product_id"])
record("products_not_in_source", len(bad_products),
       "PASS" if not bad_products else "FAIL")

# 6. Prices that look wrong after the merge
non_pos = int((merged["competitor_avg_price"] <= 0).sum())
record("non_positive_competitor_price", non_pos, "PASS" if non_pos == 0 else "FAIL")

out = pd.DataFrame(results)
out.to_csv(REPORT_DIR / "dq_merge_validation.csv", index=False)
print(out.to_string(index=False))
print("\nSaved: data_quality/reports/dq_merge_validation.csv")