"""Week 3 Day 5: validate time-aware cross-validation folds (no future-data leakage)."""
import pandas as pd
from common import (KEYS, TREATMENT, TREATED_REGION, INTERVENTION_START, COVARIATES, FORBIDDEN,
                    REPORTS, load_analysis_frame, save_md)

N_FOLDS = 5
MIN_TRAIN_DAYS = 90      # first training block
GAP_DAYS = 7             # buffer between train end and test start
# To validate your teammates' folds instead, fill this list with
# (train_end, test_start, test_end) date strings, e.g. ("2026-03-31", "2026-04-08", "2026-05-07")
CUSTOM_FOLDS = None


def make_time_folds(dates, n_folds=N_FOLDS, min_train_days=MIN_TRAIN_DAYS, gap_days=GAP_DAYS):
    """Expanding-window blocked folds: train on the past, test on the next block."""
    days = sorted(pd.to_datetime(pd.Series(dates).unique()))
    pool = days[min_train_days + gap_days:]
    size = -(-len(pool) // n_folds)                      # ceiling division
    folds = []
    for i in range(n_folds):
        block = pool[i * size:(i + 1) * size]
        if not block:
            break
        test_start, test_end = block[0], block[-1]
        train_end = test_start - pd.Timedelta(days=gap_days + 1)
        folds.append((train_end, test_start, test_end))
    return folds


df = load_analysis_frame()
df["_date"] = pd.to_datetime(df["analysis_date"])
folds = ([(pd.Timestamp(a), pd.Timestamp(b), pd.Timestamp(c)) for a, b, c in CUSTOM_FOLDS]
         if CUSTOM_FOLDS else make_time_folds(df["_date"]))
intervention = pd.Timestamp(INTERVENTION_START)
all_regions, all_products = set(df["region_id"]), set(df["product_id"])

table, checks = [], []


def check(name, value, status, rule):
    checks.append({"check": name, "value": value, "status": status, "rule": rule})


for i, (train_end, test_start, test_end) in enumerate(folds, start=1):
    train = df[df["_date"] <= train_end]
    test = df[(df["_date"] >= test_start) & (df["_date"] <= test_end)]
    gap = (test_start - train.loc[:, "_date"].max()).days if len(train) else None
    overlap = len(set(map(tuple, train[KEYS].values)) & set(map(tuple, test[KEYS].values)))
    table.append({
        "fold": i, "train_start": train["_date"].min().date(), "train_end": train["_date"].max().date(),
        "test_start": test["_date"].min().date(), "test_end": test["_date"].max().date(),
        "gap_days": gap, "train_rows": len(train), "test_rows": len(test),
        "train_treated_rows": int(train[TREATMENT].sum()), "test_treated_rows": int(test[TREATMENT].sum()),
        "train_regions": train["region_id"].nunique(), "test_regions": test["region_id"].nunique(),
        "train_products": train["product_id"].nunique(), "test_products": test["product_id"].nunique(),
        "key_overlap_rows": overlap,
        "test_straddles_intervention": bool(test["_date"].min() < intervention <= test["_date"].max()),
    })
ft = pd.DataFrame(table)
ft.to_csv(REPORTS / "week3_day5_fold_table.csv", index=False)

# ---------- Checks ----------
bad_gap = ft[ft["gap_days"] < GAP_DAYS]["fold"].tolist()
check("train_ends_before_test_starts_with_gap", bad_gap or "all folds ok",
      "FAIL" if bad_gap else "PASS", f"Train must end at least {GAP_DAYS} days before test starts")
future = ft[pd.to_datetime(ft["train_end"]) >= pd.to_datetime(ft["test_start"])]["fold"].tolist()
check("no_future_data_in_training", future or "none", "FAIL" if future else "PASS",
      "Latest training date must be earlier than the earliest test date")
ordered = all(pd.to_datetime(ft["test_start"].iloc[k + 1]) > pd.to_datetime(ft["test_end"].iloc[k])
              for k in range(len(ft) - 1))
check("test_blocks_disjoint_and_chronological", ordered, "PASS" if ordered else "FAIL",
      "Each test block starts after the previous one ends")
check("no_row_in_both_train_and_test", int(ft["key_overlap_rows"].sum()),
      "PASS" if ft["key_overlap_rows"].sum() == 0 else "FAIL", "date+region+product keys never shared")
cover = ft[(ft["train_regions"] < len(all_regions)) | (ft["test_regions"] < len(all_regions))
           | (ft["train_products"] < len(all_products)) | (ft["test_products"] < len(all_products))]["fold"].tolist()
check("all_regions_and_products_in_every_fold", cover or "all folds ok",
      "FAIL" if cover else "PASS", "Each train and test set covers all regions and products")
spread = ft["test_rows"].max() / ft["test_rows"].min()
check("test_fold_size_consistency", round(spread, 3), "PASS" if spread <= 1.25 else "WARN",
      "Largest test fold at most 1.25x the smallest")
used = [c for c in COVARIATES if c in FORBIDDEN]
check("forbidden_variables_in_features", used or "none", "FAIL" if used else "PASS",
      "No post-treatment or outcome-derived features")
no_train_treat = ft[(ft["test_treated_rows"] > 0) & (ft["train_treated_rows"] == 0)]["fold"].tolist()
check("test_has_treated_rows_but_train_has_none", no_train_treat or "none",
      "WARN" if no_train_treat else "PASS", "Models cannot learn treated behavior from training data")
no_test_treat = ft[ft["test_treated_rows"] == 0]["fold"].tolist()
check("folds_with_no_treated_test_rows", no_test_treat or "none",
      "WARN" if no_test_treat else "PASS", "Such folds cannot evaluate treatment-effect stability")
straddle = ft[ft["test_straddles_intervention"]]["fold"].tolist()
check("test_fold_straddles_intervention_date", straddle or "none",
      "WARN" if straddle else "PASS", "Test block contains both pre and post treatment days")

cs = pd.DataFrame(checks)
cs.to_csv(REPORTS / "week3_day5_fold_checks.csv", index=False)
counts = cs["status"].value_counts().to_dict()

lines = ["# Week 3 Day 5: Time-Aware Cross-Validation QA Report\n",
         f"Scheme: expanding-window blocked folds, **{len(ft)}** folds, **{GAP_DAYS}-day** gap between train and test. "
         f"Results: {counts}\n",
         "## Fold dates and counts\n",
         "| Fold | Train | Test | Gap | Train rows | Test rows | Treated (train/test) |", "|---|---|---|---|---|---|---|"]
for r in ft.itertuples():
    lines.append(f"| {r.fold} | {r.train_start} to {r.train_end} | {r.test_start} to {r.test_end} | {r.gap_days} d | "
                 f"{r.train_rows:,} | {r.test_rows:,} | {r.train_treated_rows} / {r.test_treated_rows} |")
lines += ["", "## Checks\n", "| Check | Result | Status | Rule |", "|---|---|---|---|"]
for r in cs.itertuples():
    lines.append(f"| {r.check} | {r.value} | {r.status} | {r.rule} |")
lines += ["", "## Interpretation\n",
          "- Boundaries and leakage checks decide validity: any FAIL means the folds must be fixed before use.",
          "- Folds before 2026-07-01 contain no treated rows in test, so they evaluate baseline prediction only.",
          "- `gap_days` is the date difference between the last training day and the first test day (8 means 7 full days are skipped).",
          "- Fold results should be reported by fold, not only as an average."]
save_md("week3_day5_cv_qa_report.md", lines)

print(ft.drop(columns=["train_products", "test_products", "train_regions", "test_regions"]).to_string(index=False))
print("\n", cs[["check", "value", "status"]].to_string(index=False))
print("\nStatus counts:", counts)