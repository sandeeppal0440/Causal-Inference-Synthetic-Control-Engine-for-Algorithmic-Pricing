from pathlib import Path

import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1]
KEYS = ["analysis_date", "region_id", "product_id"]
NOT_FEATURES = KEYS + ["is_treated_region", "analysis_period", "total_revenue", "treatment_active"]
FORBIDDEN = ["average_selling_price", "price_gap_vs_competitor", "relative_price_index",
             "treatment_intensity", "network_exposure", "total_units", "transaction_count",
             "average_revenue", "treated_revenue", "control_revenue", "outcome"]
EXPECTED_CONFOUNDERS = ["demand_index", "seasonality_index", "marketing_spend", "holiday_flag",
                        "weekend_flag", "local_event_flag", "weather_index", "inventory_pressure",
                        "region_income_index", "competitor_avg_price"]


@pytest.fixture(scope="module")
def matrix():
    return pd.read_csv(HERE / "outputs" / "dml_feature_matrix.csv")


def test_expected_confounders_present(matrix):
    assert set(EXPECTED_CONFOUNDERS) <= set(matrix.columns)


def test_no_forbidden_variables(matrix):
    assert not set(FORBIDDEN) & set(matrix.columns)


def test_no_missing_values(matrix):
    assert matrix.isna().sum().sum() == 0


def test_keys_unique(matrix):
    assert matrix.duplicated(KEYS).sum() == 0


def test_row_count(matrix):
    assert len(matrix) == 11660


def test_treatment_is_binary(matrix):
    assert set(matrix["treatment_active"].unique()) <= {0, 1}


def test_no_treatment_before_intervention(matrix):
    pre = matrix[matrix["analysis_period"] == "pre-treatment"]
    assert pre["treatment_active"].sum() == 0


def test_only_treated_regions_are_treated(matrix):
    treated = matrix[matrix["treatment_active"] == 1]
    assert (treated["is_treated_region"] == 1).all()


def test_no_constant_feature_columns(matrix):
    feats = [c for c in matrix.columns if c not in NOT_FEATURES]
    assert all(matrix[c].nunique() > 1 for c in feats)


def test_competitor_price_positive(matrix):
    assert (matrix["competitor_avg_price"] > 0).all()


def test_validation_reports_exist():
    assert (HERE / "reports" / "confounder_matrix_validation.csv").exists()
    assert (HERE / "reports" / "dml_diagnostics.csv").exists()