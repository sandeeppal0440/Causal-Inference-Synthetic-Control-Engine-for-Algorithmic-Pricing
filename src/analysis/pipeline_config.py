from dataclasses import dataclass, field
from typing import Sequence

from src.analysis.modeling_matrix import DEFAULT_COVARIATES


class PipelineConfigError(ValueError):
    pass


SUPPORTED_ESTIMATORS = (
    "dml",
    "synthetic_control",
)


@dataclass(frozen=True)
class AnalysisConfig:
    covariates: Sequence[str] = field(
        default_factory=lambda: tuple(DEFAULT_COVARIATES)
    )
    train_end: str = "2026-05-31"
    evaluation_start: str = "2026-07-01"
    evaluation_end: str = "2026-08-31"
    estimator: str = "dml"

    def __post_init__(self):
        covariates = tuple(self.covariates)

        if not covariates:
            raise PipelineConfigError(
                "At least one covariate must be specified."
            )

        if len(covariates) != len(set(covariates)):
            raise PipelineConfigError(
                "Covariates must not contain duplicates."
            )

        if any(
            not isinstance(column, str) or not column.strip()
            for column in covariates
        ):
            raise PipelineConfigError(
                "Covariate names must be non-empty strings."
            )

        if self.estimator not in SUPPORTED_ESTIMATORS:
            raise PipelineConfigError(
                f"Unsupported estimator '{self.estimator}'. "
                f"Supported estimators: {SUPPORTED_ESTIMATORS}"
            )

        object.__setattr__(self, "covariates", covariates)


def get_default_config() -> AnalysisConfig:
    return AnalysisConfig()


def get_config_summary(config: AnalysisConfig) -> dict:
    return {
        "covariates": list(config.covariates),
        "train_end": config.train_end,
        "evaluation_start": config.evaluation_start,
        "evaluation_end": config.evaluation_end,
        "estimator": config.estimator,
    }