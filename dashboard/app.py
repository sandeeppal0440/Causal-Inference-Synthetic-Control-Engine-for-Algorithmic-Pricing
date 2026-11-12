import streamlit as st
import pandas as pd
from pathlib import Path

from data.data_loader import load_dataset
from utils.filters import apply_filters
from data.comparison import build_comparison, DONOR_POOLS
from data.causal_results import load_approved_causal_results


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


def ate_cate_results_page():
    st.title("ATE / CATE Results")

    st.caption(
        "View approved average and segment-level treatment effects, "
        "confidence intervals and business interpretations."
    )

    try:
        results = load_approved_causal_results()

    except FileNotFoundError:
        st.warning(
            "ATE/CATE results are not available yet. "
            "The result files or approval metadata are missing."
        )

        st.info(
            "The project currently contains prepared CATE inputs. "
            "CATE estimation has not yet been performed."
        )

        results = None

    except PermissionError as error:
        st.warning(str(error))
        results = None

    except (ValueError, pd.errors.ParserError) as error:
        st.error(f"Unable to validate causal results: {error}")
        results = None

    if results is not None:
        ate_df = results["ate"]
        cate_df = results["cate"]
        metadata = results["metadata"]

        st.success("Approved causal results loaded successfully.")

        st.caption(
            f"Approval status: {metadata['approval_status']}"
        )

        st.divider()

        st.subheader("Average Treatment Effect (ATE)")

        for index, row in ate_df.iterrows():
            st.markdown(f"**Outcome: {row['outcome']}**")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "ATE Estimate",
                f"{row['estimate']:,.4f}"
            )

            col2.metric(
                "Confidence Interval Lower",
                f"{row['ci_lower']:,.4f}"
            )

            col3.metric(
                "Confidence Interval Upper",
                f"{row['ci_upper']:,.4f}"
            )

            st.caption(
                f"Confidence level: {row['confidence_level']:.0%} | "
                f"Estimator: {row['estimator']}"
            )

            if row["ci_lower"] > 0:
                st.success(
                    "The confidence interval is entirely above zero, "
                    "indicating a positive estimated effect."
                )

            elif row["ci_upper"] < 0:
                st.error(
                    "The confidence interval is entirely below zero, "
                    "indicating a negative estimated effect."
                )

            else:
                st.warning(
                    "The confidence interval includes zero. "
                    "The estimated effect is statistically uncertain "
                    "at the reported confidence level."
                )

        st.divider()

        st.subheader("Conditional Average Treatment Effect (CATE)")

        cate_display = cate_df.copy()

        def classify_segment(row):
            if row["ci_lower"] > 0:
                return "Positive effect"

            if row["ci_upper"] < 0:
                return "Negative effect"

            return "Uncertain effect"

        cate_display["segment_effect"] = cate_display.apply(
            classify_segment,
            axis=1
        )

        st.dataframe(
            cate_display,
            width="stretch"
        )

        st.download_button(
            label="Download CATE Results",
            data=cate_display.to_csv(index=False).encode("utf-8"),
            file_name="approved_cate_results.csv",
            mime="text/csv"
        )

        st.subheader("Strategy Translation")

        for _, row in cate_display.iterrows():
            st.markdown(
                f"**{row['segment_label']} "
                f"({row['segment_type']})**"
            )

            if row["segment_effect"] == "Positive effect":
                st.write(
                    f"The estimated treatment effect on "
                    f"{row['outcome']} is positive for this segment. "
                    "Review the business impact and costs before "
                    "considering pricing changes."
                )

            elif row["segment_effect"] == "Negative effect":
                st.write(
                    f"The estimated treatment effect on "
                    f"{row['outcome']} is negative for this segment. "
                    "Review the potential business impact before "
                    "making pricing decisions."
                )

            else:
                st.write(
                    "The confidence interval includes zero. "
                    "There is insufficient evidence of a clear "
                    "positive or negative effect for this segment. "
                    "Avoid making a strong pricing decision based "
                    "on this estimate alone."
                )

        st.download_button(
            label="Download Complete CATE Table",
            data=cate_display.to_csv(index=False).encode("utf-8"),
            file_name="cate_segment_analysis.csv",
            mime="text/csv",
            key="download_complete_cate"
        )

    else:
        st.info(
            "Strategy recommendations will become available "
            "after ATE/CATE estimates are generated and approved."
        )

    st.divider()

    st.subheader("Supporting Diagnostic Reports")

    project_root = Path(__file__).resolve().parents[1]

    diagnostic_files = {
        "R01 Donor Diagnostics":
            "data/processed/donor_diagnostics/donor_diagnostics_R01.csv",

        "R04 Donor Diagnostics":
            "data/processed/donor_diagnostics/donor_diagnostics_R04.csv",

        "R01 Donor Sensitivity":
            "data/processed/donor_sensitivity/donor_sensitivity_R01.csv",

        "R04 Donor Sensitivity":
            "data/processed/donor_sensitivity/donor_sensitivity_R04.csv"
    }

    for label, relative_path in diagnostic_files.items():
        file_path = project_root / relative_path

        if file_path.exists():
            with open(file_path, "rb") as file:
                st.download_button(
                    label=f"Download {label}",
                    data=file.read(),
                    file_name=file_path.name,
                    mime="text/csv",
                    key=f"diagnostic_{label}"
                )
        else:
            st.warning(f"{label} file is unavailable.")


pages = [
    st.Page(home_page, title="Home", icon="🏠", default=True),
    st.Page(regional_daily_page, title="Daily Regional Data", icon="📅"),
    st.Page(regional_weekly_page, title="Weekly Regional Data", icon="📆"),
    st.Page(product_page, title="Product Data", icon="📦"),
    st.Page(transactions_page, title="Transactions", icon="📋"),
    st.Page(cate_page, title="CATE Inputs", icon="📊"),
    st.Page(
        actual_vs_donor_page,
        title="Actual vs Donor Comparison",
        icon="📈"
    ),
    st.Page(
        ate_cate_results_page,
        title="ATE/CATE Results",
        icon="📊"
    )
]

navigation = st.navigation(pages)
navigation.run()