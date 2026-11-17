import pandas as pd


def filter_by_region(df, selected_regions):
    if not selected_regions:
        return df.iloc[0:0].copy()

    return df[df["region_name"].isin(selected_regions)].copy()


def filter_by_product(df, selected_products):
    if not selected_products:
        return df.iloc[0:0].copy()

    return df[df["product_name"].isin(selected_products)].copy()


def filter_by_date(df, start_date, end_date, date_column="transaction_date"):
    dates = pd.to_datetime(df[date_column])

    start_date = pd.to_datetime(start_date)
    end_date = pd.to_datetime(end_date)

    return df[
        (dates >= start_date) &
        (dates <= end_date)
    ].copy()


def apply_filters(
    df,
    selected_regions=None,
    selected_products=None,
    start_date=None,
    end_date=None
):
    filtered_df = df.copy()

    if selected_regions is not None:
        filtered_df = filter_by_region(
            filtered_df, selected_regions
        )

    if selected_products is not None and "product_name" in filtered_df.columns:
        filtered_df = filter_by_product(
            filtered_df, selected_products
        )

    if start_date is not None and end_date is not None:
        date_column = (
            "week_start"
            if "week_start" in filtered_df.columns
            else "transaction_date"
        )

        filtered_df = filter_by_date(
            filtered_df, start_date, end_date, date_column
        )

    return filtered_df