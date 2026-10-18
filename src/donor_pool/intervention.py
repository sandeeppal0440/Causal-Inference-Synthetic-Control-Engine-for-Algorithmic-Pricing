
"""Define treatment periods and identify potential donor markets.

This module supports reusable treated-market analyses for the
Causal Inference and Synthetic Control Engine for Algorithmic Pricing.
"""

from pathlib import Path
from typing import Any

import pandas as pd


DEFAULT_DATASET = (
    "data/processed/regional_transactions_cleaned.csv"
)

DEFAULT_INTERVENTION_DATE = "2026-07-01"
DEFAULT_PRE_PERIOD_START = "2026-01-01"
DEFAULT_POST_PERIOD_END = "2026-08-31"

TREATMENT_PHASE = "Treatment"
CONTROL_PHASE = "Control-period"
PRE_TREATMENT_PHASE = "Pre-treatment"


class InterventionDefinitionError(ValueError):
    """Raised when intervention or market definitions are invalid."""


def _validate_columns(df: pd.DataFrame) -> None:
    """Validate the minimum columns required for market selection."""

    required_columns = {
        "region_id",
        "region_name",
        "transaction_date",
        "treatment_phase",
        "pricing_treatment_flag",
    }

    missing = required_columns.difference(df.columns)

    if missing:
        raise InterventionDefinitionError(
            f"Missing required columns: {sorted(missing)}"
        )


def _prepare_data(df: pd.DataFrame) -> pd.DataFrame:
    """Validate and prepare a copy of the transaction dataset."""

    if not isinstance(df, pd.DataFrame):
        raise InterventionDefinitionError(
            "Input must be a pandas DataFrame."
        )

    if df.empty:
        raise InterventionDefinitionError(
            "Input dataset is empty."
        )

    _validate_columns(df)

    data = df.copy()

    if data["region_id"].isna().any():
        raise InterventionDefinitionError(
            "Region identifiers must not be missing."
        )

    if data["region_name"].isna().any():
        raise InterventionDefinitionError(
            "Region names must not be missing."
        )

    data["transaction_date"] = pd.to_datetime(
        data["transaction_date"],
        errors="coerce",
    )

    if data["transaction_date"].isna().any():
        raise InterventionDefinitionError(
            "Missing or invalid transaction dates were found."
        )

    if data["treatment_phase"].isna().any():
        raise InterventionDefinitionError(
            "Treatment phases must not be missing."
        )

    valid_flags = data["pricing_treatment_flag"].isin([0, 1])

    if not valid_flags.all():
        raise InterventionDefinitionError(
            "Pricing treatment flags must contain only 0 or 1."
        )

    # A region ID must map consistently to one region name.
    name_counts = data.groupby("region_id")["region_name"].nunique()

    if (name_counts > 1).any():
        raise InterventionDefinitionError(
            "A region ID maps to multiple region names."
        )

    return data


def identify_treated_markets(df: pd.DataFrame) -> list[str]:
    """Return market IDs with observations labelled as treated."""

    data = _prepare_data(df)

    treated = data[
        (data["treatment_phase"] == TREATMENT_PHASE)
        & (data["pricing_treatment_flag"] == 1)
    ]

    return sorted(treated["region_id"].astype(str).unique().tolist())


def identify_potential_donors(
    df: pd.DataFrame,
    treated_market: str,
    intervention_date: str = DEFAULT_INTERVENTION_DATE,
) -> list[str]:
    """Identify potential donors for one treated market.

    Markets that have treated observations on or after the specified
    intervention date are excluded from the donor pool.

    This function identifies potential donors only. Full donor
    eligibility checks are implemented separately.
    """

    data = _prepare_data(df)

    treated_market = str(treated_market)

    if treated_market not in set(data["region_id"].astype(str)):
        raise InterventionDefinitionError(
            f"Treated market {treated_market!r} was not found."
        )

    intervention_date = pd.Timestamp(intervention_date)

    if intervention_date.tz is not None:
        raise InterventionDefinitionError(
            "Use a timezone-naive intervention date."
        )

    post_period = data[
        data["transaction_date"] >= intervention_date
    ]

    treated_after_intervention = set(
        post_period.loc[
            (post_period["treatment_phase"] == TREATMENT_PHASE)
            & (post_period["pricing_treatment_flag"] == 1),
            "region_id",
        ].astype(str)
    )

    # Only markets explicitly labelled as control-period are candidates.
    control_after_intervention = set(
        post_period.loc[
            (post_period["treatment_phase"] == CONTROL_PHASE)
            & (post_period["pricing_treatment_flag"] == 0),
            "region_id",
        ].astype(str)
    )

    # Exclude every market that shows treatment during the post-period.
    eligible_candidates = (
        control_after_intervention - treated_after_intervention
    )

    # Never include the selected treated market as its own donor.
    eligible_candidates.discard(treated_market)

    return sorted(eligible_candidates)


def define_intervention(
    df: pd.DataFrame,
    treated_market: str,
    intervention_date: str = DEFAULT_INTERVENTION_DATE,
    pre_period_start: str = DEFAULT_PRE_PERIOD_START,
    post_period_end: str = DEFAULT_POST_PERIOD_END,
) -> dict[str, Any]:
    """Define one treated-market analysis and its potential donor pool."""

    data = _prepare_data(df)

    treated_market = str(treated_market)

    market_ids = set(data["region_id"].astype(str))

    if treated_market not in market_ids:
        raise InterventionDefinitionError(
            f"Treated market {treated_market!r} was not found."
        )

    intervention_date = pd.Timestamp(intervention_date)
    pre_period_start = pd.Timestamp(pre_period_start)
    post_period_end = pd.Timestamp(post_period_end)

    for label, date in (
        ("intervention_date", intervention_date),
        ("pre_period_start", pre_period_start),
        ("post_period_end", post_period_end),
    ):
        if date.tz is not None:
            raise InterventionDefinitionError(
                f"{label} must be timezone-naive."
            )

    if pre_period_start >= intervention_date:
        raise InterventionDefinitionError(
            "The pre-period must start before the intervention date."
        )

    if post_period_end < intervention_date:
        raise InterventionDefinitionError(
            "The post-period end cannot precede the intervention."
        )

    data_start = data["transaction_date"].min()
    data_end = data["transaction_date"].max()

    if pre_period_start < data_start:
        raise InterventionDefinitionError(
            "The requested pre-period starts before available data."
        )

    if post_period_end > data_end:
        raise InterventionDefinitionError(
            "The requested post-period ends after available data."
        )

    treated_rows = data[
        (data["region_id"].astype(str) == treated_market)
        & (data["treatment_phase"] == TREATMENT_PHASE)
        & (data["pricing_treatment_flag"] == 1)
    ]

    if treated_rows.empty:
        raise InterventionDefinitionError(
            f"Market {treated_market!r} has no treated observations."
        )

    # Verify that the selected market is treated during the requested
    # intervention period.
    intervention_rows = treated_rows[
        treated_rows["transaction_date"] >= intervention_date
    ]

    if intervention_rows.empty:
        raise InterventionDefinitionError(
            f"Market {treated_market!r} has no treated observations "
            "on or after the intervention date."
        )

    region_name = (
        data.loc[
            data["region_id"].astype(str) == treated_market,
            "region_name",
        ]
        .iloc[0]
    )

    donors = identify_potential_donors(
        data,
        treated_market=treated_market,
        intervention_date=intervention_date.isoformat(),
    )

    donor_names = (
        data[data["region_id"].astype(str).isin(donors)]
        [["region_id", "region_name"]]
        .drop_duplicates("region_id")
        .set_index("region_id")["region_name"]
        .to_dict()
    )

    return {
        "treated_market": treated_market,
        "treated_market_name": region_name,
        "intervention_date": intervention_date.date().isoformat(),
        "pre_period_start": pre_period_start.date().isoformat(),
        "pre_period_end": (
            intervention_date - pd.Timedelta(days=1)
        ).date().isoformat(),
        "post_period_start": intervention_date.date().isoformat(),
        "post_period_end": post_period_end.date().isoformat(),
        "potential_donor_markets": donors,
        "potential_donor_names": donor_names,
    }


def load_and_define_markets(
    input_path: str | Path = DEFAULT_DATASET,
    treated_market: str | None = None,
    intervention_date: str = DEFAULT_INTERVENTION_DATE,
    pre_period_start: str = DEFAULT_PRE_PERIOD_START,
    post_period_end: str = DEFAULT_POST_PERIOD_END,
) -> dict[str, Any] | list[dict[str, Any]]:
    """Load a processed dataset and define one or all treated markets.

    If treated_market is supplied, returns one analysis configuration.
    Otherwise, returns one configuration per detected treated market.
    """

    input_path = Path(input_path)

    if not input_path.exists():
        raise FileNotFoundError(
            f"Processed dataset not found: {input_path}"
        )

    data = pd.read_csv(input_path)
    data = _prepare_data(data)

    if treated_market is not None:
        return define_intervention(
            data,
            treated_market=treated_market,
            intervention_date=intervention_date,
            pre_period_start=pre_period_start,
            post_period_end=post_period_end,
        )

    treated_markets = identify_treated_markets(data)

    if not treated_markets:
        raise InterventionDefinitionError(
            "No treated markets were found."
        )

    return [
        define_intervention(
            data,
            treated_market=market,
            intervention_date=intervention_date,
            pre_period_start=pre_period_start,
            post_period_end=post_period_end,
        )
        for market in treated_markets
    ]

