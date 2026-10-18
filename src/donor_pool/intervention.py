"""Define intervention timing and identify treated and potential donor markets."""

from pathlib import Path

import pandas as pd


INTERVENTION_DATE = pd.Timestamp("2026-07-01")
PRE_PERIOD_START = pd.Timestamp("2026-01-01")
PRE_PERIOD_END = INTERVENTION_DATE - pd.Timedelta(days=1)
POST_PERIOD_END = pd.Timestamp("2026-08-31")

TREATMENT_PHASE = "Treatment"
CONTROL_PHASE = "Control-period"


class InterventionDefinitionError(ValueError):
    """Raised when the intervention definition is invalid."""


def define_markets(df: pd.DataFrame) -> dict:
    """Identify treated markets and potential donor markets.

    The input must contain region_id, region_name, transaction_date,
    treatment_phase, and pricing_treatment_flag.

    Returns market assignments and intervention-period metadata.
    """

    required_columns = {
        "region_id",
        "region_name",
        "transaction_date",
        "treatment_phase",
        "pricing_treatment_flag",
    }

    missing_columns = required_columns.difference(df.columns)

    if missing_columns:
        raise InterventionDefinitionError(
            f"Missing required columns: {sorted(missing_columns)}"
        )

    if df.empty:
        raise InterventionDefinitionError("Input dataset is empty.")

    data = df.copy()

    data["transaction_date"] = pd.to_datetime(
        data["transaction_date"], errors="coerce"
    )

    if data["transaction_date"].isna().any():
        raise InterventionDefinitionError(
            "Dataset contains missing or invalid transaction dates."
        )

    if data[["region_id", "region_name"]].isna().any().any():
        raise InterventionDefinitionError(
            "Region identifiers and names must not be missing."
        )

    if data["pricing_treatment_flag"].isna().any():
        raise InterventionDefinitionError(
            "Pricing treatment flags must not be missing."
        )

    valid_flags = data["pricing_treatment_flag"].isin([0, 1])

    if not valid_flags.all():
        raise InterventionDefinitionError(
            "Pricing treatment flags must be 0 or 1."
        )

    treated_rows = data[
        (data["treatment_phase"] == TREATMENT_PHASE)
        & (data["pricing_treatment_flag"] == 1)
    ]

    control_rows = data[
        (data["treatment_phase"] == CONTROL_PHASE)
        & (data["pricing_treatment_flag"] == 0)
    ]

    if treated_rows.empty:
        raise InterventionDefinitionError(
            "No treated observations were found."
        )

    if control_rows.empty:
        raise InterventionDefinitionError(
            "No control-period observations were found."
        )

    treated_markets = sorted(treated_rows["region_id"].unique().tolist())

    control_markets = sorted(control_rows["region_id"].unique().tolist())

    treated_names = (
        treated_rows[["region_id", "region_name"]]
        .drop_duplicates()
        .set_index("region_id")["region_name"]
        .to_dict()
    )

    control_names = (
        control_rows[["region_id", "region_name"]]
        .drop_duplicates()
        .set_index("region_id")["region_name"]
        .to_dict()
    )

    # Exclude all treated markets from the potential donor pool.
    donor_ids = sorted(set(control_markets) - set(treated_markets))

    donor_names = {
        region_id: control_names[region_id]
        for region_id in donor_ids
    }

    return {
        "intervention_date": INTERVENTION_DATE.date().isoformat(),
        "pre_period_start": PRE_PERIOD_START.date().isoformat(),
        "pre_period_end": PRE_PERIOD_END.date().isoformat(),
        "post_period_end": POST_PERIOD_END.date().isoformat(),
        "treated_markets": treated_markets,
        "treated_market_names": treated_names,
        "potential_donor_markets": donor_ids,
        "potential_donor_names": donor_names,
    }


def load_and_define_markets(
    input_path: str | Path = "data/processed/regional_transactions_cleaned.csv",
) -> dict:
    """Load the processed transaction dataset and define market roles."""

    input_path = Path(input_path)

    if not input_path.exists():
        raise FileNotFoundError(
            f"Processed dataset not found: {input_path}"
        )

    df = pd.read_csv(input_path)

    return define_markets(df)