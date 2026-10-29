"""Prepare reproducible input data for Conditional Average Treatment Effect analysis."""

import hashlib
import json
from pathlib import Path
from typing import Sequence

import numpy as np
import pandas as pd


# Project defaults
DEFAULT_OUTCOME = "revenue"
DEFAULT_TREATMENT = "pricing_treatment_flag"
DEFAULT_DATE = "transaction_date"

DEFAULT_COVARIATES = (
    "demand_index",
    "inventory_level",
    "customer_segment",
    "channel",
    "category",
)

DEFAULT_VERSION = "v1"


class CATEInputError(ValueError):
    """Raised when CATE input data fails validation."""


def _validate_column_names(columns: Sequence[str]) -> None:
    """Validate column names for missing values and duplicates."""
    if not columns:
        raise CATEInputError("At least one column must be provided.")

    if any(not isinstance(column, str) or not column.strip() for column in columns):
        raise CATEInputError("Column names must be non-empty strings.")

    if len(columns) != len(set(columns)):
        raise CATEInputError("Column names contain duplicates.")


def build_cate_matrix(
    data: pd.DataFrame,
    outcome: str = DEFAULT_OUTCOME,
    treatment: str = DEFAULT_TREATMENT,
    date: str = DEFAULT_DATE,
    covariates: Sequence[str] = DEFAULT_COVARIATES,
) -> pd.DataFrame:
    """Build and validate a reproducible CATE input matrix."""
    if not isinstance(data, pd.DataFrame):
        raise CATEInputError("Input data must be a pandas DataFrame.")

    if data.empty:
        raise CATEInputError("Input dataset is empty.")

    covariates = tuple(covariates)

    required_columns = [date, outcome, treatment, *covariates]
    _validate_column_names(required_columns)

    missing_columns = [
        column for column in required_columns
        if column not in data.columns
    ]

    if missing_columns:
        raise CATEInputError(
            f"Missing required columns: {missing_columns}"
        )

    matrix = data[required_columns].copy()

    # Validate and normalize dates.
    matrix[date] = pd.to_datetime(matrix[date], errors="coerce")

    if matrix[date].isna().any():
        raise CATEInputError(
            f"Date column '{date}' contains invalid dates."
        )

    # Validate the outcome.
    matrix[outcome] = pd.to_numeric(
        matrix[outcome],
        errors="coerce",
    )

    if matrix[outcome].isna().any():
        raise CATEInputError(
            f"Outcome column '{outcome}' contains missing or invalid values."
        )

    if not np.isfinite(matrix[outcome].to_numpy(dtype=float)).all():
        raise CATEInputError(
            f"Outcome column '{outcome}' contains non-finite values."
        )

    # Validate the treatment indicator.
    if matrix[treatment].isna().any():
        raise CATEInputError(
            f"Treatment column '{treatment}' contains missing values."
        )

    treatment_values = set(matrix[treatment].unique())

    if not treatment_values.issubset({0, 1, False, True}):
        raise CATEInputError(
            f"Treatment column '{treatment}' must contain only 0 and 1."
        )

    matrix[treatment] = matrix[treatment].astype("int8")

    if matrix[treatment].nunique() != 2:
        raise CATEInputError(
            "The dataset must contain both treated and control observations."
        )

    # Validate covariates.
    for column in covariates:
        if matrix[column].isna().any():
            raise CATEInputError(
                f"Covariate column '{column}' contains missing values."
            )

        if pd.api.types.is_object_dtype(matrix[column]) or pd.api.types.is_string_dtype(
            matrix[column]
        ):
            matrix[column] = matrix[column].astype("string").str.strip()

            if matrix[column].isna().any() or matrix[column].eq("").any():
                raise CATEInputError(
                    f"Covariate column '{column}' contains empty values."
                )
        else:
            try:
                matrix[column] = pd.to_numeric(
                    matrix[column],
                    errors="raise",
                )
            except (TypeError, ValueError) as exc:
                raise CATEInputError(
                    f"Covariate column '{column}' must contain valid values."
                ) from exc

            if not np.isfinite(
                matrix[column].to_numpy(dtype=float)
            ).all():
                raise CATEInputError(
                    f"Covariate column '{column}' contains non-finite values."
                )

    # Stable sorting makes the output independent of input row order.
    sort_columns = [date, *covariates, treatment, outcome]

    matrix = matrix.sort_values(
        sort_columns,
        kind="mergesort",
    ).reset_index(drop=True)

    return matrix


def get_cate_feature_list(
    covariates: Sequence[str] = DEFAULT_COVARIATES,
    version: str = DEFAULT_VERSION,
) -> dict:
    """Return a versioned description of the CATE features."""
    covariates = tuple(covariates)

    _validate_column_names(covariates)

    if not isinstance(version, str) or not version.strip():
        raise CATEInputError("Version must be a non-empty string.")

    return {
        "version": version,
        "covariates": [
            {
                "name": column,
                "role": "covariate",
            }
            for column in covariates
        ],
    }


def _sha256_file(path: Path) -> str:
    """Calculate the SHA-256 hash of a file."""
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(8192), b""):
            digest.update(chunk)

    return digest.hexdigest()


def save_cate_artifacts(
    matrix: pd.DataFrame,
    output_dir: str | Path,
    source_path: str | Path,
    covariates: Sequence[str] = DEFAULT_COVARIATES,
    version: str = DEFAULT_VERSION,
    outcome: str = DEFAULT_OUTCOME,
    treatment: str = DEFAULT_TREATMENT,
    date: str = DEFAULT_DATE,
) -> dict:
    """Save the versioned CATE matrix, feature list, and metadata."""
    source_path = Path(source_path)
    output_dir = Path(output_dir)
    covariates = tuple(covariates)

    if not source_path.is_file():
        raise CATEInputError(
            f"Source dataset does not exist: {source_path}"
        )

    expected_columns = [date, outcome, treatment, *covariates]

    if list(matrix.columns) != expected_columns:
        raise CATEInputError(
            "CATE matrix column order does not match the expected configuration."
        )

    if not isinstance(version, str) or not version.strip():
        raise CATEInputError("Version must be a non-empty string.")

    # Validate the matrix before saving it.
    validated_matrix = build_cate_matrix(
        matrix,
        outcome=outcome,
        treatment=treatment,
        date=date,
        covariates=covariates,
    )

    # Confirm the input is already in its reproducible sorted order.
    if not matrix.reset_index(drop=True).equals(validated_matrix):
        raise CATEInputError(
            "CATE matrix is not in the expected reproducible row order."
        )

    output_dir.mkdir(parents=True, exist_ok=True)

    matrix_path = output_dir / f"cate_matrix_{version}.csv"
    feature_path = output_dir / f"cate_feature_list_{version}.json"
    metadata_path = output_dir / f"cate_metadata_{version}.json"

    matrix.to_csv(
        matrix_path,
        index=False,
        date_format="%Y-%m-%d",
    )

    features = get_cate_feature_list(
        covariates=covariates,
        version=version,
    )

    feature_path.write_text(
        json.dumps(features, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    treatment_counts = {
        str(key): int(value)
        for key, value in matrix[treatment].value_counts().sort_index().items()
    }

    metadata = {
        "version": version,
        "source_dataset": str(source_path),
        "source_dataset_sha256": _sha256_file(source_path),
        "matrix_file": matrix_path.name,
        "matrix_sha256": _sha256_file(matrix_path),
        "feature_list_file": feature_path.name,
        "feature_list_sha256": _sha256_file(feature_path),
        "row_count": int(len(matrix)),
        "column_count": int(len(matrix.columns)),
        "columns": list(matrix.columns),
        "outcome": outcome,
        "treatment": treatment,
        "date_column": date,
        "covariates": list(covariates),
        "treatment_counts": treatment_counts,
        "date_start": str(matrix[date].min().date()),
        "date_end": str(matrix[date].max().date()),
        "cate_estimation_performed": False,
        "causal_feature_review_required": True,
    }

    metadata_path.write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    return {
        "row_count": len(matrix),
        "matrix_path": str(matrix_path),
        "feature_list_path": str(feature_path),
        "metadata_path": str(metadata_path),
    }