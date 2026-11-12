"""Shared settings, data contract and loader for the Week 4 QA checks."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
REPORTS = HERE / "reports"
REPORTS.mkdir(exist_ok=True)

KEYS = ["analysis_date", "region_id", "product_id"]
OUTCOME, TREATMENT, TREATED_REGION = "total_revenue", "treatment_active", "is_treated_region"
DATA_START, DATA_END = "2026-01-01", "2026-08-31"
INTERVENTION_START = "2026-07-01"

# Quality thresholds (same limits as Week 3)
MIN_ROWS = 100               # minimum treated and control rows in the treatment window
MIN_TREATED_REGIONS = 2      # fewer means an effect rests on one region
MAX_MISSING = 0.05           # maximum missing share in a required column
REVENUE_TOL = 0.01           # tolerance when comparing chart values with source values

# Files your teammates deliver. They are optional until the files arrive:
# copy each file to the path below, or edit the path here.
TEAM_INPUTS = {
    "scenario_inputs": "outputs/week4_scenario_inputs.csv",       # Sandeep (M2)
    "counterfactual": "outputs/week4_counterfactual_series.csv",  # Mohamed (M6)
    "effects": "outputs/week4_ate_cate_estimates.csv",            # Harshitha (M5)
    "displayed_estimates": "outputs/week4_displayed_estimates.csv",  # Bhumika (M1), values shown in the app
}
# Required columns for each teammate file (the data contract)
CONTRACTS = {
    "scenario_inputs": ["product_id", "region_id", "date", "own_price", "competitor_benchmark",
                        "price_gap", "price_ratio", "price_index", "promo_flag", "units"],
    "counterfactual": ["date", "unit_id", "actual_revenue", "synthetic_revenue",
                       "gap", "cumulative_gap", "period"],
    "effects": ["segment_type", "segment", "estimate", "ci_lower", "ci_upper",
                "unit", "n_treated", "n_control", "method"],
    "displayed_estimates": ["segment_type", "segment", "estimate", "ci_lower", "ci_upper"],
}
OWNERS = {"scenario_inputs": "Sandeep Pal", "counterfactual": "Mohamed Aadhil M.",
          "effects": "Harshitha Annamaneni", "displayed_estimates": "Bhumika"}


def find_input(name):
    path = ROOT / TEAM_INPUTS[name]
    return path if path.exists() else None


def load_analysis_frame():
    """Week 2 panel plus competitor price from the Week 1 merged file (same grain)."""
    panel = pd.read_csv(ROOT / "outputs" / "week2_day5_final_modeling_panel.csv")
    merged = pd.read_csv(ROOT / "outputs" / "day3_market_competitor_merged.csv")
    comp = merged[["transaction_date", "region_id", "product_id",
                   "competitor_avg_price", "any_competitor_promo_flag"]]
    comp = comp.rename(columns={"transaction_date": "analysis_date"})
    df = panel.merge(comp, on=KEYS, how="left")
    assert len(df) == len(panel), "Merge changed the row count"
    keep = (KEYS + ["category", "analysis_period", TREATED_REGION, TREATMENT, OUTCOME,
                    "average_selling_price", "any_competitor_promo_flag", "marketing_spend",
                    "weekend_flag", "region_income_index", "competitor_avg_price"])
    return df[keep]


def add_segments(df):
    """Predefined segments (same definitions as Week 3)."""
    import numpy as np
    df = df.copy()
    df["income_tier"] = np.where(df["region_income_index"] >= 1.0, "high_income", "low_income")
    df["competitor_promo_day"] = np.where(df["any_competitor_promo_flag"] == 1, "promo", "no_promo")
    df["day_type"] = np.where(df["weekend_flag"] == 1, "weekend", "weekday")
    return df


SEGMENT_COLUMNS = ["region_id", "product_id", "category", "income_tier",
                   "competitor_promo_day", "day_type"]


def segment_support(df):
    """Treated/control rows in the treatment window for every predefined segment."""
    df = add_segments(df)
    window = df[df["analysis_period"] == "treatment-period"]
    rows = []
    for seg in SEGMENT_COLUMNS:
        for value in sorted(df[seg].unique()):
            w = window[window[seg] == value]
            treated, control = int((w[TREATMENT] == 1).sum()), int((w[TREATMENT] == 0).sum())
            t_regions = int(w.loc[w[TREATMENT] == 1, "region_id"].nunique())
            flags = []
            if treated == 0 or control == 0:
                flags.append("NO_SUPPORT")
            else:
                if treated < MIN_ROWS or control < MIN_ROWS:
                    flags.append("SMALL")
                if t_regions < MIN_TREATED_REGIONS:
                    flags.append("SINGLE_TREATED_REGION")
            rows.append({"segment_type": seg, "segment": value, "treated_rows": treated,
                         "control_rows": control, "treated_regions": t_regions,
                         "flags": ";".join(flags) or "OK"})
    return pd.DataFrame(rows)


def save_md(name, lines):
    (REPORTS / name).write_text("\n".join(lines), encoding="utf-8")


def row(check, scope, value, status, rule):
    return {"check": check, "scope": scope, "value": value, "status": status, "rule": rule}