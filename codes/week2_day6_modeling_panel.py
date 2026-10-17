
from pathlib import Path
import re
import pandas as pd

# ============================================================
# WEEK 2 - DAY 1
# Member 2: Sandeep Pal
# Task: Define and validate the modeling panel schema
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

OUTPUT_DIR = PROJECT_ROOT / "outputs"
REPORT_DIR = PROJECT_ROOT / "reports"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

# Preferred dataset first. The script also checks alternatives.
DATASET_NAMES = [
    "regional_product_daily_aggregated_new.csv",
    "regional_product_daily_aggregated.csv",
    "regional_daily_aggregated.csv",
    "regional_weekly_aggregated.csv",
]

SEARCH_DIRS = [
    PROJECT_ROOT / "data" / "processed",
    PROJECT_ROOT / "data" / "interim",
    PROJECT_ROOT / "data" / "raw",
    PROJECT_ROOT / "outputs",
    PROJECT_ROOT / "data",
    PROJECT_ROOT,
]

# Leave these as None for automatic detection.
# Set an override if you need a specific source column, e.g. "total_sales".
DATE_SOURCE_COLUMN = None
REGION_SOURCE_COLUMN = None
PRODUCT_SOURCE_COLUMN = None
OUTCOME_SOURCE_COLUMN = None

# Default unit: one region-product combination per date.
UNIT_GRAIN = "region_product"


# ============================================================
# 1. FIND THE INPUT DATASET
# ============================================================

def find_input_file():
    for filename in DATASET_NAMES:
        for folder in SEARCH_DIRS:
            candidate = folder / filename
            if candidate.is_file():
                return candidate

    # Fallback: search for a similarly named regional aggregate CSV.
    excluded_dirs = {".git", ".venv", "venv", "__pycache__"}

    for candidate in PROJECT_ROOT.rglob("*.csv"):
        if any(part in excluded_dirs for part in candidate.parts):
            continue

        filename = candidate.name.lower()

        if "regional" in filename and "aggregat" in filename:
            return candidate

    return None


# ============================================================
# 2. STANDARDIZE COLUMN NAMES
# ============================================================

def normalize_column_name(name):
    name = str(name).strip().lower()
    name = re.sub(r"[\s\-/]+", "_", name)
    name = re.sub(r"[^a-z0-9_]", "", name)
    name = re.sub(r"_+", "_", name).strip("_")
    return name


def standardize_columns(df):
    df = df.copy()
    df.columns = [normalize_column_name(c) for c in df.columns]

    duplicated_columns = df.columns[df.columns.duplicated()].tolist()

    if duplicated_columns:
        raise ValueError(
            "Column names became duplicated after standardization: "
            f"{duplicated_columns}. Rename these columns in the source file."
        )

    return df


# ============================================================
# 3. IDENTIFY SOURCE COLUMNS
# ============================================================

def resolve_column(columns, aliases, override=None):
    if override is not None:
        requested = normalize_column_name(override)

        if requested not in columns:
            raise ValueError(
                f"Configured source column '{requested}' was not found. "
                f"Available columns: {list(columns)}"
            )

        return requested

    for alias in aliases:
        normalized_alias = normalize_column_name(alias)

        if normalized_alias in columns:
            return normalized_alias

    return None


DATE_ALIASES = [
    "date", "ds", "day", "transaction_date", "sales_date",
    "order_date", "quote_date", "quote_timestamp", "timestamp",
    "datetime", "period_date", "week_start"
]

REGION_ALIASES = [
    "region_id", "region", "region_name", "market",
    "market_id", "geography", "city", "state", "country", "location"
]

PRODUCT_ALIASES = [
    "product_id", "product", "product_name", "sku",
    "item_id", "category_id", "category"
]

# Revenue/sales are preferred when available.
# Confirm the chosen outcome matches the team's causal question.
OUTCOME_ALIASES = [
    "revenue", "total_revenue", "sales", "total_sales",
    "sales_amount", "gmv", "quantity_sold", "units_sold",
    "quantity", "units", "orders", "order_count",
    "trips", "demand", "transactions"
]

OPTIONAL_ALIASES = {
    "own_price": [
        "own_price", "selling_price", "average_price",
        "avg_price", "price", "unit_price", "our_price",
        "product_price"
    ],
    "competitor_price": [
        "competitor_price", "avg_competitor_price",
        "mean_competitor_price", "competitor_avg_price"
    ],
    "discount_pct": [
        "discount_pct", "discount_percent", "discount",
        "promotion_discount"
    ],
    "promotion_flag": [
        "promotion_flag", "promo_flag", "is_promo",
        "promotion", "competitor_promo_flag"
    ],
    "quantity": [
        "quantity", "units_sold", "units", "sales_volume"
    ],
}


# ============================================================
# 4. CREATE A COLUMN PROFILE
# ============================================================

def create_column_profile(df):
    rows = []

    for column in df.columns:
        non_missing = df[column].dropna()

        sample_values = ", ".join(
            non_missing.astype(str).drop_duplicates().head(3).tolist()
        )

        rows.append({
            "column": column,
            "data_type": str(df[column].dtype),
            "missing_count": int(df[column].isna().sum()),
            "missing_pct": round(df[column].isna().mean() * 100, 2),
            "unique_values": int(df[column].nunique(dropna=True)),
            "sample_values": sample_values,
        })

    return pd.DataFrame(rows)


# ============================================================
# 5. STANDARDIZE NUMERIC VALUES
# ============================================================

def convert_to_numeric(series):
    cleaned = (
        series.astype("string")
        .str.replace(r"[$,]", "", regex=True)
        .str.replace("%", "", regex=False)
        .str.strip()
    )

    return pd.to_numeric(cleaned, errors="coerce")


# ============================================================
# 6. DEFINE THE PANEL SCHEMA
# ============================================================

def build_modeling_panel(df, input_file):
    date_col = resolve_column(
        df.columns, DATE_ALIASES, DATE_SOURCE_COLUMN
    )

    region_col = resolve_column(
        df.columns, REGION_ALIASES, REGION_SOURCE_COLUMN
    )

    product_col = resolve_column(
        df.columns, PRODUCT_ALIASES, PRODUCT_SOURCE_COLUMN
    )

    outcome_col = resolve_column(
        df.columns, OUTCOME_ALIASES, OUTCOME_SOURCE_COLUMN
    )

    missing_required = []

    if date_col is None:
        missing_required.append("date")

    if region_col is None:
        missing_required.append("region")

    if outcome_col is None:
        missing_required.append("outcome (e.g. revenue or quantity)")

    if missing_required:
        raise ValueError(
            "Could not identify required fields: "
            f"{missing_required}\n"
            f"Available columns: {list(df.columns)}\n"
            "Update the *_SOURCE_COLUMN settings near the top of this file."
        )

    # Standardize the observation date to a daily timestamp.
    date_values = (
        pd.to_datetime(df[date_col], errors="coerce", utc=True)
        .dt.tz_convert(None)
        .dt.normalize()
    )

    region_values = (
        df[region_col].astype("string").str.strip()
    )
    region_values = region_values.mask(region_values.eq(""), pd.NA)

    if product_col is not None:
        product_values = (
            df[product_col].astype("string").str.strip()
        )
        product_values = product_values.mask(
            product_values.eq(""), pd.NA
        )
    else:
        # Region-only datasets can still be inspected.
        product_values = pd.Series(
            "ALL_PRODUCTS", index=df.index, dtype="string"
        )

    outcome_values = convert_to_numeric(df[outcome_col])

    # Keep source columns, then add canonical modeling fields.
    panel = df.copy()
    panel["date"] = date_values
    panel["region_id"] = region_values
    panel["product_id"] = product_values
    panel["outcome"] = outcome_values

    if UNIT_GRAIN == "region_product" and product_col is not None:
        panel["market_id"] = (
            region_values.fillna("UNKNOWN_REGION")
            + "::"
            + product_values.fillna("UNKNOWN_PRODUCT")
        )
        effective_unit_grain = "region_product"
    else:
        panel["market_id"] = region_values
        effective_unit_grain = "region"

    # Add numeric covariates only when their source fields exist.
    optional_sources = {}

    for canonical_name, aliases in OPTIONAL_ALIASES.items():
        source_col = resolve_column(df.columns, aliases)

        if source_col is not None:
            optional_sources[canonical_name] = source_col
            panel[canonical_name] = convert_to_numeric(df[source_col])

    # Required core-field check. This flags rows instead of silently
    # deleting them from the candidate dataset.
    panel["missing_core_field_flag"] = (
        panel[["date", "region_id", "outcome"]]
        .isna()
        .any(axis=1)
        .astype("int8")
    )

    panel["missing_product_flag"] = (
        product_values.isna().astype("int8")
        if product_col is not None
        else 0
    )

    # The panel should normally have one row per market and date.
    duplicate_mask = panel.duplicated(
        subset=["market_id", "date"], keep=False
    )

    panel["panel_key_duplicate_flag"] = duplicate_mask.astype("int8")

    # Put modeling fields at the front for easier inspection.
    leading_columns = [
        "date",
        "market_id",
        "region_id",
        "product_id",
        "outcome",
        "own_price",
        "competitor_price",
        "discount_pct",
        "promotion_flag",
        "quantity",
        "missing_core_field_flag",
        "missing_product_flag",
        "panel_key_duplicate_flag",
    ]

    leading_columns = [
        column for column in leading_columns if column in panel.columns
    ]

    remaining_columns = [
        column for column in panel.columns
        if column not in leading_columns
    ]

    panel = panel[leading_columns + remaining_columns]

    # Save the candidate panel and the rows with duplicate keys.
    panel_file = OUTPUT_DIR / "week2_day1_modeling_panel_candidate.csv"
    duplicate_file = OUTPUT_DIR / "week2_day1_duplicate_panel_keys.csv"

    panel.to_csv(panel_file, index=False)

    panel.loc[duplicate_mask].to_csv(duplicate_file, index=False)

    # Build the schema documentation.
    schema_rows = [
        {
            "field": "date",
            "source_column": date_col,
            "required": "Yes",
            "status": "Mapped",
            "definition": "Daily observation date."
        },
        {
            "field": "region_id",
            "source_column": region_col,
            "required": "Yes",
            "status": "Mapped",
            "definition": "Geographic market identifier."
        },
        {
            "field": "product_id",
            "source_column": product_col or "Not available",
            "required": "Depends on unit grain",
            "status": (
                "Mapped" if product_col
                else "ALL_PRODUCTS assigned; confirm analysis grain"
            ),
            "definition": "Product identifier used for market-product units."
        },
        {
            "field": "market_id",
            "source_column": "Derived",
            "required": "Yes",
            "status": f"Created at {effective_unit_grain} grain",
            "definition": "Unit identifier used with date as the panel key."
        },
        {
            "field": "outcome",
            "source_column": outcome_col,
            "required": "Yes",
            "status": "Mapped; confirm intended causal outcome",
            "definition": "Numeric outcome used for causal analysis."
        },
    ]

    for canonical_name in OPTIONAL_ALIASES:
        source = optional_sources.get(canonical_name)

        schema_rows.append({
            "field": canonical_name,
            "source_column": source or "Not available",
            "required": "Optional / confirm with team",
            "status": "Mapped" if source else "Not found",
            "definition": "Potential pricing covariate or model feature."
        })

    # These are deliberately not assigned on Day 1.
    schema_rows.extend([
        {
            "field": "is_treated",
            "source_column": "To be defined",
            "required": "Before causal estimation",
            "status": "Pending team decision",
            "definition": "1 for the treated unit; 0 for donor/control units."
        },
        {
            "field": "post_treatment",
            "source_column": "To be defined",
            "required": "Before causal estimation",
            "status": "Pending intervention date",
            "definition": "1 on/after the agreed intervention date."
        },
        {
            "field": "pre_treatment",
            "source_column": "Derived later",
            "required": "For Synthetic Control",
            "status": "Not generated on Day 1",
            "definition": "Observations before the agreed intervention date."
        },
    ])

    schema_df = pd.DataFrame(schema_rows)

    schema_csv = REPORT_DIR / "week2_day1_modeling_panel_schema.csv"
    schema_md = REPORT_DIR / "week2_day1_modeling_panel_schema.md"
    profile_file = REPORT_DIR / "week2_day1_input_column_profile.csv"
    quality_file = REPORT_DIR / "week2_day1_panel_quality_summary.csv"

    schema_df.to_csv(schema_csv, index=False)

    # Build quality summary.
    valid_dates = date_values.dropna()
    duplicate_key_groups = (
        panel.loc[duplicate_mask, ["market_id", "date"]]
        .drop_duplicates()
        .shape[0]
    )

    summary_rows = [
        {"metric": "input_file", "value": str(input_file.relative_to(PROJECT_ROOT))},
        {"metric": "input_rows", "value": len(df)},
        {"metric": "input_columns", "value": len(df.columns)},
        {"metric": "unique_markets", "value": panel["market_id"].nunique()},
        {"metric": "unique_dates", "value": date_values.nunique()},
        {
            "metric": "date_start",
            "value": str(valid_dates.min().date()) if not valid_dates.empty else "No valid dates"
        },
        {
            "metric": "date_end",
            "value": str(valid_dates.max().date()) if not valid_dates.empty else "No valid dates"
        },
        {"metric": "rows_missing_date_region_or_outcome",
         "value": int(panel["missing_core_field_flag"].sum())},
        {"metric": "rows_missing_product",
         "value": int(panel["missing_product_flag"].sum())},
        {"metric": "rows_in_duplicate_market_date_groups",
         "value": int(duplicate_mask.sum())},
        {"metric": "duplicate_market_date_groups",
         "value": int(duplicate_key_groups)},
        {"metric": "selected_outcome_source", "value": outcome_col},
        {"metric": "selected_unit_grain", "value": effective_unit_grain},
    ]

    pd.DataFrame(summary_rows).to_csv(quality_file, index=False)

    # Write a readable handoff document.
    schema_markdown = f"""# Week 2 - Day 1: Modeling Panel Schema

**Owner:** Sandeep Pal (Member 2)

## Input and panel definition

- Input dataset: `{input_file.relative_to(PROJECT_ROOT)}`
- Observation grain: one row per `{effective_unit_grain}` and date
- Panel key: `market_id` + `date`
- Region source column: `{region_col}`
- Product source column: `{product_col or "not available"}`
- Date source column: `{date_col}`
- Outcome source column selected: `{outcome_col}`

**Confirm the outcome with the team before causal estimation.**
Revenue is preferred by the automatic selection logic when present.
If the causal question is about demand/units sold, configure that column explicitly.

## Modeling fields

- `date`: standardized observation date
- `region_id`: geographic market identifier
- `product_id`: product identifier, if available
- `market_id`: derived panel unit identifier
- `outcome`: numeric outcome variable
- `own_price`, `competitor_price`, `discount_pct`,
  `promotion_flag`, `quantity`: included only when source columns exist
- `is_treated`: to be defined once the treated unit is agreed
- `post_treatment`: to be defined once the intervention date is agreed
- `pre_treatment`: to be derived after the intervention date is agreed

## Validation rules

1. Date, region, and outcome must be identifiable.
2. Date values must be parseable.
3. The outcome must be numeric.
4. A market-date pair should normally be unique.
5. Missing core fields and duplicate market-date keys are flagged.
6. The script preserves rows and flags issues rather than silently deleting them.

## Day 1 boundary

This script defines and audits the schema. It does not select the treated market,
invent an intervention date, fit Synthetic Control, or estimate a DML effect.

Review the quality summary before using the candidate panel for modeling.
"""

    schema_md.write_text(schema_markdown, encoding="utf-8")

    print("\n========== WEEK 2 DAY 1 COMPLETE ==========")
    print(f"Input dataset : {input_file}")
    print(f"Rows          : {len(df)}")
    print(f"Date column   : {date_col}")
    print(f"Region column : {region_col}")
    print(f"Product column: {product_col}")
    print(f"Outcome column: {outcome_col}")
    print(f"Unit grain    : {effective_unit_grain}")
    print("\nGenerated files:")
    print(f"  {panel_file}")
    print(f"  {duplicate_file}")
    print(f"  {schema_csv}")
    print(f"  {schema_md}")
    print(f"  {quality_file}")
    print(f"  {profile_file}")

    print("\nNext: inspect the quality summary and duplicate-key file.")
    print("Do not estimate treatment effects until treatment details are agreed.")


# ============================================================
# 7. MAIN ENTRY POINT
# ============================================================

def main():
    input_file = find_input_file()

    if input_file is None:
        expected_path = (
            PROJECT_ROOT
            / "data"
            / "processed"
            / "regional_product_daily_aggregated_new.csv"
        )

        raise FileNotFoundError(
            "Regional aggregated dataset was not found.\n"
            f"Place it at: {expected_path}\n"
            "Or update DATASET_NAMES / SEARCH_DIRS near the top of this script."
        )

    print(f"Loading dataset: {input_file}")

    df = pd.read_csv(input_file, low_memory=False)

    if df.empty:
        raise ValueError("The input dataset contains no rows.")

    df = standardize_columns(df)

    # Save a profile of the source columns before building the panel.
    profile = create_column_profile(df)
    profile_file = REPORT_DIR / "week2_day1_input_column_profile.csv"
    profile.to_csv(profile_file, index=False)

    print(f"Loaded rows: {len(df)}")
    print(f"Columns found: {list(df.columns)}")

    build_modeling_panel(df, input_file)


if __name__ == "__main__":
    main()