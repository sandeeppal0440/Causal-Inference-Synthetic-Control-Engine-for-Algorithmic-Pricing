"""Prepare reproducible inputs for CATE analysis."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Sequence

import numpy as np
import pandas as pd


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

CATE_MATRIX_VERSION = "v1"


class CATEInputError(ValueError):
    """Raised when CATE input data fails validation."""


def _validate_column_names(
    outcome: str,
    treatment: str,
    date: str,
    covariates: Sequence[str],
) -> list[str]:
    covariates = list(covariates)
    names = [outcome, treatment, date, *covariates]

    if not all(
        isinstance(name, str) and name.strip()
        for name in names
    ):
        raise CATEInputError("Column names must be non-empty strings.")

    if len(covariates) != len(set(covariates)):
        raise CATEInputError("Covariates must not contain duplicates.")

    if len(names) != len(set(names)):
        raise CATEInputError(
            "Outcome, treatment, date, and covariates must be distinct."
        )

    return [date, outcome, treatment, *covariates]


def build_cate_matrix(
    data: pd.DataFrame,
    outcome: str = DEFAULT_OUTCOME,
    treatment: str = DEFAULT_TREATMENT,
    date: str = DEFAULT_DATE,
    covariates: Sequence[str] = DEFAULT_COVARIATES,
) -> pd.DataFrame:
    if not isinstance(data, pd.DataFrame):
        raise CATEInputError("Input data must be a pandas DataFrame.")

    if data.empty:
        raise CATEInputError("Input data is empty.")

    covariates = tuple(covariates)

    required = _validate_column_names(
        outcome=outcome,
        treatment=treatment,
        date=date,
        covariates=covariates,
    )

    missing = [
        column for column in required
        if column not in data.columns
    ]

    if missing:
        raise CATEInputError(f"Missing required columns: {missing}")

    matrix = data.loc[:, required].copy()

    matrix[date] = pd.to_datetime(matrix[date], errors="coerce")

    if matrix[date].isna().any():
        raise CATEInputError(
            f"Column '{date}' contains missing or invalid dates."
        )

    matrix[outcome] = pd.to_numeric(
        matrix[outcome],
        errors="coerce",
    )

    if matrix[outcome].isna().any():
        raise CATEInputError(
            f"Outcome '{outcome}' contains missing or non-numeric values."
        )

    if not np.isfinite(
        matrix[outcome].to_numpy(dtype=float)
    ).all():
        raise CATEInputError(
            f"Outcome '{outcome}' contains infinite values."
        )

    if matrix[treatment].isna().any():
        raise CATEInputError(
            f"Treatment '{treatment}' contains missing values."
        )

    treatment_values = set(matrix[treatment].unique())

    if not treatment_values.issubset({0, 1, False, True}):
        raise CATEInputError(
            f"Treatment '{treatment}' must contain only 0 and 1."
        )

    if len(treatment_values) != 2:
        raise CATEInputError(
            f"Treatment '{treatment}' must contain both treated and control rows."
        )

    matrix[treatment] = matrix[treatment].astype("int8")

    for column in covariates:
        if matrix[column].isna().any():
            raise CATEInputError(
                f"Covariate '{column}' contains missing values."
            )

        if pd.api.types.is_bool_dtype(matrix[column]):
            matrix[column] = matrix[column].astype("int8")

        elif pd.api.types.is_numeric_dtype(matrix[column]):
            values = matrix[column].to_numpy(dtype=float)

            if not np.isfinite(values).all():
                raise CATEInputError(
                    f"Covariate '{column}' contains infinite values."
                )

        else:
            matrix[column] = (
                matrix[column].astype("string").str.strip()
            )

            if (
                matrix[column].isna().any()
                or matrix[column].eq("").any()
            ):
                raise CATEInputError(
                    f"Categorical covariate '{column}' contains empty values."
                )

            matrix[column] = matrix[column].astype(str)

    sort_columns = [date, *covariates, treatment, outcome]

    matrix = (
        matrix.sort_values(sort_columns, kind="mergesort")
        .reset_index(drop=True)
    )

    return matrix


def get_cate_feature_list(
    covariates: Sequence[str] = DEFAULT_COVARIATES,
) -> dict:
    covariates = list(covariates)

    if not covariates:
        raise CATEInputError(
            "At least one covariate must be specified."
        )

    if any(
        not isinstance(name, str) or not name.strip()
        for name in covariates
    ):
        raise CATEInputError(
            "Covariate names must be non-empty strings."
        )

    if len(covariates) != len(set(covariates)):
        raise CATEInputError(
            "Covariates must not contain duplicates."
        )

    return {
        "version": CATE_MATRIX_VERSION,
        "purpose": "CATE input covariates",
        "covariates": [
            {
                "name": name,
                "role": "candidate_baseline_covariate",
                "definition": (
                    "Candidate feature requiring review of measurement "
                    "timing and causal suitability."
                ),
            }
            for name in covariates
        ],
    }


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b"",
        ):
            digest.update(chunk)

    return digest.hexdigest()


def save_cate_artifacts(
    matrix: pd.DataFrame,
    output_dir: str | Path,
    source_path: str | Path,
    outcome: str = DEFAULT_OUTCOME,
    treatment: str = DEFAULT_TREATMENT,
    date: str = DEFAULT_DATE,
    covariates: Sequence[str] = DEFAULT_COVARIATES,
    version: str = CATE_MATRIX_VERSION,
) -> dict:
    output_dir = Path(output_dir)
    source_path = Path(source_path)
    covariates = list(covariates)

    if (
        not isinstance(version, str)
        or not version
        or any(character in version for character in r'\/:*?"<>|')
    ):
        raise CATEInputError(
            "Version must be a valid filename component."
        )

    if not isinstance(matrix, pd.DataFrame):
        raise CATEInputError("Matrix must be a pandas DataFrame.")

    if not matrix.columns.is_unique:
        raise CATEInputError(
            "CATE matrix contains duplicate column names."
        )

    expected_columns = [date, outcome, treatment, *covariates]

    if list(matrix.columns) != expected_columns:
        raise CATEInputError(
            "Matrix columns do not match the configured column order."
        )

    if matrix.empty:
        raise CATEInputError("Cannot save an empty CATE matrix.")

    if not source_path.is_file():
        raise CATEInputError(
            f"Source dataset does not exist: {source_path}"
        )

    output_dir.mkdir(parents=True, exist_ok=True)

    matrix_path = output_dir / f"cate_matrix_{version}.csv"
    feature_path = output_dir / f"cate_feature_list_{version}.json"
    metadata_path = output_dir / f"cate_metadata_{version}.json"

    saved_matrix = matrix.copy()
    saved_matrix[date] = pd.to_datetime(
        saved_matrix[date]
    ).dt.strftime("%Y-%m-%d")

    saved_matrix.to_csv(
        matrix_path,
        index=False,
        encoding="utf-8",
        lineterminator="\n",
        float_format="%.17g",
    )

    feature_list = get_cate_feature_list(covariates)

    feature_path.write_text(
        json.dumps(feature_list, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    metadata = {
        "version": version,
        "purpose": "Reproducible CATE input preparation",
        "source_dataset": str(source_path),
        "source_dataset_sha256": _sha256_file(source_path),
        "matrix_file": matrix_path.name,
        "matrix_sha256": _sha256_file(matrix_path),
        "feature_list_file": feature_path.name,
        "feature_list_sha256": _sha256_file(feature_path),
        "row_count": int(len(saved_matrix)),
        "column_order": expected_columns,
        "date_column": date,
        "outcome_column": outcome,
        "treatment_column": treatment,
        "covariates": covariates,
        "treatment_counts": {
            str(key): int(value)
            for key, value in (
                saved_matrix[treatment]
                .value_counts()
                .sort_index()
                .items()
            )
        },
        "cate_estimation_performed": False,
        "causal_feature_review_required": True,
    }

    metadata_path.write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    return {
        "matrix_path": str(matrix_path),
        "feature_list_path": str(feature_path),
        "metadata_path": str(metadata_path),
        "row_count": len(saved_matrix),
    }