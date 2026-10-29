import numpy as np
import pandas as pd
from typing import Sequence


DEFAULT_OUTCOME = "revenue"
DEFAULT_TREATMENT = "pricing_treatment_flag"
DEFAULT_DATE = "transaction_date"
DEFAULT_REGION = "region_id"
DEFAULT_PRODUCT = "product_id"

DEFAULT_COVARIATES = [
    "demand_index",
    "inventory_level",
    "discount_pct",
    "promotion_flag",
    "dynamic_price_multiplier",
]


class ModelingMatrixError(ValueError):
    """Raised when the modeling matrix or time partitions are invalid."""


def build_modeling_matrix(
    data: pd.DataFrame,
    outcome: str = DEFAULT_OUTCOME,
    treatment: str = DEFAULT_TREATMENT,
    date: str = DEFAULT_DATE,
    region: str = DEFAULT_REGION,
    product: str = DEFAULT_PRODUCT,
    covariates: Sequence[str] = DEFAULT_COVARIATES,
) -> pd.DataFrame:
    """Build and validate a reusable modeling matrix."""
    covariates = list(covariates)
    required = [outcome, treatment, date, region, product, *covariates]

    if len(required) != len(set(required)):
        raise ModelingMatrixError("Required columns must be distinct.")

    missing = [column for column in required if column not in data.columns]
    if missing:
        raise ModelingMatrixError(f"Missing required columns: {missing}")

    if data.empty:
        raise ModelingMatrixError("Input data is empty.")

    matrix = data.loc[:, required].copy()

    matrix[date] = pd.to_datetime(matrix[date], errors="coerce")
    if matrix[date].isna().any():
        raise ModelingMatrixError(f"Column '{date}' contains invalid or missing dates.")

    for column in [region, product]:
        if matrix[column].isna().any():
            raise ModelingMatrixError(f"Column '{column}' contains missing values.")

    for column in [outcome, *covariates]:
        matrix[column] = pd.to_numeric(matrix[column], errors="coerce")

        if matrix[column].isna().any():
            raise ModelingMatrixError(
                f"Column '{column}' contains missing or non-numeric values."
            )

        if not np.isfinite(matrix[column].to_numpy(dtype=float)).all():
            raise ModelingMatrixError(
                f"Column '{column}' contains infinite values."
            )

    if matrix[treatment].isna().any():
        raise ModelingMatrixError(f"Column '{treatment}' contains missing values.")

    if not set(matrix[treatment].unique()).issubset({0, 1, False, True}):
        raise ModelingMatrixError(
            f"Column '{treatment}' must contain only 0 and 1."
        )

    matrix[treatment] = matrix[treatment].astype("int8")

    return matrix.sort_values([date, region, product]).reset_index(drop=True)


def split_by_time(
    matrix: pd.DataFrame,
    train_end: str | pd.Timestamp,
    evaluation_start: str | pd.Timestamp,
    evaluation_end: str | pd.Timestamp,
    date: str = DEFAULT_DATE,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split rows into chronological training and evaluation periods."""
    if date not in matrix.columns:
        raise ModelingMatrixError(f"Date column '{date}' is missing.")

    if matrix.empty:
        raise ModelingMatrixError("Cannot split an empty modeling matrix.")

    train_end = pd.Timestamp(train_end)
    evaluation_start = pd.Timestamp(evaluation_start)
    evaluation_end = pd.Timestamp(evaluation_end)

    if train_end >= evaluation_start:
        raise ModelingMatrixError(
            "train_end must be earlier than evaluation_start."
        )

    if evaluation_start > evaluation_end:
        raise ModelingMatrixError(
            "evaluation_start must be on or before evaluation_end."
        )

    dates = pd.to_datetime(matrix[date], errors="coerce")
    if dates.isna().any():
        raise ModelingMatrixError(f"Date column '{date}' contains invalid dates.")

    training = matrix.loc[dates <= train_end].copy()
    evaluation = matrix.loc[
        (dates >= evaluation_start) & (dates <= evaluation_end)
    ].copy()

    if training.empty:
        raise ModelingMatrixError("The configured training period contains no rows.")

    if evaluation.empty:
        raise ModelingMatrixError(
            "The configured evaluation period contains no rows."
        )

    return (
        training.reset_index(drop=True),
        evaluation.reset_index(drop=True),
    )


def get_split_summary(
    training: pd.DataFrame,
    evaluation: pd.DataFrame,
    date: str = DEFAULT_DATE,
) -> dict:
    """Summarize the training and evaluation partitions."""
    if date not in training.columns or date not in evaluation.columns:
        raise ModelingMatrixError(
            f"Date column '{date}' must exist in both partitions."
        )

    if training.empty or evaluation.empty:
        raise ModelingMatrixError(
            "Training and evaluation partitions must both contain rows."
        )

    training_dates = pd.to_datetime(training[date], errors="coerce")
    evaluation_dates = pd.to_datetime(evaluation[date], errors="coerce")

    if training_dates.isna().any() or evaluation_dates.isna().any():
        raise ModelingMatrixError("Partition dates contain invalid values.")

    if training_dates.max() >= evaluation_dates.min():
        raise ModelingMatrixError(
            "Training and evaluation dates overlap or are not chronological."
        )

    return {
        "training_rows": len(training),
        "evaluation_rows": len(evaluation),
        "training_start": str(training_dates.min().date()),
        "training_end": str(training_dates.max().date()),
        "evaluation_start": str(evaluation_dates.min().date()),
        "evaluation_end": str(evaluation_dates.max().date()),
        "future_data_leakage_detected": False,
    }