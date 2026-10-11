import pandas as pd, pytest
from src.data import validate_transactions, validate_competitor_prices, ValidationError, add_region_and_dates

MARKETS = ["M1", "M2"]

def good():
    return pd.DataFrame({
        "order_id": ["T1", "T2", "T3"],
        "order_timestamp": ["2024-01-01 09:00", "2024-01-03 10:00", "2024-01-08 00:30"],
        "market_id": ["M1", "M1", "M2"], "category": ["Grocery", "Home", "Grocery"],
        "channel": ["app"] * 3, "units": [1, 2, 3],
        "order_value_usd": [10.0, 20.0, 30.0], "discount_rate": [0.1, 0.0, 0.2]})

def test_valid_data_passes():
    clean, rej, rep = validate_transactions(good(), MARKETS)
    assert len(clean) == 3 and len(rej) == 0 and rep["rows_rejected"] == 0

def test_missing_column_raises():
    with pytest.raises(ValidationError, match="units"):
        validate_transactions(good().drop(columns=["units"]), MARKETS)

def test_invalid_date_rejected():
    d = good(); d.loc[0, "order_timestamp"] = "not-a-date"
    clean, rej, _ = validate_transactions(d, MARKETS)
    assert len(clean) == 2 and rej.reject_reason.iloc[0] == "invalid_date"

def test_duplicate_id_rejected_first_kept():
    d = pd.concat([good(), good().iloc[[0]]], ignore_index=True)
    clean, rej, _ = validate_transactions(d, MARKETS)
    assert len(clean) == 3 and rej.reject_reason.iloc[0] == "duplicate_order_id"

def test_invalid_numeric_values_rejected():
    d = good(); d["units"] = d["units"].astype(object); d.loc[0, "units"] = "abc"; d.loc[1, "order_value_usd"] = -5; d.loc[2, "discount_rate"] = 1.5
    clean, rej, rep = validate_transactions(d, MARKETS)
    assert len(clean) == 0
    assert set(rep["rule_violations"]) == {"invalid_units", "invalid_order_value", "invalid_discount"}

def test_zero_order_value_is_allowed_but_zero_units_is_not():
    d = good(); d.loc[0, "order_value_usd"] = 0; d.loc[1, "units"] = 0
    clean, rej, _ = validate_transactions(d, MARKETS)
    assert "T1" in clean.order_id.tolist() and "T2" in rej.order_id.tolist()

def test_unknown_market_rejected():
    d = good(); d.loc[0, "market_id"] = "GHOST"
    _, rej, _ = validate_transactions(d, MARKETS)
    assert rej.reject_reason.iloc[0] == "unknown_market"

def test_strict_mode_raises():
    d = good(); d.loc[0, "units"] = -1
    with pytest.raises(ValidationError):
        validate_transactions(d, MARKETS, strict=True)

def test_competitor_gap_kept_but_bad_price_rejected():
    c = pd.DataFrame({"market_id": ["M1", "M1", "M1"], "week_start": ["2024-01-01"] * 3,
                      "competitor": ["A", "B", "C"], "competitor_price_usd": [10.0, None, -3.0],
                      "promo_flag": [0, 0, 0], "in_stock_rate": [0.9, 0.9, 0.9]})
    clean, rej, rep = validate_competitor_prices(c, MARKETS)
    assert len(clean) == 2 and rep["missing_price_rows_kept"] == 1 and rej.reject_reason.iloc[0] == "non_positive_price"

def test_week_start_is_monday_and_region_added(tmp_path):
    pd.DataFrame({"market_id": MARKETS, "region": ["North", "South"]}).to_csv(tmp_path / "a.csv", index=False)
    clean, _, _ = validate_transactions(good(), MARKETS)
    out = add_region_and_dates(clean, tmp_path / "a.csv")
    assert out.week_start.dt.strftime("%Y-%m-%d").tolist() == ["2024-01-01", "2024-01-01", "2024-01-08"]
    assert out.region.tolist() == ["North", "North", "South"]
