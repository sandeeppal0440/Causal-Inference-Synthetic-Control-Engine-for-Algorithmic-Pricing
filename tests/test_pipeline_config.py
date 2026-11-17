import pytest

from src.analysis.modeling_matrix import DEFAULT_COVARIATES
from src.analysis.pipeline_config import (
    AnalysisConfig,
    PipelineConfigError,
    SUPPORTED_ESTIMATORS,
    get_config_summary,
    get_default_config,
)


def test_default_config_uses_modeling_matrix_covariates():
    config = get_default_config()

    assert config.covariates == tuple(DEFAULT_COVARIATES)


def test_default_config_has_valid_estimator():
    config = get_default_config()

    assert config.estimator in SUPPORTED_ESTIMATORS


def test_custom_config_accepts_alternate_covariates():
    config = AnalysisConfig(
        covariates=[
            "demand_index",
            "inventory_level",
        ],
        estimator="synthetic_control",
    )

    assert config.covariates == (
        "demand_index",
        "inventory_level",
    )
    assert config.estimator == "synthetic_control"


def test_config_rejects_empty_covariates():
    with pytest.raises(
        PipelineConfigError,
        match="At least one covariate",
    ):
        AnalysisConfig(covariates=[])


def test_config_rejects_duplicate_covariates():
    with pytest.raises(
        PipelineConfigError,
        match="duplicates",
    ):
        AnalysisConfig(
            covariates=[
                "demand_index",
                "demand_index",
            ]
        )


def test_config_rejects_empty_covariate_name():
    with pytest.raises(
        PipelineConfigError,
        match="non-empty strings",
    ):
        AnalysisConfig(
            covariates=[
                "demand_index",
                "",
            ]
        )


def test_config_rejects_unsupported_estimator():
    with pytest.raises(
        PipelineConfigError,
        match="Unsupported estimator",
    ):
        AnalysisConfig(estimator="random_forest")


def test_config_summary_contains_all_settings():
    config = AnalysisConfig(
        covariates=[
            "demand_index",
            "inventory_level",
        ],
        train_end="2026-04-30",
        evaluation_start="2026-06-01",
        evaluation_end="2026-08-31",
        estimator="dml",
    )

    summary = get_config_summary(config)

    assert summary == {
        "covariates": [
            "demand_index",
            "inventory_level",
        ],
        "train_end": "2026-04-30",
        "evaluation_start": "2026-06-01",
        "evaluation_end": "2026-08-31",
        "estimator": "dml",
    }