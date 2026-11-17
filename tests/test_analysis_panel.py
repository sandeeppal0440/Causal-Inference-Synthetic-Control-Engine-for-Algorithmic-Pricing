
import pandas as pd
import pytest

from src.analysis.analysis_panel import (
    AnalysisPanelValidationError,
    load_analysis_panel,
    validate_analysis_panel,
)


@pytest.fixture
def valid_csv(tmp_path):
    data = pd.DataFrame(
        {
            "revenue": [100.0, 120.0, 95.0],
            "pricing_treatment_flag": [0, 0, 1],
            "transaction_date": [
                "2026-06-29",
                "2026-06-30",
                "2026-07-01",
            ],
            "region_id": ["R01", "R01", "R04"],
            "product_id": ["P001", "P001", "P002"],
            "demand_index": [1.1, 1.2, 1.3],
            "inventory_level": [100, 90, 85],
            "discount_pct": [5, 0, 10],
            "promotion_flag": [0, 0, 1],
            "dynamic_price_multiplier": [1.0, 1.0, 1.1],
        }
    )

    path = tmp_path / "analysis.csv"
    data.to_csv(path, index=False)
    return path


def test_loads_valid_analysis_panel(valid_csv):
    panel = load_analysis_panel(valid_csv)

    assert len(panel) == 3
    assert pd.api.types.is_datetime64_any_dtype(
        panel["transaction_date"]
    )
    assert panel["pricing_treatment_flag"].tolist() == [0, 0, 1]


def test_date_filter(valid_csv):
    panel = load_analysis_panel(
        valid_csv,
        start_date="2026-06-30",
        end_date="2026-07-01",
    )

    assert len(panel) == 2


def test_region_filter(valid_csv):
    panel = load_analysis_panel(valid_csv, regions=["R04"])

    assert panel["region_id"].unique().tolist() == ["R04"]


def test_missing_required_column_fails(valid_csv, tmp_path):
    data = pd.read_csv(valid_csv).drop(columns=["revenue"])
    bad_path = tmp_path / "missing_outcome.csv"
    data.to_csv(bad_path, index=False)

    with pytest.raises(
        AnalysisPanelValidationError,
        match="revenue",
    ):
        load_analysis_panel(bad_path)


def test_invalid_treatment_fails(valid_csv, tmp_path):
    data = pd.read_csv(valid_csv)
    data.loc[0, "pricing_treatment_flag"] = 2

    bad_path = tmp_path / "invalid_treatment.csv"
    data.to_csv(bad_path, index=False)

    with pytest.raises(
        AnalysisPanelValidationError,
        match="0/1",
    ):
        load_analysis_panel(bad_path)


def test_readiness_report(valid_csv):
    panel = load_analysis_panel(valid_csv)
    report = validate_analysis_panel(panel)

    assert report["row_count"] == 3
    assert report["region_count"] == 2
    assert report["product_count"] == 2
    assert report["treatment_values"] == [0, 1]