from pathlib import Path

import pandas as pd
import streamlit as st


ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data" / "processed"

FILES = {
    "transactions": "regional_transactions_cleaned.csv",
    "daily": "regional_daily_aggregated.csv",
    "weekly": "regional_weekly_aggregated.csv",
    "product_daily": "regional_product_daily_aggregated.csv",
    "cate": "cate/cate_matrix_v1.csv",
}

REQUIRED_COLUMNS = {
    "transactions": [
        "transaction_date", "region_id", "region_name",
        "product_id", "product_name", "category",
        "units", "selling_price", "revenue",
        "pricing_treatment_flag"
    ],
    "daily": [
        "transaction_date", "region_id", "region_name",
        "transaction_count", "total_revenue",
        "average_selling_price"
    ],
    "weekly": [
        "week_start", "region_id", "region_name",
        "transaction_count", "total_revenue",
        "average_selling_price"
    ],
    "product_daily": [
        "transaction_date", "region_id", "product_id",
        "region_name", "product_name", "category",
        "transaction_count", "total_revenue"
    ],
    "cate": [
        "transaction_date", "revenue",
        "pricing_treatment_flag", "demand_index",
        "inventory_level", "customer_segment",
        "channel", "category"
    ],
}


@st.cache_data
def load_dataset(dataset_name):
    if dataset_name not in FILES:
        raise ValueError(f"Unknown dataset: {dataset_name}")

    file_path = DATA_DIR / FILES[dataset_name]

    if not file_path.exists():
        raise FileNotFoundError(f"Dataset not found: {file_path}")

    df = pd.read_csv(file_path)

    missing_columns = set(REQUIRED_COLUMNS[dataset_name]) - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"{dataset_name} is missing required columns: "
            f"{sorted(missing_columns)}"
        )

    date_column = (
        "week_start" if dataset_name == "weekly"
        else "transaction_date"
    )

    df[date_column] = pd.to_datetime(
        df[date_column], errors="coerce"
    )

    return df


def load_all_datasets():
    return {
        name: load_dataset(name)
        for name in FILES
    }