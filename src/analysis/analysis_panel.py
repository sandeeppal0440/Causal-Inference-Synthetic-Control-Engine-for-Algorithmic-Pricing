"""Reusable analysis-panel loading and schema validation."""

from pathlib import Path
from typing import Sequence

import pandas as pd


DEFAULT_DATASET = Path("data/processed/regional_transactions_cleaned.csv")

DEFAULT_COLUMNS = {
    "outcome": "revenue",
    "treatment": "pricing_treatment_flag",
    "date": "transaction_date",
    "region": "region_id",
    "product": "product_id",
}

DEFAULT_COVARIATES = [
    "demand_index",
    "inventory_level",
    "discount_pct",
    "promotion_flag",
    "dynamic_price_multiplier",
]

REQUIRED_ROLES = ("outcome", "treatment", "date", "region", "product")


class AnalysisPanelValidationError(ValueError):
    """Raised when the analysis dataset fails validation."""


def load_analysis_panel(
    path: str | Path = DEFAULT_DATASET,
    *,
    outcome: str = DEFAULT_COLUMNS["outcome"],
    treatment: str = DEFAULT_COLUMNS["treatment"],
    date: str = DEFAULT_COLUMNS["date"],
    region: str = DEFAULT_COLUMNS["region"],
    product: str = DEFAULT_COLUMNS["product"],
    covariates: Sequence[str] | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    regions: Sequence[str] | None = None,
    products: Sequence[str] | None = None,
) -> pd.DataFrame:
    """Load, validate, and optionally filter a causal analysis panel.

    The function returns a copy of the validated observations. It does not
    estimate treatment effects or aggregate transaction-level observations.
    """
    path = Path(path)

    if not path.is_file():
        raise FileNotFoundError(f"Analysis dataset not found: {path}")

    selected_covariates = list(
        DEFAULT_COVARIATES if covariates is None else covariates
    )

    role_columns = {
        "outcome": outcome,
        "treatment": treatment,
        "date": date,
        "region": region,
        "product": product,
    }

    for role, column in role_columns.items():
        if not isinstance(column, str) or not column.strip():
            raise AnalysisPanelValidationError(
                f"The {role} column name must be a non-empty string."
            )

    if len(set(role_columns.values())) != len(role_columns):
        raise AnalysisPanelValidationError(
            "Outcome, treatment, date, region, and product must use "
            "distinct column names."
        )

    if len(set(selected_covariates)) != len(selected_covariates):
        raise AnalysisPanelValidationError(
            "Covariate names must not contain duplicates."
        )

    if any(not isinstance(c, str) or not c.strip() for c in selected_covariates):
        raise AnalysisPanelValidationError(
            "Every covariate must have a non-empty column name."
        )

    if set(selected_covariates) & set(role_columns.values()):
        raise AnalysisPanelValidationError(
            "Covariates must not duplicate outcome, treatment, date, "
            "region, or product columns."
        )

    required_columns = list(role_columns.values()) + selected_covariates

    # Load only the fields needed for this analysis.
    try:
        header = pd.read_csv(path, nrows=0).columns.tolist()
    except (OSError, pd.errors.ParserError, UnicodeDecodeError) as exc:
        raise AnalysisPanelValidationError(
            f"Could not read the dataset header: {exc}"
        ) from exc

    missing_columns = sorted(set(required_columns) - set(header))
    if missing_columns:
        raise AnalysisPanelValidationError(
            "Dataset is missing required columns: "
            + ", ".join(missing_columns)
        )

    try:
        panel = pd.read_csv(path, usecols=required_columns)
    except (OSError, pd.errors.ParserError, UnicodeDecodeError) as exc:
        raise AnalysisPanelValidationError(
            f"Could not load the analysis dataset: {exc}"
        ) from exc

    if panel.empty:
        raise AnalysisPanelValidationError("The dataset contains no rows.")

    if panel[date].isna().any():
        raise AnalysisPanelValidationError(
            f"Date column '{date}' contains missing values."
        )

    try:
        panel[date] = pd.to_datetime(panel[date], errors="raise")
    except (ValueError, TypeError) as exc:
        raise AnalysisPanelValidationError(
            f"Date column '{date}' contains invalid dates."
        ) from exc

    if panel[role_columns["region"]].isna().any():
        raise AnalysisPanelValidationError(
            f"Region column '{region}' contains missing values."
        )

    if panel[role_columns["product"]].isna().any():
        raise AnalysisPanelValidationError(
            f"Product column '{product}' contains missing values."
        )

    if panel[outcome].isna().any():
        raise AnalysisPanelValidationError(
            f"Outcome column '{outcome}' contains missing values."
        )

    panel[outcome] = pd.to_numeric(panel[outcome], errors="coerce")

    if panel[outcome].isna().any():
        raise AnalysisPanelValidationError(
            f"Outcome column '{outcome}' must contain numeric values."
        )

    if not panel[outcome].map(lambda value: pd.notna(value) and abs(value) != float("inf")).all():
        raise AnalysisPanelValidationError(
            f"Outcome column '{outcome}' contains non-finite values."
        )

    treatment_values = panel[treatment].dropna().unique().tolist()
    if panel[treatment].isna().any():
        raise AnalysisPanelValidationError(
            f"Treatment column '{treatment}' contains missing values."
        )

    if not set(treatment_values).issubset({0, 1, False, True}):
        raise AnalysisPanelValidationError(
            f"Treatment column '{treatment}' must contain only 0/1 or "
            "boolean values."
        )

    panel[treatment] = panel[treatment].astype("int8")

    for covariate in selected_covariates:
        if panel[covariate].isna().any():
            raise AnalysisPanelValidationError(
                f"Covariate '{covariate}' contains missing values."
            )

        panel[covariate] = pd.to_numeric(panel[covariate], errors="coerce")

        if panel[covariate].isna().any():
            raise AnalysisPanelValidationError(
                f"Covariate '{covariate}' must contain numeric values."
            )

        if not panel[covariate].map(
            lambda value: pd.notna(value) and abs(value) != float("inf")
        ).all():
            raise AnalysisPanelValidationError(
                f"Covariate '{covariate}' contains non-finite values."
            )

    if start_date is not None:
        start = pd.to_datetime(start_date, errors="raise")
        panel = panel.loc[panel[date] >= start]

    if end_date is not None:
        end = pd.to_datetime(end_date, errors="raise")
        panel = panel.loc[panel[date] <= end]

    if start_date is not None and end_date is not None:
        if pd.to_datetime(start_date) > pd.to_datetime(end_date):
            raise AnalysisPanelValidationError(
                "start_date must be on or before end_date."
            )

    if regions is not None:
        panel = panel.loc[panel[region].isin(regions)]

    if products is not None:
        panel = panel.loc[panel[product].isin(products)]

    if panel.empty:
        raise AnalysisPanelValidationError(
            "No observations remain after applying the filters."
        )

    return panel.reset_index(drop=True)


def validate_analysis_panel(
    panel: pd.DataFrame,
    *,
    outcome: str = DEFAULT_COLUMNS["outcome"],
    treatment: str = DEFAULT_COLUMNS["treatment"],
    date: str = DEFAULT_COLUMNS["date"],
    region: str = DEFAULT_COLUMNS["region"],
    product: str = DEFAULT_COLUMNS["product"],
    covariates: Sequence[str] | None = None,
) -> dict:
    """Return a compact schema and readiness report for a loaded panel."""
    selected_covariates = list(
        DEFAULT_COVARIATES if covariates is None else covariates
    )

    required = [outcome, treatment, date, region, product] + selected_covariates
    missing = sorted(set(required) - set(panel.columns))

    if missing:
        raise AnalysisPanelValidationError(
            "Analysis panel is missing required columns: " + ", ".join(missing)
        )

    if panel.empty:
        raise AnalysisPanelValidationError("Analysis panel contains no rows.")

    return {
        "row_count": int(len(panel)),
        "column_count": int(len(panel.columns)),
        "date_min": str(panel[date].min().date()),
        "date_max": str(panel[date].max().date()),
        "region_count": int(panel[region].nunique()),
        "product_count": int(panel[product].nunique()),
        "treatment_values": sorted(
            int(value) for value in panel[treatment].dropna().unique()
        ),
        "outcome": outcome,
        "treatment": treatment,
        "date": date,
        "region": region,
        "product": product,
        "covariates": selected_covariates,
        "missing_values": {
            column: int(panel[column].isna().sum()) for column in required
        },
    }