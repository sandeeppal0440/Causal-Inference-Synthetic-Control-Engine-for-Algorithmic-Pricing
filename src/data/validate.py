"""
Day 1 - validation rules.
Two policies, chosen with `strict`:
  strict=True  -> raise ValidationError on the first problem (fail fast)
  strict=False -> move bad rows into a 'rejected' table with the reason, keep going (default)
"""
import pandas as pd

TRANSACTION_COLUMNS = ["order_id", "order_timestamp", "market_id", "category",
                       "channel", "units", "order_value_usd", "discount_rate"]
COMPETITOR_COLUMNS = ["market_id", "week_start", "competitor", "competitor_price_usd",
                      "promo_flag", "in_stock_rate"]


class ValidationError(ValueError):
    """Raised when data does not meet the contract."""


def check_columns(df, required, source):
    missing = sorted(set(required) - set(df.columns))
    if missing:
        raise ValidationError(f"{source}: missing required columns {missing}")


def _split(df, rules: pd.DataFrame, strict: bool, source: str):
    """rules: one boolean column per rule, True = row violates the rule."""
    bad = rules.any(axis=1)
    if strict and bad.any():
        counts = rules.sum()
        raise ValidationError(f"{source}: {int(bad.sum())} invalid rows -> {counts[counts > 0].to_dict()}")
    rejected = df[bad].copy()
    if len(rejected):
        rejected["reject_reason"] = rules[bad].apply(lambda r: ",".join(r.index[r.values]), axis=1)
    return df[~bad].copy(), rejected


def validate_transactions(df, known_markets=None, strict=False):
    """Returns (clean_df, rejected_df, report_dict)."""
    check_columns(df, TRANSACTION_COLUMNS, "transactions")
    df = df.copy()
    df["order_timestamp"] = pd.to_datetime(df["order_timestamp"], errors="coerce")
    for c in ("units", "order_value_usd", "discount_rate"):
        df[c] = pd.to_numeric(df[c], errors="coerce")           # text like "abc" becomes NaN -> caught below

    rules = pd.DataFrame({
        "missing_order_id": df.order_id.isna(),
        "invalid_date": df.order_timestamp.isna(),
        "missing_market": df.market_id.isna(),
        "missing_product": df.category.isna(),
        "invalid_units": ~(df.units > 0),                       # business rule: an order has at least 1 unit
        "invalid_order_value": ~(df.order_value_usd >= 0),      # 0 allowed (free/promo order), negative not
        "invalid_discount": ~df.discount_rate.between(0, 1),
    }, index=df.index)
    if known_markets is not None:
        rules["unknown_market"] = ~df.market_id.isin(set(known_markets)) & df.market_id.notna()

    ok = ~rules.any(axis=1)                                      # duplicates judged among valid rows only
        dup_rows = df.index[ok][df.loc[ok, "order_id"].duplicated().to_numpy()]   # first occurrence is kept
    rules["duplicate_order_id"] = df.index.isin(dup_rows)

    clean, rejected = _split(df, rules, strict, "transactions")
    report = {"rows_in": len(df), "rows_clean": len(clean), "rows_rejected": len(rejected),
              "rule_violations": {k: int(v) for k, v in rules.sum().items() if v > 0}}
    return clean, rejected, report


def validate_competitor_prices(df, known_markets=None, strict=False):
    """Prices must be positive when present. Missing prices are KEPT (scraper gaps) and counted."""
    check_columns(df, COMPETITOR_COLUMNS, "competitor_prices")
    df = df.copy()
    df["week_start"] = pd.to_datetime(df["week_start"], errors="coerce")
    df["competitor_price_usd"] = pd.to_numeric(df["competitor_price_usd"], errors="coerce")
    rules = pd.DataFrame({
        "invalid_date": df.week_start.isna(),
        "missing_market": df.market_id.isna(),
        "non_positive_price": df.competitor_price_usd <= 0,     # NaN compares False -> gaps are not rejected
        "invalid_stock_rate": ~(df.in_stock_rate.isna() | df.in_stock_rate.between(0, 1)),
    }, index=df.index)
    if known_markets is not None:
        rules["unknown_market"] = ~df.market_id.isin(set(known_markets)) & df.market_id.notna()
    ok = ~rules.any(axis=1)
    dup_rows = df.index[ok][df.loc[ok].duplicated(["market_id", "week_start", "competitor"]).to_numpy()]
    rules["duplicate_key"] = df.index.isin(dup_rows)
    clean, rejected = _split(df, rules, strict, "competitor_prices")
    report = {"rows_in": len(df), "rows_clean": len(clean), "rows_rejected": len(rejected),
              "missing_price_rows_kept": int(clean.competitor_price_usd.isna().sum()),
              "rule_violations": {k: int(v) for k, v in rules.sum().items() if v > 0}}
    return clean, rejected, report
