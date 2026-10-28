from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def load_csv(name):
    return pd.read_csv(ROOT / name)


def check_missing(df):
    """Columns with missing values and how many."""
    m = df.isna().sum()
    return m[m > 0].to_dict()


def check_duplicates(df, id_col):
    return {
        "duplicate_rows": int(df.duplicated().sum()),
        "duplicate_ids": int(df[id_col].duplicated().sum()),
    }


def check_invalid_dates(df, date_col):
    parsed = pd.to_datetime(df[date_col], errors="coerce")
    return int(parsed.isna().sum())


def check_non_positive(df, col):
    values = pd.to_numeric(df[col], errors="coerce")
    return int((values <= 0).sum())


def run_checks(name, df, id_col, date_col, price_col, qty_col=None):
    print(f"\n===== {name} =====")
    print("Rows, columns       :", df.shape)
    print("Missing values      :", check_missing(df))
    print("Duplicates          :", check_duplicates(df, id_col))
    print("Invalid dates       :", check_invalid_dates(df, date_col))
    print("Zero/negative price :", check_non_positive(df, price_col))
    if qty_col:
        print("Zero/negative qty   :", check_non_positive(df, qty_col))
    print("Data types:")
    print(df.dtypes.to_string())


if __name__ == "__main__":
    run_checks("Transactions", load_csv("regional_transactions.csv"),
               "transaction_id", "transaction_date", "selling_price", "units")
    run_checks("Competitor pricing", load_csv("competitor_pricing.csv"),
               "quote_id", "quote_date", "competitor_price")