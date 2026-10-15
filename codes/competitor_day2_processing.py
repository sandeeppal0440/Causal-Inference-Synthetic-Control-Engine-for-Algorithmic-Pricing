from pathlib import Path

import numpy as np
import pandas as pd


# ============================================================
# 1. PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = (
    PROJECT_ROOT
    / "outputs"
    / "day1_competitor_pricing_ingested.csv"
)

OUTPUT_DIR = PROJECT_ROOT / "outputs"
REPORT_DIR = PROJECT_ROOT / "reports"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

CLEAN_OUTPUT_FILE = (
    OUTPUT_DIR
    / "day2_competitor_pricing_clean.csv"
)

AGG_OUTPUT_FILE = (
    OUTPUT_DIR
    / "day2_competitor_daily_agg.csv"
)

REPORT_FILE = (
    REPORT_DIR
    / "day2_competitor_cleaning_summary.csv"
)


# ============================================================
# 2. LOAD DAY-1 OUTPUT
# ============================================================

def load_day1_data(file_path):
    """
    Load the standardized competitor-pricing dataset
    created on Day 1.
    """

    print("\n========================================")
    print("LOADING DAY-1 COMPETITOR DATA")
    print("========================================")

    if not file_path.exists():
        raise FileNotFoundError(
            f"\nInput file not found:\n{file_path}\n"
            "Please run the Day-1 ingestion script first."
        )

    df = pd.read_csv(file_path)

    print("Dataset loaded successfully.")
    print(f"Rows    : {len(df)}")
    print(f"Columns : {len(df.columns)}")

    return df


# ============================================================
# 3. STANDARDIZE IMPORTANT DATA TYPES
# ============================================================

def prepare_data_types(df):
    """
    Make sure important columns have the correct
    data type before Day-2 processing.
    """

    df = df.copy()

    # Convert quote date
    df["quote_date"] = pd.to_datetime(
        df["quote_date"],
        errors="coerce"
    )

    # Convert timestamp if available
    if "quote_timestamp" in df.columns:
        df["quote_timestamp"] = pd.to_datetime(
            df["quote_timestamp"],
            errors="coerce"
        )

    # Convert numeric columns
    numeric_columns = [
        "competitor_price",
        "competitor_discount_pct",
        "competitor_promo_flag"
    ]

    for column in numeric_columns:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    # Standardize important text fields
    text_columns = [
        "quote_id",
        "region_id",
        "region_name",
        "product_id",
        "product_name",
        "competitor_id",
        "competitor_stock_status",
        "scrape_source"
    ]

    for column in text_columns:

        if column in df.columns:

            df[column] = (
                df[column]
                .astype("string")
                .str.strip()
            )

    return df


# ============================================================
# 4. REMOVE EXACT DUPLICATES
# ============================================================

def remove_exact_duplicates(df):
    """
    Remove rows that are completely duplicated.

    We also check whether duplicate quote IDs remain
    after exact duplicates are removed.
    """

    df = df.copy()

    rows_before = len(df)

    # Remove complete duplicate records
    df = df.drop_duplicates().copy()

    rows_after = len(df)

    duplicates_removed = (
        rows_before - rows_after
    )

    print("\n========================================")
    print("DUPLICATE CHECK")
    print("========================================")

    print(
        f"Rows before duplicate removal : "
        f"{rows_before}"
    )

    print(
        f"Rows after duplicate removal  : "
        f"{rows_after}"
    )

    print(
        f"Exact duplicate rows removed  : "
        f"{duplicates_removed}"
    )

    # Check duplicate quote IDs again
    duplicate_quote_ids = df[
        df.duplicated(
            subset=["quote_id"],
            keep=False
        )
    ]

    if not duplicate_quote_ids.empty:

        print(
            "\nWARNING: Conflicting duplicate "
            "quote IDs still exist."
        )

        print(
            duplicate_quote_ids[
                [
                    "quote_id",
                    "quote_date",
                    "region_id",
                    "product_id",
                    "competitor_id",
                    "competitor_price"
                ]
            ].head(20)
        )

        raise ValueError(
            "Duplicate quote IDs remain after "
            "exact duplicate removal."
        )

    print(
        "No conflicting duplicate quote IDs remain."
    )

    return df, duplicates_removed


# ============================================================
# 5. CLEAN COMPETITOR PRICES
# ============================================================

def clean_competitor_prices(df):
    """
    Handle missing and invalid competitor prices.

    Imputation strategy:

    Level 1:
    Median price for the same
    Region + Product + Competitor.

    Level 2:
    Median price for the same
    Product + Competitor.

    Level 3:
    Overall competitor-price median.

    We retain flags so that imputed values
    can be identified later.
    """

    df = df.copy()

    # Flag values that were missing originally
    df["price_was_missing_flag"] = (
        df["competitor_price"]
        .isna()
        .astype(int)
    )

    # Identify invalid prices
    df["invalid_price_flag"] = (
        (
            df["competitor_price"].notna()
        )
        &
        (
            df["competitor_price"] <= 0
        )
    ).astype(int)

    # Convert invalid prices to NaN first
    df.loc[
        df["competitor_price"] <= 0,
        "competitor_price"
    ] = np.nan

    missing_before = (
        df["competitor_price"]
        .isna()
        .sum()
    )

    print("\n========================================")
    print("COMPETITOR PRICE CLEANING")
    print("========================================")

    print(
        f"Missing/invalid prices before cleaning: "
        f"{missing_before}"
    )

    # ----------------------------------------
    # Create imputation tracking columns
    # ----------------------------------------

    df["price_imputed_flag"] = 0

    df["price_imputation_level"] = (
        "Not Imputed"
    )

    # ----------------------------------------
    # LEVEL 1
    # Region + Product + Competitor Median
    # ----------------------------------------

    group_columns = [
        "region_id",
        "product_id",
        "competitor_id"
    ]

    group_median = (
        df
        .groupby(group_columns)[
            "competitor_price"
        ]
        .transform("median")
    )

    level1_mask = (
        df["competitor_price"].isna()
        &
        group_median.notna()
    )

    df.loc[
        level1_mask,
        "competitor_price"
    ] = group_median[level1_mask]

    df.loc[
        level1_mask,
        "price_imputed_flag"
    ] = 1

    df.loc[
        level1_mask,
        "price_imputation_level"
    ] = "Region-Product-Competitor Median"

    # ----------------------------------------
    # LEVEL 2
    # Product + Competitor Median
    # ----------------------------------------

    product_competitor_median = (
        df
        .groupby(
            [
                "product_id",
                "competitor_id"
            ]
        )["competitor_price"]
        .transform("median")
    )

    level2_mask = (
        df["competitor_price"].isna()
        &
        product_competitor_median.notna()
    )

    df.loc[
        level2_mask,
        "competitor_price"
    ] = (
        product_competitor_median[
            level2_mask
        ]
    )

    df.loc[
        level2_mask,
        "price_imputed_flag"
    ] = 1

    df.loc[
        level2_mask,
        "price_imputation_level"
    ] = "Product-Competitor Median"

    # ----------------------------------------
    # LEVEL 3
    # Overall Median
    # ----------------------------------------

    overall_median = (
        df["competitor_price"]
        .median()
    )

    level3_mask = (
        df["competitor_price"]
        .isna()
    )

    df.loc[
        level3_mask,
        "competitor_price"
    ] = overall_median

    df.loc[
        level3_mask,
        "price_imputed_flag"
    ] = 1

    df.loc[
        level3_mask,
        "price_imputation_level"
    ] = "Global Median"

    missing_after = (
        df["competitor_price"]
        .isna()
        .sum()
    )

    total_imputed = (
        df["price_imputed_flag"]
        .sum()
    )

    print(
        f"Prices imputed              : "
        f"{total_imputed}"
    )

    print(
        f"Missing prices after cleaning: "
        f"{missing_after}"
    )

    return (
        df,
        missing_before,
        missing_after,
        total_imputed
    )


# ============================================================
# 6. CLEAN DISCOUNT, PROMO AND STOCK FIELDS
# ============================================================

def clean_market_fields(df):
    """
    Standardize competitor discount,
    promotion and stock information.
    """

    df = df.copy()

    # -------------------------------
    # Discount
    # -------------------------------

    df["competitor_discount_pct"] = (
        pd.to_numeric(
            df["competitor_discount_pct"],
            errors="coerce"
        )
    )

    # Missing discount treated as zero
    df["competitor_discount_pct"] = (
        df["competitor_discount_pct"]
        .fillna(0)
    )

    # Ensure percentages remain valid
    df["competitor_discount_pct"] = (
        df["competitor_discount_pct"]
        .clip(
            lower=0,
            upper=100
        )
    )

    # -------------------------------
    # Promotion flag
    # -------------------------------

    df["competitor_promo_flag"] = (
        pd.to_numeric(
            df["competitor_promo_flag"],
            errors="coerce"
        )
        .fillna(0)
        .astype(int)
    )

    # -------------------------------
    # Stock status
    # -------------------------------

    df["competitor_stock_status"] = (
        df["competitor_stock_status"]
        .astype("string")
        .str.strip()
        .str.title()
    )

    # Create analysis-friendly flags
    df["in_stock_flag"] = (
        df["competitor_stock_status"]
        .eq("In Stock")
        .astype(int)
    )

    df["low_stock_flag"] = (
        df["competitor_stock_status"]
        .eq("Low Stock")
        .astype(int)
    )

    df["out_of_stock_flag"] = (
        df["competitor_stock_status"]
        .eq("Out Of Stock")
        .astype(int)
    )

    return df


# ============================================================
# 7. SORT CLEAN TELEMETRY
# ============================================================

def sort_clean_data(df):
    """
    Sort data consistently before saving
    and aggregation.
    """

    sort_columns = [
        "quote_date",
        "region_id",
        "product_id",
        "competitor_id"
    ]

    if "quote_timestamp" in df.columns:
        sort_columns.insert(
            1,
            "quote_timestamp"
        )

    df = (
        df
        .sort_values(
            sort_columns,
            na_position="last"
        )
        .reset_index(drop=True)
    )

    return df


# ============================================================
# 8. AGGREGATE COMPETITOR PRICING
# ============================================================

def aggregate_competitor_prices(df):
    """
    Create one row per:

    Quote Date
    + Region
    + Product

    This becomes the dataset Member 2
    will merge with the transaction dataset
    on Day 3.
    """

    print("\n========================================")
    print("CREATING DAILY COMPETITOR AGGREGATE")
    print("========================================")

    aggregation_keys = [
        "quote_date",
        "region_id",
        "region_name",
        "product_id",
        "product_name"
    ]

    daily_df = (
        df
        .groupby(
            aggregation_keys,
            dropna=False
        )
        .agg(

            competitor_avg_price=(
                "competitor_price",
                "mean"
            ),

            competitor_median_price=(
                "competitor_price",
                "median"
            ),

            competitor_min_price=(
                "competitor_price",
                "min"
            ),

            competitor_max_price=(
                "competitor_price",
                "max"
            ),

            competitor_price_std=(
                "competitor_price",
                "std"
            ),

            competitor_count=(
                "competitor_id",
                "nunique"
            ),

            competitor_promo_count=(
                "competitor_promo_flag",
                "sum"
            ),

            competitor_avg_discount_pct=(
                "competitor_discount_pct",
                "mean"
            ),

            in_stock_competitor_count=(
                "in_stock_flag",
                "sum"
            ),

            low_stock_competitor_count=(
                "low_stock_flag",
                "sum"
            ),

            out_of_stock_competitor_count=(
                "out_of_stock_flag",
                "sum"
            ),

            imputed_price_count=(
                "price_imputed_flag",
                "sum"
            )

        )
        .reset_index()
    )

    # -------------------------------------
    # Additional pricing metrics
    # -------------------------------------

    daily_df[
        "competitor_price_spread"
    ] = (
        daily_df["competitor_max_price"]
        -
        daily_df["competitor_min_price"]
    )

    daily_df[
        "any_competitor_promo_flag"
    ] = (
        daily_df[
            "competitor_promo_count"
        ] > 0
    ).astype(int)

    # Replace std missing values with 0
    daily_df[
        "competitor_price_std"
    ] = (
        daily_df[
            "competitor_price_std"
        ]
        .fillna(0)
    )

    # Round numeric pricing variables
    price_columns = [
        "competitor_avg_price",
        "competitor_median_price",
        "competitor_min_price",
        "competitor_max_price",
        "competitor_price_std",
        "competitor_avg_discount_pct",
        "competitor_price_spread"
    ]

    daily_df[price_columns] = (
        daily_df[price_columns]
        .round(2)
    )

    print(
        f"Aggregated rows created: "
        f"{len(daily_df)}"
    )

    print(
        f"Unique dates: "
        f"{daily_df['quote_date'].nunique()}"
    )

    print(
        f"Unique regions: "
        f"{daily_df['region_id'].nunique()}"
    )

    print(
        f"Unique products: "
        f"{daily_df['product_id'].nunique()}"
    )

    return daily_df


# ============================================================
# 9. VALIDATE AGGREGATION GRAIN
# ============================================================

def validate_aggregation(df):
    """
    Validate that there is only one row for each:

    date + region + product
    """

    key_columns = [
        "quote_date",
        "region_id",
        "product_id"
    ]

    duplicate_keys = (
        df
        .duplicated(
            subset=key_columns,
            keep=False
        )
        .sum()
    )

    if duplicate_keys > 0:

        raise ValueError(
            "Duplicate date-region-product "
            "records found in aggregated dataset."
        )

    print(
        "\nAggregation grain validation passed."
    )

    print(
        "One row exists per "
        "date + region + product."
    )


# ============================================================
# 10. CREATE DAY-2 SUMMARY REPORT
# ============================================================

def create_summary_report(
    original_rows,
    clean_df,
    daily_df,
    duplicates_removed,
    missing_before,
    missing_after,
    total_imputed
):
    """
    Create a Day-2 processing summary.
    """

    summary = {

        "input_rows":
            original_rows,

        "exact_duplicates_removed":
            duplicates_removed,

        "clean_telemetry_rows":
            len(clean_df),

        "missing_prices_before_cleaning":
            missing_before,

        "prices_imputed":
            total_imputed,

        "missing_prices_after_cleaning":
            missing_after,

        "unique_dates":
            clean_df["quote_date"].nunique(),

        "unique_regions":
            clean_df["region_id"].nunique(),

        "unique_products":
            clean_df["product_id"].nunique(),

        "unique_competitors":
            clean_df["competitor_id"].nunique(),

        "aggregated_rows":
            len(daily_df),

        "aggregate_duplicate_keys":
            daily_df.duplicated(
                subset=[
                    "quote_date",
                    "region_id",
                    "product_id"
                ]
            ).sum()
    }

    summary_df = pd.DataFrame(
        list(summary.items()),
        columns=[
            "metric",
            "value"
        ]
    )

    return summary_df


# ============================================================
# 11. MAIN
# ============================================================

def main():

    # ------------------------------------------------
    # Load Day-1 data
    # ------------------------------------------------

    df = load_day1_data(
        INPUT_FILE
    )

    original_rows = len(df)

    # ------------------------------------------------
    # Standardize data types
    # ------------------------------------------------

    df = prepare_data_types(
        df
    )

    # ------------------------------------------------
    # Remove duplicates
    # ------------------------------------------------

    df, duplicates_removed = (
        remove_exact_duplicates(
            df
        )
    )

    # ------------------------------------------------
    # Clean competitor price
    # ------------------------------------------------

    (
        df,
        missing_before,
        missing_after,
        total_imputed
    ) = clean_competitor_prices(
        df
    )

    # ------------------------------------------------
    # Clean market fields
    # ------------------------------------------------

    df = clean_market_fields(
        df
    )

    # ------------------------------------------------
    # Sort clean telemetry
    # ------------------------------------------------

    df = sort_clean_data(
        df
    )

    # ------------------------------------------------
    # Create daily aggregate
    # ------------------------------------------------

    daily_df = (
        aggregate_competitor_prices(
            df
        )
    )

    # ------------------------------------------------
    # Validate aggregate
    # ------------------------------------------------

    validate_aggregation(
        daily_df
    )

    # ------------------------------------------------
    # Summary report
    # ------------------------------------------------

    summary_df = (
        create_summary_report(
            original_rows=original_rows,
            clean_df=df,
            daily_df=daily_df,
            duplicates_removed=duplicates_removed,
            missing_before=missing_before,
            missing_after=missing_after,
            total_imputed=total_imputed
        )
    )

    # ------------------------------------------------
    # Save outputs
    # ------------------------------------------------

    df.to_csv(
        CLEAN_OUTPUT_FILE,
        index=False
    )

    daily_df.to_csv(
        AGG_OUTPUT_FILE,
        index=False
    )

    summary_df.to_csv(
        REPORT_FILE,
        index=False
    )

    # ------------------------------------------------
    # Display summary
    # ------------------------------------------------

    print("\n========================================")
    print("DAY-2 PROCESSING SUMMARY")
    print("========================================")

    print(summary_df)

    print("\n========================================")
    print("FILES CREATED")
    print("========================================")

    print(
        CLEAN_OUTPUT_FILE
    )

    print(
        AGG_OUTPUT_FILE
    )

    print(
        REPORT_FILE
    )

    print(
        "\nDay-2 competitor pricing "
        "processing completed successfully."
    )


# ============================================================
# RUN PROGRAM
# ============================================================

if __name__ == "__main__":
    main()