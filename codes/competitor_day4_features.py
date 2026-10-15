from pathlib import Path

import numpy as np
import pandas as pd


# ============================================================
# 1. PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

OUTPUT_DIR = PROJECT_ROOT / "outputs"
REPORT_DIR = PROJECT_ROOT / "reports"

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

REPORT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ============================================================
# 2. INPUT FILE
# ============================================================

INPUT_FILE = (
    OUTPUT_DIR
    / "day3_market_competitor_merged.csv"
)


# ============================================================
# 3. OUTPUT FILES
# ============================================================

FEATURE_OUTPUT_FILE = (
    OUTPUT_DIR
    / "day4_competitor_pricing_features.csv"
)

REGION_PRODUCT_SUMMARY_FILE = (
    OUTPUT_DIR
    / "day4_region_product_pricing_summary.csv"
)

MARKET_POSITION_SUMMARY_FILE = (
    OUTPUT_DIR
    / "day4_market_position_summary.csv"
)

VALIDATION_REPORT_FILE = (
    REPORT_DIR
    / "day4_pricing_feature_validation.csv"
)


# ============================================================
# 4. LOAD DAY-3 DATA
# ============================================================

def load_day3_data(file_path):
    """
    Load the Day-3 regional + competitor
    integrated dataset.
    """

    print("\n========================================")
    print("LOADING DAY-3 INTEGRATED DATA")
    print("========================================")

    if not file_path.exists():

        raise FileNotFoundError(
            f"\nDay-3 file not found:\n"
            f"{file_path}\n"
            "\nPlease complete Day-3 first."
        )

    df = pd.read_csv(
        file_path
    )

    print(
        f"Rows    : {df.shape[0]}"
    )

    print(
        f"Columns : {df.shape[1]}"
    )

    print("\nColumns:")

    print(
        df.columns.tolist()
    )

    return df


# ============================================================
# 5. STANDARDIZE COLUMN NAMES
# ============================================================

def standardize_column_names(df):
    """
    Standardize column names to snake_case.
    """

    df = df.copy()

    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(
            " ",
            "_",
            regex=False
        )
        .str.replace(
            "-",
            "_",
            regex=False
        )
    )

    return df


# ============================================================
# 6. VALIDATE REQUIRED COLUMNS
# ============================================================

def validate_schema(df):
    """
    Ensure the Day-3 dataset contains the
    fields required for Day-4 pricing features.
    """

    required_columns = [

        "transaction_date",

        "region_id",

        "product_id",

        "average_selling_price",

        "competitor_avg_price",

        "competitor_min_price",

        "competitor_max_price",

        "competitor_price_std",

        "competitor_data_available_flag"
    ]

    missing_columns = [

        column

        for column in required_columns

        if column not in df.columns
    ]

    if missing_columns:

        raise ValueError(
            "\nDay-3 dataset is missing "
            "required columns:\n"
            f"{missing_columns}"
        )

    print(
        "\nDay-4 schema validation passed."
    )


# ============================================================
# 7. PREPARE DATA TYPES
# ============================================================

def prepare_data_types(df):
    """
    Standardize date, IDs and numeric pricing fields.
    """

    df = df.copy()

    # ----------------------------------------
    # Date
    # ----------------------------------------

    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"],
        errors="coerce"
    )

    # ----------------------------------------
    # IDs
    # ----------------------------------------

    df["region_id"] = (
        df["region_id"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    df["product_id"] = (
        df["product_id"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    # ----------------------------------------
    # Numeric fields
    # ----------------------------------------

    numeric_columns = [

        "average_selling_price",

        "competitor_avg_price",

        "competitor_median_price",

        "competitor_min_price",

        "competitor_max_price",

        "competitor_price_std",

        "competitor_price_spread",

        "competitor_count",

        "competitor_promo_count",

        "competitor_avg_discount_pct",

        "in_stock_competitor_count",

        "low_stock_competitor_count",

        "out_of_stock_competitor_count",

        "imputed_price_count",

        "any_competitor_promo_flag",

        "competitor_data_available_flag",

        "total_revenue",

        "total_units",

        "transaction_count"
    ]

    for column in numeric_columns:

        if column in df.columns:

            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

    return df


# ============================================================
# 8. CREATE VALID PRICE FLAG
# ============================================================

def create_price_validity_flag(df):
    """
    Identify observations where both our
    price and competitor price are valid.
    """

    df = df.copy()

    df[
        "pricing_feature_valid_flag"
    ] = (

        (
            df[
                "competitor_data_available_flag"
            ] == 1
        )

        &

        (
            df[
                "average_selling_price"
            ].notna()
        )

        &

        (
            df[
                "competitor_avg_price"
            ].notna()
        )

        &

        (
            df[
                "average_selling_price"
            ] > 0
        )

        &

        (
            df[
                "competitor_avg_price"
            ] > 0
        )

    ).astype(int)

    return df


# ============================================================
# 9. CREATE CORE PRICE GAP FEATURES
# ============================================================

def create_price_gap_features(df):
    """
    Compare our average selling price with
    average competitor price.

    Positive price_gap:
        Our price is more expensive.

    Negative price_gap:
        Our price is cheaper.
    """

    df = df.copy()

    valid_mask = (
        df[
            "pricing_feature_valid_flag"
        ] == 1
    )

    # Initialize as missing
    df[
        "price_gap"
    ] = np.nan

    df[
        "price_gap_pct"
    ] = np.nan

    df[
        "price_ratio"
    ] = np.nan

    df[
        "relative_price_index"
    ] = np.nan


    # ----------------------------------------
    # Absolute price difference
    # ----------------------------------------

    df.loc[
        valid_mask,
        "price_gap"
    ] = (

        df.loc[
            valid_mask,
            "average_selling_price"
        ]

        -

        df.loc[
            valid_mask,
            "competitor_avg_price"
        ]
    )


    # ----------------------------------------
    # Price gap percentage
    # ----------------------------------------

    df.loc[
        valid_mask,
        "price_gap_pct"
    ] = (

        df.loc[
            valid_mask,
            "price_gap"
        ]

        /

        df.loc[
            valid_mask,
            "competitor_avg_price"
        ]

        *

        100
    )


    # ----------------------------------------
    # Price ratio
    # ----------------------------------------

    df.loc[
        valid_mask,
        "price_ratio"
    ] = (

        df.loc[
            valid_mask,
            "average_selling_price"
        ]

        /

        df.loc[
            valid_mask,
            "competitor_avg_price"
        ]
    )


    # ----------------------------------------
    # Relative Price Index
    #
    # 100 = Same as competitor average
    # >100 = More expensive
    # <100 = Cheaper
    # ----------------------------------------

    df.loc[
        valid_mask,
        "relative_price_index"
    ] = (

        df.loc[
            valid_mask,
            "price_ratio"
        ]

        *

        100
    )

    return df


# ============================================================
# 10. CREATE MIN/MAX COMPETITOR GAP FEATURES
# ============================================================

def create_competitor_range_features(df):
    """
    Compare our price against lowest and
    highest competitor prices.
    """

    df = df.copy()

    valid_mask = (
        df[
            "pricing_feature_valid_flag"
        ] == 1
    )

    # ----------------------------------------
    # Gap against cheapest competitor
    # ----------------------------------------

    df[
        "gap_to_competitor_min"
    ] = np.nan

    if "competitor_min_price" in df.columns:

        mask = (

            valid_mask

            &

            df[
                "competitor_min_price"
            ].notna()

            &

            (
                df[
                    "competitor_min_price"
                ] > 0
            )
        )

        df.loc[
            mask,
            "gap_to_competitor_min"
        ] = (

            df.loc[
                mask,
                "average_selling_price"
            ]

            -

            df.loc[
                mask,
                "competitor_min_price"
            ]
        )


    # ----------------------------------------
    # Gap against most expensive competitor
    # ----------------------------------------

    df[
        "gap_to_competitor_max"
    ] = np.nan

    if "competitor_max_price" in df.columns:

        mask = (

            valid_mask

            &

            df[
                "competitor_max_price"
            ].notna()

            &

            (
                df[
                    "competitor_max_price"
                ] > 0
            )
        )

        df.loc[
            mask,
            "gap_to_competitor_max"
        ] = (

            df.loc[
                mask,
                "average_selling_price"
            ]

            -

            df.loc[
                mask,
                "competitor_max_price"
            ]
        )

    return df


# ============================================================
# 11. COMPETITOR PRICE SPREAD / VOLATILITY
# ============================================================

def create_competitor_market_features(df):
    """
    Measure competitor pricing dispersion.
    """

    df = df.copy()

    # ----------------------------------------
    # Ensure spread exists
    # ----------------------------------------

    if (
        "competitor_price_spread"
        not in df.columns
    ):

        df[
            "competitor_price_spread"
        ] = (

            df[
                "competitor_max_price"
            ]

            -

            df[
                "competitor_min_price"
            ]
        )


    # ----------------------------------------
    # Competitor price range %
    # ----------------------------------------

    df[
        "competitor_price_range_pct"
    ] = np.nan

    range_mask = (

        df[
            "competitor_avg_price"
        ].notna()

        &

        (
            df[
                "competitor_avg_price"
            ] > 0
        )

        &

        df[
            "competitor_price_spread"
        ].notna()
    )

    df.loc[
        range_mask,
        "competitor_price_range_pct"
    ] = (

        df.loc[
            range_mask,
            "competitor_price_spread"
        ]

        /

        df.loc[
            range_mask,
            "competitor_avg_price"
        ]

        *

        100
    )


    # ----------------------------------------
    # Coefficient of variation %
    # ----------------------------------------

    df[
        "competitor_price_cv_pct"
    ] = np.nan

    cv_mask = (

        df[
            "competitor_avg_price"
        ].notna()

        &

        (
            df[
                "competitor_avg_price"
            ] > 0
        )

        &

        df[
            "competitor_price_std"
        ].notna()
    )

    df.loc[
        cv_mask,
        "competitor_price_cv_pct"
    ] = (

        df.loc[
            cv_mask,
            "competitor_price_std"
        ]

        /

        df.loc[
            cv_mask,
            "competitor_avg_price"
        ]

        *

        100
    )

    return df


# ============================================================
# 12. CREATE MARKET POSITION
# ============================================================

def create_market_position(df):
    """
    Categorize our price relative to competitor average.

    Project convention:

    Relative Price Index < 98
        = Below Market

    98 to 102
        = At Market

    > 102
        = Above Market

    The +/-2% band is a project-defined tolerance
    and can be changed later if the team agrees.
    """

    df = df.copy()

    df[
        "market_position"
    ] = pd.Series(
        "No Competitor Data",
        index=df.index,
        dtype="string"
    )

    valid_mask = (
        df[
            "pricing_feature_valid_flag"
        ] == 1
    )

    # Invalid price despite competitor match
    invalid_mask = (

        (
            df[
                "competitor_data_available_flag"
            ] == 1
        )

        &

        (
            df[
                "pricing_feature_valid_flag"
            ] == 0
        )
    )

    df.loc[
        invalid_mask,
        "market_position"
    ] = "Invalid Price Input"


    # Cheaper than market
    df.loc[
        valid_mask
        &
        (
            df[
                "relative_price_index"
            ] < 98
        ),
        "market_position"
    ] = "Below Market"


    # Around market price
    df.loc[
        valid_mask
        &
        (
            df[
                "relative_price_index"
            ] >= 98
        )
        &
        (
            df[
                "relative_price_index"
            ] <= 102
        ),
        "market_position"
    ] = "At Market"


    # More expensive than market
    df.loc[
        valid_mask
        &
        (
            df[
                "relative_price_index"
            ] > 102
        ),
        "market_position"
    ] = "Above Market"


    # ----------------------------------------
    # Binary competitiveness flag
    #
    # 1 = our price <= competitor average
    # 0 = our price > competitor average
    # ----------------------------------------

    df[
        "price_competitive_flag"
    ] = pd.Series(
        pd.NA,
        index=df.index,
        dtype="Int64"
    )

    df.loc[
        valid_mask,
        "price_competitive_flag"
    ] = (

        df.loc[
            valid_mask,
            "average_selling_price"
        ]

        <=

        df.loc[
            valid_mask,
            "competitor_avg_price"
        ]

    ).astype(int)

    return df


# ============================================================
# 13. CREATE PROMOTION PRESSURE
# ============================================================

def create_promotion_pressure(df):
    """
    Flag whether competitors are actively
    running promotions.
    """

    df = df.copy()

    if (
        "any_competitor_promo_flag"
        in df.columns
    ):

        df[
            "competitor_promo_pressure_flag"
        ] = (

            pd.to_numeric(
                df[
                    "any_competitor_promo_flag"
                ],
                errors="coerce"
            )

            .fillna(0)

            .astype(int)
        )

    elif (
        "competitor_promo_count"
        in df.columns
    ):

        df[
            "competitor_promo_pressure_flag"
        ] = (

            (
                df[
                    "competitor_promo_count"
                ]
                .fillna(0)
                > 0
            )

            .astype(int)
        )

    else:

        df[
            "competitor_promo_pressure_flag"
        ] = 0

    return df


# ============================================================
# 14. CREATE STOCK PRESSURE FEATURES
# ============================================================

def create_stock_pressure(df):
    """
    Generate simple competitor stock-availability
    signals.
    """

    df = df.copy()

    if (
        "out_of_stock_competitor_count"
        in df.columns
    ):

        df[
            "competitor_stock_pressure_flag"
        ] = (

            df[
                "out_of_stock_competitor_count"
            ]
            .fillna(0)

            > 0

        ).astype(int)

    else:

        df[
            "competitor_stock_pressure_flag"
        ] = 0


    # ----------------------------------------
    # Out-of-stock share
    # ----------------------------------------

    df[
        "competitor_out_of_stock_share"
    ] = np.nan

    if (
        "competitor_count" in df.columns
        and
        "out_of_stock_competitor_count"
        in df.columns
    ):

        stock_mask = (

            df[
                "competitor_count"
            ].notna()

            &

            (
                df[
                    "competitor_count"
                ] > 0
            )
        )

        df.loc[
            stock_mask,
            "competitor_out_of_stock_share"
        ] = (

            df.loc[
                stock_mask,
                "out_of_stock_competitor_count"
            ]

            /

            df.loc[
                stock_mask,
                "competitor_count"
            ]
        )

    return df


# ============================================================
# 15. ROUND FEATURE COLUMNS
# ============================================================

def round_features(df):
    """
    Round pricing feature values for cleaner output.
    """

    df = df.copy()

    columns_to_round = [

        "price_gap",

        "price_gap_pct",

        "price_ratio",

        "relative_price_index",

        "gap_to_competitor_min",

        "gap_to_competitor_max",

        "competitor_price_range_pct",

        "competitor_price_cv_pct",

        "competitor_out_of_stock_share"
    ]

    for column in columns_to_round:

        if column in df.columns:

            df[column] = (
                df[column]
                .round(4)
            )

    return df


# ============================================================
# 16. VALIDATE DAY-4 FEATURES
# ============================================================

def validate_features(df):
    """
    Perform Day-4 feature quality checks.
    """

    print("\n========================================")
    print("DAY-4 FEATURE VALIDATION")
    print("========================================")

    total_rows = len(df)

    valid_rows = (
        df[
            "pricing_feature_valid_flag"
        ]
        .eq(1)
        .sum()
    )

    invalid_rows = (
        total_rows
        -
        valid_rows
    )

    missing_price_gap = (
        df[
            "price_gap"
        ]
        .isna()
        .sum()
    )

    infinite_price_ratio = (
        np.isinf(
            df[
                "price_ratio"
            ]
            .fillna(0)
        )
        .sum()
    )

    duplicate_keys = (

        df.duplicated(
            subset=[

                "transaction_date",

                "region_id",

                "product_id"
            ]
        )
        .sum()
    )

    print(
        f"Total rows              : "
        f"{total_rows}"
    )

    print(
        f"Valid pricing rows      : "
        f"{valid_rows}"
    )

    print(
        f"Invalid/unavailable rows: "
        f"{invalid_rows}"
    )

    print(
        f"Missing price gaps      : "
        f"{missing_price_gap}"
    )

    print(
        f"Infinite price ratios   : "
        f"{infinite_price_ratio}"
    )

    print(
        f"Duplicate market keys   : "
        f"{duplicate_keys}"
    )

    if infinite_price_ratio > 0:

        raise ValueError(
            "Infinite price ratios found."
        )

    if duplicate_keys > 0:

        raise ValueError(
            "Duplicate Date + Region + Product "
            "records found."
        )

    metrics = {

        "total_rows":
            total_rows,

        "valid_pricing_feature_rows":
            valid_rows,

        "invalid_or_unavailable_rows":
            invalid_rows,

        "missing_price_gap_rows":
            missing_price_gap,

        "infinite_price_ratio_rows":
            infinite_price_ratio,

        "duplicate_market_keys":
            duplicate_keys,

        "below_market_rows":
            (
                df[
                    "market_position"
                ]
                .eq("Below Market")
                .sum()
            ),

        "at_market_rows":
            (
                df[
                    "market_position"
                ]
                .eq("At Market")
                .sum()
            ),

        "above_market_rows":
            (
                df[
                    "market_position"
                ]
                .eq("Above Market")
                .sum()
            ),

        "competitor_promo_pressure_rows":
            (
                df[
                    "competitor_promo_pressure_flag"
                ]
                .eq(1)
                .sum()
            ),

        "competitor_stock_pressure_rows":
            (
                df[
                    "competitor_stock_pressure_flag"
                ]
                .eq(1)
                .sum()
            )
    }

    return metrics


# ============================================================
# 17. CREATE REGION-PRODUCT SUMMARY
# ============================================================

def create_region_product_summary(df):
    """
    Create a compact summary of competitor-relative
    pricing by region and product.
    """

    valid_df = df[
        df[
            "pricing_feature_valid_flag"
        ] == 1
    ].copy()

    aggregation_dict = {

        "average_selling_price":
            "mean",

        "competitor_avg_price":
            "mean",

        "price_gap":
            "mean",

        "price_gap_pct":
            "mean",

        "relative_price_index":
            "mean",

        "price_competitive_flag":
            "mean"
    }

    if "total_revenue" in valid_df.columns:

        aggregation_dict[
            "total_revenue"
        ] = "sum"

    summary_df = (

        valid_df

        .groupby(
            [
                "region_id",
                "product_id"
            ],
            as_index=False
        )

        .agg(
            aggregation_dict
        )
    )


    # Rename fields for clarity
    summary_df = summary_df.rename(
        columns={

            "average_selling_price":
                "avg_our_price",

            "competitor_avg_price":
                "avg_competitor_price",

            "price_gap":
                "avg_price_gap",

            "price_gap_pct":
                "avg_price_gap_pct",

            "relative_price_index":
                "avg_relative_price_index",

            "price_competitive_flag":
                "competitive_observation_share",

            "total_revenue":
                "total_revenue"
        }
    )

    numeric_columns = (
        summary_df.select_dtypes(
            include="number"
        ).columns
    )

    summary_df[
        numeric_columns
    ] = (

        summary_df[
            numeric_columns
        ]
        .round(4)
    )

    return summary_df


# ============================================================
# 18. CREATE MARKET POSITION SUMMARY
# ============================================================

def create_market_position_summary(df):
    """
    Summarize observations by market-position class.
    """

    summary_df = (

        df

        .groupby(
            "market_position",
            dropna=False
        )

        .agg(

            observations=(
                "product_id",
                "size"
            ),

            avg_our_price=(
                "average_selling_price",
                "mean"
            ),

            avg_competitor_price=(
                "competitor_avg_price",
                "mean"
            ),

            avg_price_gap=(
                "price_gap",
                "mean"
            ),

            avg_price_gap_pct=(
                "price_gap_pct",
                "mean"
            ),

            avg_relative_price_index=(
                "relative_price_index",
                "mean"
            )

        )

        .reset_index()
    )

    numeric_columns = (
        summary_df.select_dtypes(
            include="number"
        ).columns
    )

    summary_df[
        numeric_columns
    ] = (

        summary_df[
            numeric_columns
        ]
        .round(4)
    )

    return summary_df


# ============================================================
# 19. CREATE VALIDATION REPORT
# ============================================================

def create_validation_report(metrics):
    """
    Convert validation dictionary into report format.
    """

    report_df = pd.DataFrame(

        list(
            metrics.items()
        ),

        columns=[
            "metric",
            "value"
        ]
    )

    return report_df


# ============================================================
# 20. MAIN PROGRAM
# ============================================================

def main():

    # ------------------------------------------------
    # Load Day-3 integrated data
    # ------------------------------------------------

    df = load_day3_data(
        INPUT_FILE
    )


    # ------------------------------------------------
    # Standardize names
    # ------------------------------------------------

    df = standardize_column_names(
        df
    )


    # ------------------------------------------------
    # Schema validation
    # ------------------------------------------------

    validate_schema(
        df
    )


    # ------------------------------------------------
    # Prepare data types
    # ------------------------------------------------

    df = prepare_data_types(
        df
    )


    # ------------------------------------------------
    # Valid pricing observations
    # ------------------------------------------------

    df = create_price_validity_flag(
        df
    )


    # ------------------------------------------------
    # Core pricing features
    # ------------------------------------------------

    df = create_price_gap_features(
        df
    )


    # ------------------------------------------------
    # Min/max competitor differences
    # ------------------------------------------------

    df = create_competitor_range_features(
        df
    )


    # ------------------------------------------------
    # Competitor market spread
    # ------------------------------------------------

    df = create_competitor_market_features(
        df
    )


    # ------------------------------------------------
    # Market position
    # ------------------------------------------------

    df = create_market_position(
        df
    )


    # ------------------------------------------------
    # Promotion pressure
    # ------------------------------------------------

    df = create_promotion_pressure(
        df
    )


    # ------------------------------------------------
    # Stock pressure
    # ------------------------------------------------

    df = create_stock_pressure(
        df
    )


    # ------------------------------------------------
    # Round output
    # ------------------------------------------------

    df = round_features(
        df
    )


    # ------------------------------------------------
    # Final validation
    # ------------------------------------------------

    validation_metrics = (
        validate_features(
            df
        )
    )


    # ------------------------------------------------
    # Summaries
    # ------------------------------------------------

    region_product_summary = (
        create_region_product_summary(
            df
        )
    )

    market_position_summary = (
        create_market_position_summary(
            df
        )
    )

    validation_report = (
        create_validation_report(
            validation_metrics
        )
    )


    # ------------------------------------------------
    # Sort final feature dataset
    # ------------------------------------------------

    df = (

        df

        .sort_values(
            [
                "transaction_date",
                "region_id",
                "product_id"
            ]
        )

        .reset_index(
            drop=True
        )
    )


    # ------------------------------------------------
    # SAVE FILES
    # ------------------------------------------------

    df.to_csv(

        FEATURE_OUTPUT_FILE,

        index=False,

        date_format="%Y-%m-%d"
    )


    region_product_summary.to_csv(

        REGION_PRODUCT_SUMMARY_FILE,

        index=False
    )


    market_position_summary.to_csv(

        MARKET_POSITION_SUMMARY_FILE,

        index=False
    )


    validation_report.to_csv(

        VALIDATION_REPORT_FILE,

        index=False
    )


    # ------------------------------------------------
    # DISPLAY RESULTS
    # ------------------------------------------------

    print("\n========================================")
    print("MARKET POSITION SUMMARY")
    print("========================================")

    print(
        market_position_summary
    )


    print("\n========================================")
    print("DAY-4 FILES CREATED")
    print("========================================")

    print(
        FEATURE_OUTPUT_FILE
    )

    print(
        REGION_PRODUCT_SUMMARY_FILE
    )

    print(
        MARKET_POSITION_SUMMARY_FILE
    )

    print(
        VALIDATION_REPORT_FILE
    )


    print(
        "\nDay-4 competitor-relative pricing "
        "features completed successfully."
    )


# ============================================================
# RUN SCRIPT
# ============================================================

if __name__ == "__main__":
    main()