
"""Donor eligibility checks for synthetic control analysis."""

from pathlib import Path
from typing import Any

import pandas as pd


DEFAULT_DATASET = (
    "data/processed/regional_transactions_cleaned.csv"
)

DEFAULT_MIN_PRE_PERIOD_DAYS = 30


class DonorEligibilityError(ValueError):
    """Raised when donor eligibility validation cannot proceed."""


def prepare_market_daily_data(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """Aggregate transactions into one row per market per date."""

    required = {
        "region_id",
        "region_name",
        "transaction_date",
        "revenue",
        "treatment_phase",
        "pricing_treatment_flag",
    }

    missing = required.difference(df.columns)

    if missing:
        raise DonorEligibilityError(
            f"Missing required columns: {sorted(missing)}"
        )

    if df.empty:
        raise DonorEligibilityError(
            "The input dataset is empty."
        )

    data = df.copy()

    data["transaction_date"] = pd.to_datetime(
        data["transaction_date"],
        errors="coerce",
    )

    if data["transaction_date"].isna().any():
        raise DonorEligibilityError(
            "The dataset contains invalid transaction dates."
        )

    if data[["region_id", "region_name"]].isna().any().any():
        raise DonorEligibilityError(
            "Region identifiers and names cannot be missing."
        )

    data["region_id"] = data["region_id"].astype(str)

    data["revenue"] = pd.to_numeric(
        data["revenue"],
        errors="coerce",
    )

    # Preserve invalid revenue information so affected market-days
    # can be flagged rather than silently ignored.
    data["_revenue_invalid"] = (
        data["revenue"].isna()
        | ~data["revenue"].map(
            lambda value: pd.notna(value)
            and value not in [float("inf"), float("-inf")]
        )
        | (data["revenue"] < 0)
    )

    daily = (
        data.groupby(
            ["region_id", "region_name", "transaction_date"],
            as_index=False,
        )
        .agg(
            revenue=("revenue", "sum"),
            transaction_count=("revenue", "size"),
            invalid_revenue_rows=("_revenue_invalid", "sum"),
            treatment_phase=("treatment_phase", "first"),
            pricing_treatment_flag=(
                "pricing_treatment_flag",
                "max",
            ),
        )
    )

    return daily


def check_donor_eligibility(
    df: pd.DataFrame,
    treated_market: str,
    intervention_date: str = "2026-07-01",
    pre_period_start: str = "2026-01-01",
    post_period_end: str = "2026-08-31",
    min_pre_period_days: int = DEFAULT_MIN_PRE_PERIOD_DAYS,
    min_post_period_days: int = 1,
) -> dict[str, Any]:
    """Evaluate potential donors for one treated-market analysis.

    Eligibility rules:
    - The candidate is not the selected treated market.
    - The candidate is not labelled as treated during the post-period.
    - It has sufficient pre-period observations.
    - Its pre-period revenue values are valid.
    - It has no duplicate market-date observations after aggregation.
    - It has at least one valid post-period observation.

    The minimum coverage thresholds are configurable.
    """

    if min_pre_period_days < 1 or min_post_period_days < 1:
        raise DonorEligibilityError(
            "Minimum coverage thresholds must be positive."
        )

    data = _prepare_daily_for_checks(df)

    treated_market = str(treated_market)

    intervention_date = pd.Timestamp(intervention_date)
    pre_period_start = pd.Timestamp(pre_period_start)
    post_period_end = pd.Timestamp(post_period_end)

    if pre_period_start >= intervention_date:
        raise DonorEligibilityError(
            "The pre-period must start before the intervention."
        )

    if post_period_end < intervention_date:
        raise DonorEligibilityError(
            "The post-period end cannot precede the intervention."
        )

    if treated_market not in set(data["region_id"]):
        raise DonorEligibilityError(
            f"Treated market {treated_market!r} was not found."
        )

    post_data = data[
        (data["transaction_date"] >= intervention_date)
        & (data["transaction_date"] <= post_period_end)
    ]

    # Exclude a region if it has any explicitly treated observations
    # during the intervention period.
    treated_regions_post = set(
        post_data.loc[
            (post_data["treatment_phase"] == "Treatment")
            & (post_data["pricing_treatment_flag"] == 1),
            "region_id",
        ]
    )

    candidate_regions = sorted(
        set(post_data.loc[
            (post_data["treatment_phase"] == "Control-period")
            & (post_data["pricing_treatment_flag"] == 0),
            "region_id",
        ])
        - treated_regions_post
        - {treated_market}
    )

    results = []

    for region_id in candidate_regions:
        region = data[data["region_id"] == region_id]

        pre = region[
            (region["transaction_date"] >= pre_period_start)
            & (region["transaction_date"] < intervention_date)
        ]

        post = region[
            (region["transaction_date"] >= intervention_date)
            & (region["transaction_date"] <= post_period_end)
        ]

        pre_count = len(pre)
        post_count = len(post)

        invalid_pre = int(pre["invalid_revenue_rows"].sum())
        invalid_post = int(post["invalid_revenue_rows"].sum())

        # Daily rows should be unique after grouping. This is retained
        # as an explicit defensive check for future input changes.
        duplicate_pre = int(
            pre.duplicated(
                subset=["region_id", "transaction_date"]
            ).sum()
        )

        reasons = []

        if pre_count < min_pre_period_days:
            reasons.append("insufficient_pre_period_observations")

        if post_count < min_post_period_days:
            reasons.append("insufficient_post_period_observations")

        if invalid_pre > 0:
            reasons.append("invalid_pre_period_revenue")

        if invalid_post > 0:
            reasons.append("invalid_post_period_revenue")

        if duplicate_pre > 0:
            reasons.append("duplicate_market_date_records")

        results.append(
            {
                "region_id": region_id,
                "region_name": region["region_name"].iloc[0],
                "pre_period_observations": pre_count,
                "post_period_observations": post_count,
                "invalid_pre_revenue_rows": invalid_pre,
                "invalid_post_revenue_rows": invalid_post,
                "duplicate_pre_market_dates": duplicate_pre,
                "eligible": len(reasons) == 0,
                "exclusion_reasons": reasons,
            }
        )

    diagnostics = pd.DataFrame(results)

    eligible = (
        diagnostics.loc[
            diagnostics["eligible"], "region_id"
        ].tolist()
        if not diagnostics.empty
        else []
    )

    return {
        "treated_market": treated_market,
        "intervention_date": intervention_date.date().isoformat(),
        "pre_period_start": pre_period_start.date().isoformat(),
        "pre_period_end": (
            intervention_date - pd.Timedelta(days=1)
        ).date().isoformat(),
        "post_period_end": post_period_end.date().isoformat(),
        "minimum_pre_period_observations": min_pre_period_days,
        "minimum_post_period_observations": min_post_period_days,
        "potential_donor_count": len(diagnostics),
        "eligible_donor_markets": eligible,
        "eligible_donor_count": len(eligible),
        "diagnostics": diagnostics,
    }


def _prepare_daily_for_checks(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """Prepare data and retain invalid revenue information."""

    required = {
        "region_id",
        "region_name",
        "transaction_date",
        "revenue",
        "treatment_phase",
        "pricing_treatment_flag",
    }

    missing = required.difference(df.columns)

    if missing:
        raise DonorEligibilityError(
            f"Missing required columns: {sorted(missing)}"
        )

    if df.empty:
        raise DonorEligibilityError(
            "The input dataset is empty."
        )

    data = df.copy()

    data["transaction_date"] = pd.to_datetime(
        data["transaction_date"],
        errors="coerce",
    )

    if data["transaction_date"].isna().any():
        raise DonorEligibilityError(
            "The dataset contains invalid transaction dates."
        )

    data["region_id"] = data["region_id"].astype(str)

    if data[["region_id", "region_name"]].isna().any().any():
        raise DonorEligibilityError(
            "Region identifiers and names cannot be missing."
        )

    data["revenue"] = pd.to_numeric(
        data["revenue"],
        errors="coerce",
    )

    data["_revenue_invalid"] = (
        data["revenue"].isna()
        | data["revenue"].isin([float("inf"), float("-inf")])
        | (data["revenue"] < 0)
    )

    daily = (
        data.groupby(
            ["region_id", "region_name", "transaction_date"],
            as_index=False,
        )
        .agg(
            revenue=("revenue", "sum"),
            transaction_count=("revenue", "size"),
            invalid_revenue_rows=("_revenue_invalid", "sum"),
            treatment_phase=("treatment_phase", "first"),
            pricing_treatment_flag=(
                "pricing_treatment_flag",
                "max",
            ),
        )
    )

    return daily


def load_and_check_donors(
    input_path: str | Path = DEFAULT_DATASET,
    treated_market: str = "R01",
    intervention_date: str = "2026-07-01",
    pre_period_start: str = "2026-01-01",
    post_period_end: str = "2026-08-31",
    min_pre_period_days: int = DEFAULT_MIN_PRE_PERIOD_DAYS,
) -> dict[str, Any]:
    """Load processed transactions and check donor eligibility."""

    input_path = Path(input_path)

    if not input_path.exists():
        raise FileNotFoundError(
            f"Processed dataset not found: {input_path}"
        )

    data = pd.read_csv(input_path)

    return check_donor_eligibility(
        data,
        treated_market=treated_market,
        intervention_date=intervention_date,
        pre_period_start=pre_period_start,
        post_period_end=post_period_end,
        min_pre_period_days=min_pre_period_days,
    )

