from pathlib import Path

import pandas as pd


# ============================================================
# 1. PROJECT PATHS
# ============================================================

# Automatically identifies your project root.
# You do NOT need to manually type C:\Users\... here.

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
# 2. INPUT FILES
# ============================================================

# Member-1 regional transaction aggregate
REGIONAL_FILE = (
    OUTPUT_DIR
    / "regional_product_daily_aggregated_new.csv"
)

# Your Member-2 Day-2 competitor aggregate
COMPETITOR_FILE = (
    OUTPUT_DIR
    / "day2_competitor_daily_agg.csv"
)


# ============================================================
# 3. OUTPUT FILES
# ============================================================

MERGED_OUTPUT_FILE = (
    OUTPUT_DIR
    / "day3_market_competitor_merged.csv"
)

MERGE_REPORT_FILE = (
    REPORT_DIR
    / "day3_merge_validation_summary.csv"
)

REGIONAL_UNMATCHED_FILE = (
    REPORT_DIR
    / "day3_regional_without_competitor_keys.csv"
)

COMPETITOR_ONLY_FILE = (
    REPORT_DIR
    / "day3_competitor_without_transactions_keys.csv"
)


# ============================================================
# 4. LOAD DATASET
# ============================================================

def load_dataset(file_path, dataset_name):
    """
    Load CSV file and display basic information.
    """

    print("\n========================================")
    print(f"LOADING {dataset_name.upper()}")
    print("========================================")

    if not file_path.exists():

        raise FileNotFoundError(
            f"\n{dataset_name} not found:\n"
            f"{file_path}\n"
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
    Standardize all column names.

    Example:
    'Region ID' -> 'region_id'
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
# 6. VALIDATE MEMBER-1 DATASET
# ============================================================

def validate_regional_schema(df):
    """
    Validate required columns from Member-1's
    regional_product_daily_aggregated_new.csv.
    """

    required_columns = [

        "transaction_date",

        "region_id",

        "product_id",

        "region_name",

        "product_name",

        "transaction_count",

        "total_units",

        "total_revenue",

        "average_selling_price",

        "average_demand_index"
    ]

    missing_columns = [

        column

        for column in required_columns

        if column not in df.columns
    ]

    if missing_columns:

        raise ValueError(
            "\nMember-1 dataset is missing "
            f"required columns:\n"
            f"{missing_columns}"
        )

    print(
        "\nMember-1 schema validation passed."
    )


# ============================================================
# 7. VALIDATE COMPETITOR DATASET
# ============================================================

def validate_competitor_schema(df):
    """
    Validate minimum columns required from
    Day-2 competitor aggregation.
    """

    required_columns = [

        "quote_date",

        "region_id",

        "product_id",

        "competitor_avg_price"
    ]

    missing_columns = [

        column

        for column in required_columns

        if column not in df.columns
    ]

    if missing_columns:

        raise ValueError(
            "\nDay-2 competitor dataset is "
            "missing required columns:\n"
            f"{missing_columns}"
        )

    print(
        "Competitor schema validation passed."
    )


# ============================================================
# 8. PREPARE REGIONAL DATA
# ============================================================

def prepare_regional_data(df):
    """
    Standardize date, region, product and
    important numeric columns in Member-1 data.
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
    # Region ID
    # ----------------------------------------

    df["region_id"] = (
        df["region_id"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    # ----------------------------------------
    # Product ID
    # ----------------------------------------

    df["product_id"] = (
        df["product_id"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    # ----------------------------------------
    # Important numeric columns
    # ----------------------------------------

    numeric_columns = [

        "transaction_count",

        "total_units",

        "total_revenue",

        "average_revenue",

        "average_selling_price",

        "average_demand_index",

        "treated_transaction_count",

        "treated_revenue",

        "control_revenue",

        "control_transaction_count"
    ]

    for column in numeric_columns:

        if column in df.columns:

            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

    return df


# ============================================================
# 9. PREPARE COMPETITOR DATA
# ============================================================

def prepare_competitor_data(df):
    """
    Standardize Day-2 competitor aggregate.

    quote_date is renamed to transaction_date
    so that both datasets use exactly the same
    merge key.
    """

    df = df.copy()

    # ----------------------------------------
    # Rename competitor date
    # ----------------------------------------

    df = df.rename(
        columns={
            "quote_date":
                "transaction_date"
        }
    )

    # ----------------------------------------
    # Date
    # ----------------------------------------

    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"],
        errors="coerce"
    )

    # ----------------------------------------
    # Region
    # ----------------------------------------

    df["region_id"] = (
        df["region_id"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    # ----------------------------------------
    # Product
    # ----------------------------------------

    df["product_id"] = (
        df["product_id"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    # ----------------------------------------
    # Competitor numeric variables
    # ----------------------------------------

    competitor_numeric_columns = [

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

        "any_competitor_promo_flag"
    ]

    for column in competitor_numeric_columns:

        if column in df.columns:

            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

    return df


# ============================================================
# 10. VALIDATE MERGE KEYS
# ============================================================

def validate_merge_keys(df, dataset_name):
    """
    Ensure dataset has exactly one record for:

    transaction_date
    +
    region_id
    +
    product_id

    This is critical before performing a one-to-one merge.
    """

    merge_keys = [

        "transaction_date",

        "region_id",

        "product_id"
    ]

    print("\n========================================")
    print(f"{dataset_name.upper()} KEY CHECK")
    print("========================================")

    # ----------------------------------------
    # Missing keys
    # ----------------------------------------

    missing_key_mask = (
        df[merge_keys]
        .isna()
        .any(axis=1)
    )

    missing_key_count = (
        missing_key_mask.sum()
    )

    print(
        f"Rows with missing merge keys: "
        f"{missing_key_count}"
    )

    if missing_key_count > 0:

        print(
            "\nProblematic records:"
        )

        print(
            df.loc[
                missing_key_mask,
                merge_keys
            ].head(20)
        )

        raise ValueError(
            f"{dataset_name} contains "
            "missing merge keys."
        )

    # ----------------------------------------
    # Duplicate merge keys
    # ----------------------------------------

    duplicate_mask = (
        df.duplicated(
            subset=merge_keys,
            keep=False
        )
    )

    duplicate_count = (
        duplicate_mask.sum()
    )

    print(
        f"Rows with duplicate merge keys: "
        f"{duplicate_count}"
    )

    if duplicate_count > 0:

        print(
            "\nDuplicate keys:"
        )

        print(
            df.loc[
                duplicate_mask,
                merge_keys
            ]
            .sort_values(
                merge_keys
            )
            .head(30)
        )

        raise ValueError(
            f"\n{dataset_name} is not unique "
            "at Date + Region + Product level."
        )

    print(
        "Merge-key validation passed."
    )


# ============================================================
# 11. DISPLAY DATASET COVERAGE
# ============================================================

def display_coverage(
    regional_df,
    competitor_df
):
    """
    Compare date, region and product coverage
    before joining the datasets.
    """

    print("\n========================================")
    print("DATASET COVERAGE")
    print("========================================")

    print("\nMember-1 transaction date range:")

    print(
        regional_df[
            "transaction_date"
        ].min(),
        "to",
        regional_df[
            "transaction_date"
        ].max()
    )

    print("\nCompetitor date range:")

    print(
        competitor_df[
            "transaction_date"
        ].min(),
        "to",
        competitor_df[
            "transaction_date"
        ].max()
    )

    print("\nMember-1 regions:")

    print(
        sorted(
            regional_df[
                "region_id"
            ]
            .dropna()
            .unique()
        )
    )

    print("\nCompetitor regions:")

    print(
        sorted(
            competitor_df[
                "region_id"
            ]
            .dropna()
            .unique()
        )
    )

    print("\nMember-1 products:")

    print(
        sorted(
            regional_df[
                "product_id"
            ]
            .dropna()
            .unique()
        )
    )

    print("\nCompetitor products:")

    print(
        sorted(
            competitor_df[
                "product_id"
            ]
            .dropna()
            .unique()
        )
    )


# ============================================================
# 12. COMPARE MERGE-KEY COVERAGE
# ============================================================

def compare_key_coverage(
    regional_df,
    competitor_df
):
    """
    Compare all Date + Region + Product combinations.

    This allows us to identify:

    1. Transaction markets with no competitor data.
    2. Competitor markets with no transaction data.
    """

    merge_keys = [

        "transaction_date",

        "region_id",

        "product_id"
    ]

    regional_keys = (
        regional_df[
            merge_keys
        ]
        .drop_duplicates()
    )

    competitor_keys = (
        competitor_df[
            merge_keys
        ]
        .drop_duplicates()
    )

    coverage = regional_keys.merge(

        competitor_keys,

        on=merge_keys,

        how="outer",

        indicator=True
    )

    regional_without_competitor = (

        coverage.loc[
            coverage["_merge"]
            == "left_only",
            merge_keys
        ]

        .sort_values(
            merge_keys
        )

        .reset_index(
            drop=True
        )
    )

    competitor_without_transactions = (

        coverage.loc[
            coverage["_merge"]
            == "right_only",
            merge_keys
        ]

        .sort_values(
            merge_keys
        )

        .reset_index(
            drop=True
        )
    )

    matched_keys = (

        coverage[
            "_merge"
        ]
        .eq("both")
        .sum()
    )

    print("\n========================================")
    print("KEY COVERAGE COMPARISON")
    print("========================================")

    print(
        f"Matched keys: "
        f"{matched_keys}"
    )

    print(
        f"Regional keys without competitor data: "
        f"{len(regional_without_competitor)}"
    )

    print(
        f"Competitor keys without transactions: "
        f"{len(competitor_without_transactions)}"
    )

    if not regional_without_competitor.empty:

        print(
            "\nRegional markets without "
            "competitor data:"
        )

        print(
            regional_without_competitor.head(20)
        )

    if not competitor_without_transactions.empty:

        print(
            "\nCompetitor markets without "
            "transaction data:"
        )

        print(
            competitor_without_transactions.head(20)
        )

    return (
        regional_without_competitor,
        competitor_without_transactions
    )


# ============================================================
# 13. PREPARE COMPETITOR COLUMNS
# ============================================================

def prepare_competitor_for_merge(
    regional_df,
    competitor_df
):
    """
    Remove duplicate descriptive columns from
    competitor data.

    Member-1's transaction dataset remains the
    primary source for region_name/product_name.
    """

    competitor_df = competitor_df.copy()

    descriptive_columns = [

        "region_name",

        "product_name"
    ]

    columns_to_remove = [

        column

        for column in descriptive_columns

        if (
            column in competitor_df.columns
            and
            column in regional_df.columns
        )
    ]

    if columns_to_remove:

        competitor_df = (
            competitor_df.drop(
                columns=columns_to_remove
            )
        )

    return competitor_df


# ============================================================
# 14. MERGE REGIONAL + COMPETITOR DATA
# ============================================================

def merge_datasets(
    regional_df,
    competitor_df
):
    """
    Perform a one-to-one LEFT JOIN.

    Why LEFT JOIN?

    Member-1 transaction data is the analytical
    base population.

    We retain all transaction observations even
    if competitor data is unavailable.
    """

    print("\n========================================")
    print("MERGING DATASETS")
    print("========================================")

    merge_keys = [

        "transaction_date",

        "region_id",

        "product_id"
    ]

    regional_rows_before = (
        len(regional_df)
    )

    competitor_for_merge = (
        prepare_competitor_for_merge(
            regional_df,
            competitor_df
        )
    )

    merged_df = regional_df.merge(

        competitor_for_merge,

        on=merge_keys,

        how="left",

        validate="one_to_one",

        indicator="competitor_merge_status"
    )

    rows_after_merge = (
        len(merged_df)
    )

    print(
        f"Regional rows before merge : "
        f"{regional_rows_before}"
    )

    print(
        f"Rows after merge           : "
        f"{rows_after_merge}"
    )

    # Row count must not increase/decrease.
    if rows_after_merge != regional_rows_before:

        raise ValueError(
            "Row count changed after merge."
        )

    print(
        "\nMerge status:"
    )

    print(
        merged_df[
            "competitor_merge_status"
        ]
        .value_counts(
            dropna=False
        )
    )

    # ----------------------------------------
    # Competitor availability flag
    # ----------------------------------------

    merged_df[
        "competitor_data_available_flag"
    ] = (

        merged_df[
            "competitor_merge_status"
        ]
        .eq("both")
        .astype(int)
    )

    # Convert category to normal string
    merged_df[
        "competitor_merge_status"
    ] = (

        merged_df[
            "competitor_merge_status"
        ]
        .astype(str)
    )

    return merged_df


# ============================================================
# 15. VALIDATE FINAL MERGED DATA
# ============================================================

def validate_final_dataset(
    merged_df
):
    """
    Perform final Day-3 validation.
    """

    merge_keys = [

        "transaction_date",

        "region_id",

        "product_id"
    ]

    print("\n========================================")
    print("FINAL MERGE VALIDATION")
    print("========================================")

    total_rows = (
        len(merged_df)
    )

    matched_rows = (

        merged_df[
            "competitor_data_available_flag"
        ]
        .eq(1)
        .sum()
    )

    unmatched_rows = (

        merged_df[
            "competitor_data_available_flag"
        ]
        .eq(0)
        .sum()
    )

    duplicate_keys = (

        merged_df
        .duplicated(
            subset=merge_keys
        )
        .sum()
    )

    if total_rows > 0:

        match_rate = (

            matched_rows
            /
            total_rows
            *
            100
        )

    else:

        match_rate = 0

    print(
        f"Total final rows : "
        f"{total_rows}"
    )

    print(
        f"Matched rows     : "
        f"{matched_rows}"
    )

    print(
        f"Unmatched rows   : "
        f"{unmatched_rows}"
    )

    print(
        f"Match rate       : "
        f"{match_rate:.2f}%"
    )

    print(
        f"Duplicate keys   : "
        f"{duplicate_keys}"
    )

    if duplicate_keys > 0:

        raise ValueError(
            "Duplicate Date + Region + Product "
            "keys exist after merge."
        )

    return {

        "final_rows":
            total_rows,

        "matched_rows":
            matched_rows,

        "unmatched_rows":
            unmatched_rows,

        "match_rate_pct":
            round(
                match_rate,
                2
            ),

        "duplicate_keys":
            duplicate_keys
    }


# ============================================================
# 16. CREATE VALIDATION SUMMARY
# ============================================================

def create_validation_summary(
    regional_df,
    competitor_df,
    merged_df,
    regional_without_competitor,
    competitor_without_transactions,
    final_metrics
):
    """
    Create a Day-3 audit/validation summary.
    """

    summary = {

        "regional_input_rows":
            len(regional_df),

        "competitor_input_rows":
            len(competitor_df),

        "merged_output_rows":
            len(merged_df),

        "regional_unique_dates":
            regional_df[
                "transaction_date"
            ].nunique(),

        "competitor_unique_dates":
            competitor_df[
                "transaction_date"
            ].nunique(),

        "regional_unique_regions":
            regional_df[
                "region_id"
            ].nunique(),

        "competitor_unique_regions":
            competitor_df[
                "region_id"
            ].nunique(),

        "regional_unique_products":
            regional_df[
                "product_id"
            ].nunique(),

        "competitor_unique_products":
            competitor_df[
                "product_id"
            ].nunique(),

        "matched_rows":
            final_metrics[
                "matched_rows"
            ],

        "regional_without_competitor":
            len(
                regional_without_competitor
            ),

        "competitor_without_transactions":
            len(
                competitor_without_transactions
            ),

        "merge_match_rate_pct":
            final_metrics[
                "match_rate_pct"
            ],

        "duplicate_final_keys":
            final_metrics[
                "duplicate_keys"
            ]
    }

    summary_df = pd.DataFrame(

        list(
            summary.items()
        ),

        columns=[
            "metric",
            "value"
        ]
    )

    return summary_df


# ============================================================
# 17. MAIN PROGRAM
# ============================================================

def main():

    # ------------------------------------------------
    # LOAD DATA
    # ------------------------------------------------

    regional_df = load_dataset(

        REGIONAL_FILE,

        "Member-1 Regional Product Daily Data"
    )

    competitor_df = load_dataset(

        COMPETITOR_FILE,

        "Day-2 Competitor Aggregate"
    )


    # ------------------------------------------------
    # STANDARDIZE COLUMN NAMES
    # ------------------------------------------------

    regional_df = (
        standardize_column_names(
            regional_df
        )
    )

    competitor_df = (
        standardize_column_names(
            competitor_df
        )
    )


    # ------------------------------------------------
    # VALIDATE SCHEMAS
    # ------------------------------------------------

    validate_regional_schema(
        regional_df
    )

    validate_competitor_schema(
        competitor_df
    )


    # ------------------------------------------------
    # PREPARE DATA
    # ------------------------------------------------

    regional_df = (
        prepare_regional_data(
            regional_df
        )
    )

    competitor_df = (
        prepare_competitor_data(
            competitor_df
        )
    )


    # ------------------------------------------------
    # VALIDATE MERGE GRAIN
    # ------------------------------------------------

    validate_merge_keys(

        regional_df,

        "Member-1 Regional Dataset"
    )

    validate_merge_keys(

        competitor_df,

        "Day-2 Competitor Dataset"
    )


    # ------------------------------------------------
    # COVERAGE
    # ------------------------------------------------

    display_coverage(

        regional_df,

        competitor_df
    )


    # ------------------------------------------------
    # COMPARE KEY COVERAGE
    # ------------------------------------------------

    (
        regional_without_competitor,
        competitor_without_transactions

    ) = compare_key_coverage(

        regional_df,

        competitor_df
    )


    # ------------------------------------------------
    # MERGE
    # ------------------------------------------------

    merged_df = (
        merge_datasets(

            regional_df,

            competitor_df
        )
    )


    # ------------------------------------------------
    # FINAL VALIDATION
    # ------------------------------------------------

    final_metrics = (
        validate_final_dataset(
            merged_df
        )
    )


    # ------------------------------------------------
    # VALIDATION SUMMARY
    # ------------------------------------------------

    validation_summary = (
        create_validation_summary(

            regional_df,

            competitor_df,

            merged_df,

            regional_without_competitor,

            competitor_without_transactions,

            final_metrics
        )
    )


    # ------------------------------------------------
    # SORT FINAL DATASET
    # ------------------------------------------------

    merged_df = (

        merged_df
        .sort_values(

            by=[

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
    # SAVE FINAL MERGED DATA
    # ------------------------------------------------

    merged_df.to_csv(

        MERGED_OUTPUT_FILE,

        index=False,

        date_format="%Y-%m-%d"
    )


    # ------------------------------------------------
    # SAVE VALIDATION SUMMARY
    # ------------------------------------------------

    validation_summary.to_csv(

        MERGE_REPORT_FILE,

        index=False
    )


    # ------------------------------------------------
    # SAVE REGIONAL UNMATCHED KEYS
    # ------------------------------------------------

    regional_without_competitor.to_csv(

        REGIONAL_UNMATCHED_FILE,

        index=False,

        date_format="%Y-%m-%d"
    )


    # ------------------------------------------------
    # SAVE COMPETITOR-ONLY KEYS
    # ------------------------------------------------

    competitor_without_transactions.to_csv(

        COMPETITOR_ONLY_FILE,

        index=False,

        date_format="%Y-%m-%d"
    )


    # ------------------------------------------------
    # FINAL MESSAGE
    # ------------------------------------------------

    print("\n========================================")
    print("DAY-3 PROCESSING COMPLETED")
    print("========================================")

    print("\nValidation Summary:")

    print(
        validation_summary
    )

    print("\nFiles created:")

    print(
        MERGED_OUTPUT_FILE
    )

    print(
        MERGE_REPORT_FILE
    )

    print(
        REGIONAL_UNMATCHED_FILE
    )

    print(
        COMPETITOR_ONLY_FILE
    )

    print(
        "\nDay-3 competitor pricing integration "
        "completed successfully."
    )


# ============================================================
# RUN PROGRAM
# ============================================================

if __name__ == "__main__":
    main()