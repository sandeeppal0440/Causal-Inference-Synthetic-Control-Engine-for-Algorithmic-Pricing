"""Day 2: build the DML feature (confounder) matrix.

Outcome  Y = total_revenue
Treatment D = treatment_active (treated region AND inside the 2026-07-01..2026-08-31 window)
Confounders X = pre-treatment market drivers (see docs/dag_confounders.md)
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(exist_ok=True)

KEYS = ["analysis_date", "region_id", "product_id"]
OUTCOME = "total_revenue"
TREATMENT = "treatment_active"
GROUP = ["is_treated_region", "analysis_period"]

# Confounders chosen on Day 1 (all come from market_context.csv in the panel)
CONFOUNDERS = [
    "demand_index", "seasonality_index", "marketing_spend", "holiday_flag",
    "weekend_flag", "local_event_flag", "weather_index", "inventory_pressure",
    "region_income_index",
]

panel = pd.read_csv(ROOT / "outputs" / "week2_day5_final_modeling_panel.csv")
merged = pd.read_csv(ROOT / "outputs" / "day3_market_competitor_merged.csv")

# The Week 2 panel's competitor columns are all empty (join NO_MATCH), so take
# competitor price from the Week 1 merged file, joined on date + region + product.
comp = merged[["transaction_date", "region_id", "product_id", "competitor_avg_price"]]
comp = comp.rename(columns={"transaction_date": "analysis_date"})
before = len(panel)
df = panel.merge(comp, on=KEYS, how="left")
assert len(df) == before, "Merge changed the row count"

# Missing marketing_spend (60 rows): fill with the region median, keep a flag
df["marketing_spend_missing_flag"] = df["marketing_spend"].isna().astype(int)
df["marketing_spend"] = df["marketing_spend"].fillna(
    df.groupby("region_id")["marketing_spend"].transform("median"))

# Product category as dummy columns (confounder: demand differs by category)
cat = pd.get_dummies(df["category"], prefix="cat", dtype=int)
df = pd.concat([df, cat], axis=1)

feature_cols = (CONFOUNDERS + ["competitor_avg_price", "marketing_spend_missing_flag"]
                + list(cat.columns))
matrix = df[KEYS + GROUP + [OUTCOME, TREATMENT] + feature_cols].copy()
matrix.to_csv(OUT / "dml_feature_matrix.csv", index=False)

print("Rows:", len(matrix), "| Columns:", matrix.shape[1])
print("Confounder columns:", feature_cols)
print("Missing values:", int(matrix.isna().sum().sum()))
print("Treatment active rows:", int(matrix[TREATMENT].sum()))
print("Saved: week2_confounders/outputs/dml_feature_matrix.csv")