import streamlit as st
import pandas as pd

from data.data_loader import load_dataset
from utils.filters import apply_filters


st.set_page_config(
    page_title="Algorithmic Pricing Dashboard",
    page_icon="📊",
    layout="wide"
)


def render_filters(df, key):
    regions = None
    products = None
    start_date = None
    end_date = None

    if "region_name" in df.columns:
        available_regions = sorted(df["region_name"].dropna().unique())

        selected_regions = st.sidebar.multiselect(
            "Select Region",
            available_regions,
            default=available_regions,
            key=f"{key}_region"
        )

        regions = selected_regions

    if "product_name" in df.columns:
        available_products = sorted(df["product_name"].dropna().unique())

        selected_products = st.sidebar.multiselect(
            "Select Product",
            available_products,
            default=available_products,
            key=f"{key}_product"
        )

        products = selected_products

    date_column = (
        "week_start"
        if "week_start" in df.columns
        else "transaction_date"
        if "transaction_date" in df.columns
        else None
    )

    if date_column:
        min_date = df[date_column].min().date()
        max_date = df[date_column].max().date()

        selected_dates = st.sidebar.date_input(
            "Select Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
            key=f"{key}_date"
        )

        if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
            start_date, end_date = selected_dates

    filtered_df = apply_filters(
        df,
        selected_regions=regions,
        selected_products=products,
        start_date=start_date,
        end_date=end_date
    )

    return filtered_df


def home_page():
    st.title("Algorithmic Pricing Dashboard")

    st.write(
        "Dashboard for exploring regional pricing, "
        "product performance and prepared causal analysis data."
    )

    st.info("Select a page from the navigation menu to explore the datasets.")

    st.subheader("Available Datasets")

    datasets = {
        "Transactions": "transactions",
        "Daily Regional Data": "daily",
        "Weekly Regional Data": "weekly",
        "Product Daily Data": "product_daily",
        "CATE Input Data": "cate"
    }

    for label, name in datasets.items():
        df = load_dataset(name)
        st.metric(label, f"{len(df):,} rows")


def regional_daily_page():
    st.title("Regional Daily Data")

    df = load_dataset("daily")
    filtered_df = render_filters(df, "daily")

    st.write(f"Records: {len(filtered_df):,}")
    st.dataframe(filtered_df, use_container_width=True)


def regional_weekly_page():
    st.title("Regional Weekly Data")

    df = load_dataset("weekly")
    filtered_df = render_filters(df, "weekly")

    st.write(f"Records: {len(filtered_df):,}")
    st.dataframe(filtered_df, use_container_width=True)


def product_page():
    st.title("Product Data")

    df = load_dataset("product_daily")
    filtered_df = render_filters(df, "product")

    st.write(f"Records: {len(filtered_df):,}")
    st.dataframe(filtered_df, use_container_width=True)


def transactions_page():
    st.title("Transaction Data")

    df = load_dataset("transactions")
    filtered_df = render_filters(df, "transactions")

    st.write(f"Records: {len(filtered_df):,}")
    st.dataframe(filtered_df, use_container_width=True)


def cate_page():
    st.title("CATE Input Data")

    df = load_dataset("cate")
    filtered_df = render_filters(df, "cate")

    st.write(f"Records: {len(filtered_df):,}")
    st.dataframe(filtered_df, use_container_width=True)


pages = [
    st.Page(home_page, title="Home", icon="🏠", default=True),
    st.Page(regional_daily_page, title="Daily Regional Data", icon="📅"),
    st.Page(regional_weekly_page, title="Weekly Regional Data", icon="📆"),
    st.Page(product_page, title="Product Data", icon="📦"),
    st.Page(transactions_page, title="Transactions", icon="📋"),
    st.Page(cate_page, title="CATE Inputs", icon="📊")
]

navigation = st.navigation(pages)
navigation.run()