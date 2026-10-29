from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]

# Known issues found by the Day 1 / Day 2 checks. The tests allow these
# documented counts, but fail if the data gets WORSE than what we recorded.
KNOWN_DUPLICATE_TRANSACTION_IDS = 18
KNOWN_DUPLICATE_QUOTE_IDS = 20
KNOWN_ZERO_UNIT_ROWS = 20

TRANSACTION_COLUMNS = [
    "transaction_id", "transaction_date", "region_id", "product_id",
    "units", "list_price", "selling_price", "revenue",
]
COMPETITOR_COLUMNS = [
    "quote_id", "quote_date", "region_id", "product_id", "competitor_price",
]
MERGED_COLUMNS = [
    "transaction_date", "region_id", "product_id", "total_units",
    "total_revenue", "competitor_avg_price", "competitor_merge_status",
]


@pytest.fixture(scope="module")
def transactions():
    return pd.read_csv(ROOT / "regional_transactions.csv")


@pytest.fixture(scope="module")
def competitor():
    return pd.read_csv(ROOT / "competitor_pricing.csv")


@pytest.fixture(scope="module")
def merged():
    return pd.read_csv(ROOT / "outputs" / "day3_market_competitor_merged.csv")


@pytest.fixture(scope="module")
def regional():
    return pd.read_csv(ROOT / "outputs" / "regional_product_daily_aggregated_new.csv")


# ---------- 1. Required columns ----------
def test_transactions_required_columns(transactions):
    assert set(TRANSACTION_COLUMNS) <= set(transactions.columns)


def test_competitor_required_columns(competitor):
    assert set(COMPETITOR_COLUMNS) <= set(competitor.columns)


def test_merged_required_columns(merged):
    assert set(MERGED_COLUMNS) <= set(merged.columns)


# ---------- 2. Unique IDs ----------
def test_transaction_ids_unique_within_known_limit(transactions):
    dups = transactions["transaction_id"].duplicated().sum()
    assert dups <= KNOWN_DUPLICATE_TRANSACTION_IDS


def test_quote_ids_unique_within_known_limit(competitor):
    dups = competitor["quote_id"].duplicated().sum()
    assert dups <= KNOWN_DUPLICATE_QUOTE_IDS


def test_merged_keys_fully_unique(merged):
    keys = ["transaction_date", "region_id", "product_id"]
    assert merged.duplicated(subset=keys).sum() == 0


# ---------- 3. Positive prices ----------
def test_selling_price_positive(transactions):
    prices = transactions["selling_price"].dropna()
    assert (prices > 0).all()


def test_list_price_positive(transactions):
    assert (transactions["list_price"] > 0).all()


def test_competitor_price_positive(competitor):
    prices = competitor["competitor_price"].dropna()
    assert (prices > 0).all()


def test_merged_competitor_price_positive(merged):
    assert (merged["competitor_avg_price"] > 0).all()


def test_zero_unit_rows_within_known_limit(transactions):
    assert (transactions["units"] <= 0).sum() <= KNOWN_ZERO_UNIT_ROWS


# ---------- 4. Valid revenue ----------
def test_revenue_positive(transactions):
    assert (transactions["revenue"] > 0).all()


def test_revenue_matches_units_times_price(transactions):
    """Revenue should equal units x selling_price for rows with valid units."""
    valid = transactions[(transactions["units"] > 0) & transactions["selling_price"].notna()]
    diff = (valid["units"] * valid["selling_price"] - valid["revenue"]).abs()
    assert (diff <= 0.05).all()


def test_merged_revenue_not_negative(merged):
    assert (merged["total_revenue"] >= 0).all()


# ---------- 5. Valid dates ----------
def test_transaction_dates_valid(transactions):
    dates = pd.to_datetime(transactions["transaction_date"], errors="coerce")
    assert dates.notna().all()


def test_competitor_dates_valid(competitor):
    dates = pd.to_datetime(competitor["quote_date"], errors="coerce")
    assert dates.notna().all()


def test_merged_dates_in_expected_range(merged):
    dates = pd.to_datetime(merged["transaction_date"], errors="coerce")
    assert dates.notna().all()
    assert dates.min() >= pd.Timestamp("2026-01-01")
    assert dates.max() <= pd.Timestamp("2026-08-31")


# ---------- 6. Merge checks ----------
def test_merge_keeps_all_regional_rows(regional, merged):
    assert len(merged) == len(regional)


def test_merge_has_no_missing_competitor_price(merged):
    assert merged["competitor_avg_price"].notna().all()


# ---------- 7. Prove the checks can detect bad data ----------
def test_detection_catches_bad_data():
    bad = pd.DataFrame({
        "transaction_id": ["T1", "T1"],
        "selling_price": [-5.0, 10.0],
        "units": [0, 2],
        "revenue": [10.0, 99.0],
    })
    assert bad["transaction_id"].duplicated().sum() == 1
    assert (bad["selling_price"] <= 0).sum() == 1
    assert (bad["units"] <= 0).sum() == 1
    assert ((bad["units"] * bad["selling_price"] - bad["revenue"]).abs() > 0.05).all()