import streamlit as st
import pandas as pd

from data.data_loader import load_dataset
from utils.filters import apply_filters
from data.comparison import build_comparison, DONOR_POOLS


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
    st.dataframe(filtered_df, width="stretch")


def regional_weekly_page():
    st.title("Regional Weekly Data")

    df = load_dataset("weekly")
    filtered_df = render_filters(df, "weekly")

    st.write(f"Records: {len(filtered_df):,}")
    st.dataframe(filtered_df, width="stretch")


def product_page():
    st.title("Product Data")

    df = load_dataset("product_daily")
    filtered_df = render_filters(df, "product")

    st.write(f"Records: {len(filtered_df):,}")
    st.dataframe(filtered_df, width="stretch")


def transactions_page():
    st.title("Transaction Data")

    df = load_dataset("transactions")
    filtered_df = render_filters(df, "transactions")

    st.write(f"Records: {len(filtered_df):,}")
    st.dataframe(filtered_df, width="stretch")


def cate_page():
    st.title("CATE Input Data")

    df = load_dataset("cate")
    filtered_df = render_filters(df, "cate")

    st.write(f"Records: {len(filtered_df):,}")
    st.dataframe(filtered_df, width="stretch")


def actual_vs_donor_page():
    st.title("Actual vs Donor Revenue Comparison")

    st.caption(
        "Compare actual market revenue with an equal-weight "
        "average of selected donor markets."
    )

    df = load_dataset("product_daily")

    treated_market = st.sidebar.selectbox(
        "Select Treated Region",
        ["R01", "R04"],
        key="comparison_region"
    )

    available_donors = sorted(
        set(df["region_id"].unique()) - {treated_market}
    )

    default_donors = [
        donor for donor in DONOR_POOLS[treated_market]
        if donor in available_donors
    ]

    selected_donors = st.sidebar.multiselect(
        "Select Donor Regions",
        available_donors,
        default=default_donors,
        key="comparison_donors"
    )

    available_products = sorted(
        df["product_name"].dropna().unique()
    )

    selected_products = st.sidebar.multiselect(
        "Select Products",
        available_products,
        default=available_products,
        key="comparison_products"
    )

    min_date = df["transaction_date"].min().date()
    max_date = df["transaction_date"].max().date()

    selected_dates = st.sidebar.date_input(
        "Select Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
        key="comparison_dates"
    )

    if not isinstance(selected_dates, (tuple, list)) or len(selected_dates) != 2:
        st.info("Please select both start and end dates.")
        return

    start_date, end_date = selected_dates

    if not selected_donors:
        st.warning("Select at least one donor region.")
        return

    if not selected_products:
        st.warning("Select at least one product.")
        return

    filtered = df[
        df["product_name"].isin(selected_products)
        & df["region_id"].isin(
            [treated_market] + selected_donors
        )
        & df["transaction_date"].between(
            pd.Timestamp(start_date),
            pd.Timestamp(end_date)
        )
    ]

    regional_data = (
        filtered.groupby(
            ["transaction_date", "region_id"],
            as_index=False
        )["total_revenue"]
        .sum()
    )

    try:
        comparison, metrics = build_comparison(
            regional_data,
            treated_market,
            selected_donors,
            start_date,
            end_date
        )

    except ValueError as error:
        st.warning(str(error))
        return

    st.subheader("Comparison Metrics")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Treated Region",
        metrics["treated_market"]
    )

    col2.metric(
        "Donor Regions",
        len(metrics["donor_markets"])
    )

    col3.metric(
        "Pre-period RMSE",
        f"{metrics['pre_period_rmse']:,.2f}"
    )

    correlation = metrics["pre_period_correlation"]

    col4.metric(
        "Pre-period Correlation",
        f"{correlation:.4f}" if pd.notna(correlation) else "N/A"
    )

    if pd.notna(correlation) and correlation < 0.3:
        st.warning(
            "The pre-period correlation is low. "
            "The donor average should be treated as a baseline "
            "diagnostic, not a validated synthetic control."
        )

    st.subheader("Actual vs Donor Average Revenue")

    chart_data = comparison.set_index("transaction_date")[
        ["actual_revenue", "donor_average_revenue"]
    ]

    st.line_chart(chart_data)

    st.subheader("Revenue Difference")

    difference_data = comparison.set_index(
        "transaction_date"
    )[["revenue_difference"]]

    st.bar_chart(difference_data)

    st.subheader("Comparison Data")

    st.dataframe(comparison, width="stretch")

    csv_data = comparison.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="Download Comparison CSV",
        data=csv_data,
        file_name=f"{treated_market}_revenue_comparison.csv",
        mime="text/csv"
    )

    st.info(
        "Note: Donor revenue is calculated using an equal-weight "
        "average. This is not a fitted synthetic-control model."
    )


pages = [
    st.Page(home_page, title="Home", icon="🏠", default=True),
    st.Page(regional_daily_page, title="Daily Regional Data", icon="📅"),
    st.Page(regional_weekly_page, title="Weekly Regional Data", icon="📆"),
    st.Page(product_page, title="Product Data", icon="📦"),
    st.Page(transactions_page, title="Transactions", icon="📋"),
    st.Page(cate_page, title="CATE Inputs", icon="📊"),
    st.Page(actual_vs_donor_page, title="Actual vs Donor Comparison", icon="📈")
]

navigation = st.navigation(pages)
navigation.run()