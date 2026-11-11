"""Shared settings and loader for the Week 3 data quality checks."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
REPORTS = HERE / "reports"
REPORTS.mkdir(exist_ok=True)

KEYS = ["analysis_date", "region_id", "product_id"]
OUTCOME = "total_revenue"
TREATMENT = "treatment_active"
TREATED_REGION = "is_treated_region"

DATA_START, DATA_END = "2026-01-01", "2026-08-31"
INTERVENTION_START, INTERVENTION_END = "2026-07-01", "2026-08-31"

# Pre-treatment / exogenous covariates allowed in causal models
COVARIATES = [
    "demand_index", "seasonality_index", "marketing_spend", "holiday_flag",
    "weekend_flag", "local_event_flag", "weather_index", "inventory_pressure",
    "region_income_index", "competitor_avg_price",
]
# Columns that must NEVER be used as covariates (post-treatment or outcome-derived)
FORBIDDEN = [
    "average_selling_price", "price_gap_vs_competitor", "relative_price_index",
    "treatment_intensity", "network_exposure", "total_units", "transaction_count",
    "average_revenue", "treated_revenue", "control_revenue", "outcome",
]


def load_analysis_frame():
    """Week 2 panel + competitor price from the Week 1 merged file (same grain)."""
    panel = pd.read_csv(ROOT / "outputs" / "week2_day5_final_modeling_panel.csv")
    merged = pd.read_csv(ROOT / "outputs" / "day3_market_competitor_merged.csv")
    comp = merged[["transaction_date", "region_id", "product_id",
                   "competitor_avg_price", "any_competitor_promo_flag"]]
    comp = comp.rename(columns={"transaction_date": "analysis_date"})
    df = panel.merge(comp, on=KEYS, how="left")
    assert len(df) == len(panel), "Merge changed the row count"
    keep = (KEYS + ["category", "analysis_period", TREATED_REGION, TREATMENT, OUTCOME,
                    "average_selling_price", "any_competitor_promo_flag"]
            + [c for c in COVARIATES if c != "competitor_avg_price"]
            + ["competitor_avg_price"])
    return df[keep]


def save_md(name, lines):
    (REPORTS / name).write_text("\n".join(lines), encoding="utf-8")