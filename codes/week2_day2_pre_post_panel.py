from pathlib import Path
import os
import re
import pandas as pd


# ---------------------------------------------------------
# 1. PROJECT PATHS
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

OUTPUT_DIR = PROJECT_ROOT / "outputs"
REPORT_DIR = PROJECT_ROOT / "reports"


# ---------------------------------------------------------
# 2. CONFIGURATION
# ---------------------------------------------------------
# These settings can be supplied through the terminal.
# Leave intervention/treatment settings empty until confirmed
# by your project team.

INTERVENTION_DATE = os.getenv(
    "INTERVENTION_DATE", ""
).strip()

TREATED_MARKET_IDS = [
    value.strip()
    for value in os.getenv("TREATED_MARKET_IDS", "").split(",")
    if value.strip()
]


# ---------------------------------------------------------
# 3. HELPER FUNCTIONS
# ---------------------------------------------------------

def normalize_column_name(column_name):
    """Convert column names into a consistent format."""
    name = str(column_name).replace("\ufeff", "").strip().lower()
    name = re.sub(r"[^a-z0-9]+", "_", name)
    return name.strip("_")


def locate_input_file():
    """
    Find the Day 1 modeling panel first.
    If it is unavailable, search common dataset locations.
    INPUT_FILE can override the automatic search.
    """

    override = os.getenv("INPUT_FILE", "").strip()

    if override:
        input_path = Path(override)

        if not input_path.is_absolute():
            input_path = PROJECT_ROOT / input_path

        if input_path.is_file():
            return input_path

        raise FileNotFoundError(
            f"INPUT_FILE was set, but this file does not exist: "
            f"{input_path}"
        )

    candidates = [
        OUTPUT_DIR / "week2_day1_modeling_panel_candidate.csv",
        OUTPUT_DIR / "week2_day1_modeling_panel.csv",
        PROJECT_ROOT / "data" / "processed"
        / "regional_product_daily_aggregated_new.csv",
        PROJECT_ROOT / "data" / "cleaned"
        / "regional_product_daily_aggregated_new.csv",
        PROJECT_ROOT / "data" / "raw"
        / "regional_product_daily_aggregated_new.csv",
        PROJECT_ROOT / "data"
        / "regional_product_daily_aggregated_new.csv",
        PROJECT_ROOT / "regional_product_daily_aggregated_new.csv",
    ]

    for candidate in candidates:
        if candidate.is_file():
            return candidate

    ignored_directories = {
        ".git",
        ".venv",
        "venv",
        "node_modules",
        "__pycache__",
    }

    patterns = [
        "regional_product_daily_aggregated_new.csv",
        "*regional*product*daily*aggregated*.csv",
    ]

    for pattern in patterns:
        for candidate in PROJECT_ROOT.rglob(pattern):
            if not candidate.is_file():
                continue

            if any(
                part.lower() in ignored_directories
                for part in candidate.parts
            ):
                continue

            return candidate

    raise FileNotFoundError(
        "Could not find the input dataset.\n"
        "Expected the Day 1 candidate panel or a regional "
        "aggregated CSV.\n"
        "Place the dataset in the project, or set INPUT_FILE "
        "to its relative or absolute path."
    )


def find_column(data, environment_variable, aliases, required=True):
    """
    Find a source column using an explicit environment variable
    or a list of common column-name aliases.
    """

    override = os.getenv(environment_variable, "").strip()

    if override:
        selected = normalize_column_name(override)

        if selected not in data.columns:
            raise ValueError(
                f"{environment_variable} refers to '{selected}', "
                f"which was not found.\n"
                f"Available columns: {list(data.columns)}"
            )

        return selected

    for alias in aliases:
        if alias in data.columns:
            return alias

    if required:
        raise ValueError(
            f"Could not identify the source column for "
            f"{environment_variable}.\n"
            f"Available columns: {list(data.columns)}\n"
            f"Set {environment_variable} to the correct column name."
        )

    return None


def write_csv(data, path):
    """Save a CSV report and confirm its location."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(path, index=False)
    print(f"Created: {path.relative_to(PROJECT_ROOT)}")


# ---------------------------------------------------------
# 4. MAIN PROCESS
# ---------------------------------------------------------

def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    # Step 1: Load the input dataset
    input_path = locate_input_file()

    print(f"\nInput dataset: {input_path}")

    data = pd.read_csv(input_path)

    if data.empty:
        raise ValueError("The input dataset contains no records.")

    # Step 2: Standardize column names
    data.columns = [
        normalize_column_name(column)
        for column in data.columns
    ]

    if data.columns.duplicated().any():
        duplicates = data.columns[
            data.columns.duplicated()
        ].tolist()

        raise ValueError(
            "Column-name normalization created duplicate names: "
            f"{duplicates}. Rename the conflicting source columns."
        )

    print(f"Input rows: {len(data):,}")
    print(f"Input columns: {list(data.columns)}")

    # Step 3: Profile the original input columns
    input_profile = pd.DataFrame([
        {
            "column": column,
            "data_type": str(data[column].dtype),
            "missing_values": int(data[column].isna().sum()),
            "unique_non_missing_values": int(
                data[column].nunique(dropna=True)
            ),
        }
        for column in data.columns
    ])

    # Step 4: Identify the required source columns
    date_column = find_column(
        data,
        "DATE_COLUMN",
        [
            "date",
            "quote_date",
            "transaction_date",
            "order_date",
            "event_date",
            "observation_date",
            "timestamp",
            "ds",
            "day",
        ],
    )

    market_column = find_column(
        data,
        "MARKET_COLUMN",
        [
            "market_id",
            "region_id",
            "market",
            "region",
            "market_name",
            "region_name",
            "geography",
            "city",
            "country",
        ],
    )

    product_column = find_column(
        data,
        "PRODUCT_COLUMN",
        [
            "product_id",
            "product_code",
            "sku",
            "item_id",
            "product",
            "product_name",
        ],
        required=False,
    )

    # Do not automatically use competitor_price as the outcome.
    # The outcome must be the KPI agreed by the project team.
    outcome_column = find_column(
        data,
        "OUTCOME_COLUMN",
        [
            "outcome",
            "outcome_value",
            "sales",
            "total_sales",
            "sales_amount",
            "revenue",
            "net_sales",
            "transaction_count",
            "transactions",
            "transaction_volume",
            "units_sold",
            "quantity_sold",
            "demand",
            "total_trips",
            "completed_trips",
            "trip_count",
            "trips",
            "orders",
            "order_count",
            "bookings",
            "conversion_count",
            "conversion_rate",
            "gross_merchandise_value",
            "gmv",
        ],
    )

    print("\nDetected source columns:")
    print(f"Date:    {date_column}")
    print(f"Market:  {market_column}")
    print(f"Product: {product_column or 'Not found'}")
    print(f"Outcome: {outcome_column}")

    # Step 5: Create standardized panel fields
    data["date"] = pd.to_datetime(
        data[date_column],
        errors="coerce",
    ).dt.normalize()

    data["market_id"] = (
        data[market_column]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
    )

    if product_column:
        data["product_id"] = (
            data[product_column]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    # Convert the agreed outcome field to numeric.
    # Remove common formatting characters, not the meaning of the data.
    outcome_text = (
        data[outcome_column]
        .astype("string")
        .str.replace(",", "", regex=False)
        .str.replace("$", "", regex=False)
        .str.replace("₹", "", regex=False)
        .str.strip()
    )

    data["outcome"] = pd.to_numeric(
        outcome_text,
        errors="coerce",
    )

    # Step 6: Configure the intervention date
    intervention_date = None

    if INTERVENTION_DATE:
        try:
            intervention_date = pd.to_datetime(
                INTERVENTION_DATE,
                errors="raise",
            ).normalize()
        except (ValueError, TypeError) as error:
            raise ValueError(
                "INTERVENTION_DATE must be a valid date such as "
                "'2026-08-15'. Use the actual date approved by "
                "your project team."
            ) from error

    valid_dates = data["date"].notna()

    # Step 7: Label pre-treatment and post-treatment observations
    if intervention_date is not None:

        data["period"] = pd.Series(
            "UNKNOWN",
            index=data.index,
            dtype="string",
        )

        data.loc[
            valid_dates & (data["date"] < intervention_date),
            "period",
        ] = "PRE"

        data.loc[
            valid_dates & (data["date"] >= intervention_date),
            "period",
        ] = "POST"

        data["post_treatment"] = pd.Series(
            pd.NA,
            index=data.index,
            dtype="Int64",
        )

        data.loc[valid_dates, "post_treatment"] = (
            data.loc[valid_dates, "date"] >= intervention_date
        ).astype("int64")

        data["days_from_intervention"] = (
            data["date"] - intervention_date
        ).dt.days.astype("Int64")

    else:

        data["period"] = pd.Series(
            "UNASSIGNED",
            index=data.index,
            dtype="string",
        )

        data.loc[~valid_dates, "period"] = "UNKNOWN"

        data["post_treatment"] = pd.Series(
            pd.NA,
            index=data.index,
            dtype="Int64",
        )

        data["days_from_intervention"] = pd.Series(
            pd.NA,
            index=data.index,
            dtype="Int64",
        )

    # Step 8: Assign treated-market indicators
    if TREATED_MARKET_IDS:

        treated_ids_normalized = {
            market.strip().casefold()
            for market in TREATED_MARKET_IDS
        }

        normalized_market_values = (
            data["market_id"]
            .astype("string")
            .str.strip()
            .str.casefold()
        )

        data["is_treated_market"] = (
            normalized_market_values
            .isin(treated_ids_normalized)
            .astype("boolean")
        )

        data.loc[
            data["market_id"].isna(),
            "is_treated_market",
        ] = pd.NA

    else:

        data["is_treated_market"] = pd.Series(
            pd.NA,
            index=data.index,
            dtype="boolean",
        )

    # Step 9: Create the treatment indicator only when both
    # the intervention date and treated markets are configured.
    if intervention_date is not None and TREATED_MARKET_IDS:

        treated_boolean = data["is_treated_market"].astype("boolean")
        post_boolean = data["post_treatment"].astype("boolean")

        data["treatment"] = (
            treated_boolean & post_boolean
        ).astype("Int64")

    else:

        data["treatment"] = pd.Series(
            pd.NA,
            index=data.index,
            dtype="Int64",
        )

    # Step 10: Identify the panel's unique-key fields
    panel_keys = ["date", "market_id"]

    if product_column:
        panel_keys.append("product_id")

    # Do not silently remove duplicate observations.
    duplicate_mask = data.duplicated(
        subset=panel_keys,
        keep=False,
    )

    duplicate_records = data.loc[duplicate_mask].copy()

    if not duplicate_records.empty:
        duplicate_records = duplicate_records.sort_values(
            panel_keys,
            na_position="last",
        )

    duplicate_extra_rows = int(
        data.duplicated(
            subset=panel_keys,
            keep="first",
        ).sum()
    )

    duplicate_groups = int(
        data.groupby(
            panel_keys,
            dropna=False,
        ).size().gt(1).sum()
    )

    # Step 11: Generate the market/date coverage report
    market_coverage = (
        data.groupby("market_id", dropna=False)
        .agg(
            observations=("market_id", "size"),
            first_date=("date", "min"),
            last_date=("date", "max"),
            unique_dates=("date", "nunique"),
            missing_outcome_rows=(
                "outcome",
                lambda values: int(values.isna().sum()),
            ),
            pre_rows=(
                "period",
                lambda values: int((values == "PRE").sum()),
            ),
            post_rows=(
                "period",
                lambda values: int((values == "POST").sum()),
            ),
            unassigned_or_unknown_rows=(
                "period",
                lambda values: int(
                    values.isin(["UNASSIGNED", "UNKNOWN"]).sum()
                ),
            ),
        )
        .reset_index()
    )

    # Step 12: Generate the pre/post summary
    summary_rows = []

    for period_name in [
        "PRE",
        "POST",
        "UNASSIGNED",
        "UNKNOWN",
    ]:

        subset = data.loc[data["period"] == period_name]

        summary_rows.append({
            "period": period_name,
            "row_count": int(len(subset)),
            "unique_markets": int(
                subset["market_id"].nunique(dropna=True)
            ),
            "unique_dates": int(
                subset["date"].nunique(dropna=True)
            ),
            "non_missing_outcome_rows": int(
                subset["outcome"].notna().sum()
            ),
            "mean_outcome": (
                subset["outcome"].mean()
                if not subset.empty
                else pd.NA
            ),
        })

    pre_post_summary = pd.DataFrame(summary_rows)

    # Step 13: Create the quality summary
    min_date = data["date"].min()
    max_date = data["date"].max()

    quality_rows = [
        ("input_file", str(input_path)),
        ("input_rows", len(data)),
        ("input_columns", len(data.columns)),
        ("date_source_column", date_column),
        ("market_source_column", market_column),
        ("product_source_column", product_column or "NOT_FOUND"),
        ("outcome_source_column", outcome_column),
        ("panel_key_columns", ", ".join(panel_keys)),
        ("missing_date_rows", int(data["date"].isna().sum())),
        ("missing_market_rows", int(data["market_id"].isna().sum())),
        (
            "missing_product_rows",
            int(data["product_id"].isna().sum())
            if product_column
            else "PRODUCT COLUMN NOT FOUND",
        ),
        ("missing_outcome_rows", int(data["outcome"].isna().sum())),
        ("duplicate_panel_key_rows", int(len(duplicate_records))),
        ("duplicate_panel_key_groups", duplicate_groups),
        ("duplicate_extra_rows", duplicate_extra_rows),
        (
            "minimum_date",
            min_date.date().isoformat()
            if pd.notna(min_date)
            else "NOT_AVAILABLE",
        ),
        (
            "maximum_date",
            max_date.date().isoformat()
            if pd.notna(max_date)
            else "NOT_AVAILABLE",
        ),
        (
            "intervention_date",
            intervention_date.date().isoformat()
            if intervention_date is not None
            else "NOT_CONFIGURED",
        ),
        (
            "treated_market_ids",
            ", ".join(TREATED_MARKET_IDS)
            if TREATED_MARKET_IDS
            else "NOT_CONFIGURED",
        ),
        (
            "pre_post_labels_configured",
            "YES" if intervention_date is not None else "NO",
        ),
        (
            "treatment_indicator_configured",
            "YES"
            if intervention_date is not None and TREATED_MARKET_IDS
            else "NO",
        ),
    ]

    quality_summary = pd.DataFrame(
        quality_rows,
        columns=["metric", "value"],
    )

    # Step 14: Save the main panel and data-quality outputs
    write_csv(
        data,
        OUTPUT_DIR / "week2_day2_pre_post_panel.csv",
    )

    write_csv(
        duplicate_records,
        OUTPUT_DIR / "week2_day2_duplicate_panel_keys.csv",
    )

    write_csv(
        input_profile,
        REPORT_DIR / "week2_day2_input_column_profile.csv",
    )

    write_csv(
        quality_summary,
        REPORT_DIR / "week2_day2_panel_quality_summary.csv",
    )

    write_csv(
        market_coverage,
        REPORT_DIR / "week2_day2_market_date_coverage.csv",
    )

    write_csv(
        pre_post_summary,
        REPORT_DIR / "week2_day2_pre_post_summary.csv",
    )

    # Step 15: Write separate pre/post datasets only when
    # the team-approved intervention date has been provided.
    if intervention_date is not None:

        write_csv(
            data.loc[data["period"] == "PRE"].copy(),
            OUTPUT_DIR / "week2_day2_pre_treatment_panel.csv",
        )

        write_csv(
            data.loc[data["period"] == "POST"].copy(),
            OUTPUT_DIR / "week2_day2_post_treatment_panel.csv",
        )

    # Step 16: Document the schema and processing decisions
    schema_text = f"""# Week 2 Day 2: Pre/Post Treatment Panel

## Project
Causal Inference & Synthetic Control Engine for Algorithmic Pricing

## Owner
Sandeep Pal — Member 2

## Input
`{input_path}`

## Standardized fields
- `date`: parsed observation date, normalized to daily frequency.
- `market_id`: standardized market or region identifier.
- `product_id`: standardized product identifier when available.
- `outcome`: numeric version of the team-approved outcome KPI.
- `period`: PRE, POST, UNKNOWN, or UNASSIGNED.
- `post_treatment`: 0 before intervention, 1 on/after intervention, missing if not configured.
- `is_treated_market`: treated-market membership, missing if not configured.
- `treatment`: treated-market and post-intervention interaction, when configured.
- `days_from_intervention`: signed day difference from the intervention date.

## Panel key
`{", ".join(panel_keys)}`

## Configuration
- Intervention date: {intervention_date if intervention_date is not None else "NOT CONFIGURED"}
- Treated market IDs: {", ".join(TREATED_MARKET_IDS) if TREATED_MARKET_IDS else "NOT CONFIGURED"}

## Duplicate handling
Duplicate panel keys are exported for review. The script does not silently aggregate or delete duplicate records.

## Important limitations
- The intervention date and treated markets must be approved by the team.
- The outcome KPI must reflect the agreed causal question.
- Competitor price is not automatically treated as the outcome.
- If intervention settings are missing, the period is UNASSIGNED and separate pre/post files are not created.
- Review missing values, duplicate keys, and date coverage before using the panel for modeling.
"""

    schema_path = REPORT_DIR / "week2_day2_pre_post_panel_schema.md"
    schema_path.write_text(schema_text, encoding="utf-8")
    print(f"Created: {schema_path.relative_to(PROJECT_ROOT)}")

    # Step 17: Print a concise run summary
    print("\n" + "=" * 55)
    print("WEEK 2 DAY 2 PROCESSING SUMMARY")
    print("=" * 55)
    print(f"Input rows: {len(data):,}")
    print(f"Panel key: {', '.join(panel_keys)}")
    print(f"Duplicate-key rows: {len(duplicate_records):,}")
    print(f"Missing dates: {data['date'].isna().sum():,}")
    print(f"Missing market IDs: {data['market_id'].isna().sum():,}")
    print(f"Missing outcomes: {data['outcome'].isna().sum():,}")

    if intervention_date is None:
        print(
            "\nWARNING: Intervention date not configured. "
            "Pre/post periods remain unassigned."
        )

    if not TREATED_MARKET_IDS:
        print(
            "WARNING: Treated market IDs not configured. "
            "The treatment indicator remains unassigned."
        )

    if product_column is None:
        print(
            "WARNING: No product column was detected. "
            "The panel key currently uses date and market only."
        )

    if len(duplicate_records) > 0:
        print(
            "WARNING: Duplicate panel keys were found. "
            "Review the duplicate report; no records were removed."
        )

    if data["outcome"].isna().all():
        print(
            "WARNING: The outcome column has no usable numeric values. "
            "Check the outcome definition and source data."
        )

    print("\nProcessing completed.")
    print(f"Main panel: {OUTPUT_DIR / 'week2_day2_pre_post_panel.csv'}")


if __name__ == "__main__":
    main()
