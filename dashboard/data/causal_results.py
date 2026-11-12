import json
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

RESULTS_DIR = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "causal_results"
)

ATE_FILE = RESULTS_DIR / "ate_results_v1.csv"
CATE_FILE = RESULTS_DIR / "cate_results_v1.csv"
APPROVAL_FILE = RESULTS_DIR / "approval_metadata_v1.json"


ATE_REQUIRED_COLUMNS = {
    "outcome",
    "estimate",
    "ci_lower",
    "ci_upper",
    "confidence_level",
    "estimator"
}

CATE_REQUIRED_COLUMNS = {
    "segment_type",
    "segment_label",
    "estimate",
    "ci_lower",
    "ci_upper",
    "confidence_level",
    "sample_size",
    "outcome",
    "estimator"
}


def validate_result_columns(df, required_columns, file_name):
    missing_columns = required_columns - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"{file_name} is missing required columns: "
            f"{sorted(missing_columns)}"
        )


def validate_estimates(df, file_name):
    numeric_columns = [
        "estimate",
        "ci_lower",
        "ci_upper",
        "confidence_level"
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

        if df[column].isna().any():
            raise ValueError(
                f"{file_name} contains invalid values in {column}."
            )

    if not df["ci_lower"].le(df["ci_upper"]).all():
        raise ValueError(
            f"{file_name} contains invalid confidence intervals."
        )

    if not df["confidence_level"].between(0, 1).all():
        raise ValueError(
            f"{file_name} confidence_level must be between 0 and 1."
        )

    if not df["estimator"].astype(str).str.strip().ne("").all():
        raise ValueError(
            f"{file_name} contains missing estimator names."
        )

    return df


def load_approval_metadata():
    if not APPROVAL_FILE.exists():
        raise FileNotFoundError(
            "Causal results approval metadata was not found."
        )

    with open(APPROVAL_FILE, "r", encoding="utf-8") as file:
        metadata = json.load(file)

    if metadata.get("approval_status") != "approved":
        raise PermissionError(
            "Causal results are not approved for dashboard display."
        )

    expected_files = {
        "ate_results_file": ATE_FILE.name,
        "cate_results_file": CATE_FILE.name
    }

    for key, expected_name in expected_files.items():
        if metadata.get(key) != expected_name:
            raise ValueError(
                f"Approval metadata must reference {expected_name}."
            )

    return metadata


def load_approved_causal_results():
    metadata = load_approval_metadata()

    if not ATE_FILE.exists():
        raise FileNotFoundError(
            "ATE results file was not found."
        )

    if not CATE_FILE.exists():
        raise FileNotFoundError(
            "CATE results file was not found."
        )

    ate_df = pd.read_csv(ATE_FILE)
    cate_df = pd.read_csv(CATE_FILE)

    validate_result_columns(
        ate_df,
        ATE_REQUIRED_COLUMNS,
        ATE_FILE.name
    )

    validate_result_columns(
        cate_df,
        CATE_REQUIRED_COLUMNS,
        CATE_FILE.name
    )

    if ate_df.empty or cate_df.empty:
        raise ValueError(
            "ATE and CATE result files must contain records."
        )

    ate_df = validate_estimates(
        ate_df,
        ATE_FILE.name
    )

    cate_df = validate_estimates(
        cate_df,
        CATE_FILE.name
    )

    cate_df["sample_size"] = pd.to_numeric(
        cate_df["sample_size"],
        errors="coerce"
    )

    if (
        cate_df["sample_size"].isna().any()
        or not cate_df["sample_size"].gt(0).all()
    ):
        raise ValueError(
            "CATE sample_size must contain positive numeric values."
        )

    return {
        "ate": ate_df,
        "cate": cate_df,
        "metadata": metadata
    }