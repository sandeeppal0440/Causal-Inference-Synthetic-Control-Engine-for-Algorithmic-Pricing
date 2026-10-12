"""Integration test: the pipeline must find EXACTLY the problems that were injected into the dataset."""
import pathlib, sys
import pandas as pd, pytest
ROOT = pathlib.Path(__file__).parents[1]
KEY = ROOT / "data/validation/data_quality_issues_key.csv"
pytestmark = pytest.mark.skipif(not (KEY.exists() and (ROOT / "data/raw/transactions.csv").exists()),
                                reason="dataset not present")


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    from src.pipeline import run_day1
    out = tmp_path_factory.mktemp("out")
    report = run_day1(ROOT / "data/raw", out)
    return report, out


def _rows(path, col="_source_row"):
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def test_rejected_rows_match_answer_key_exactly(result):
    _, out = result
    key = pd.read_csv(KEY)
    for src, fname in [("transactions.csv", "rejected_transactions.csv"),
                       ("competitor_prices.csv", "rejected_competitor_prices.csv")]:
        exp = key[(key.source_file == src) & (key.expected_action == "reject")].set_index("row_number").issue
        got = _rows(out / fname).set_index("_source_row").reject_reason
        got.index = got.index.astype(int)
        assert set(got.index) == set(exp.index), (src, len(got), len(exp))
        assert (got.loc[exp.index] == exp).all()


def test_repair_counts_match_answer_key(result):
    report, _ = result
    key = pd.read_csv(KEY)
    for src, name in [("transactions.csv", "transactions"), ("competitor_prices.csv", "competitor_prices")]:
        exp = key[(key.source_file == src) & (key.expected_action == "repair")].issue.value_counts().to_dict()
        assert report[name]["repairs"] == exp


def test_warning_and_kept_gaps_match(result):
    report, _ = result
    key = pd.read_csv(KEY)
    n = lambda s, i: int(((key.source_file == s) & (key.issue == i)).sum())
    assert report["transactions"]["warnings"]["zero_price_kept"] == n("transactions.csv", "zero_price_kept")
    assert report["competitor_prices"]["missing_price_rows_kept"] == n("competitor_prices.csv", "missing_price")
    assert report["competitor_prices"]["missing_stock_rate_rows_kept"] == n("competitor_prices.csv", "missing_stock_rate")


def test_clean_output_is_internally_consistent(result):
    _, out = result
    c = pd.read_csv(out / "validated_transactions.csv")
    assert c.transaction_id.is_unique and (c.quantity > 0).all() and (c.price_inr >= 0).all()
    assert ((c.revenue_inr - c.price_inr * c.quantity).abs() <= 0.5).all()
    assert ((c.price_usd - c.price_inr / c.fx_inr_per_usd).abs() <= 0.01).all()
    assert c.region.isin(pd.read_csv(ROOT / "data/raw/market_master.csv").region).all()
