"""Schema checks and the business-rule engine. One boolean column per rule: True = row breaks the rule."""
import pandas as pd
from .. import config as C


class ValidationError(ValueError):
    pass


def check_columns(df, required, source):
    missing = sorted(set(required) - set(df.columns))
    if missing:
        raise ValidationError(f"{source}: missing required columns {missing}")


def transaction_rules(t: pd.DataFrame, seen_ids=None) -> pd.DataFrame:
    """t = cleaned/parsed frame (see clean.clean_transactions). Returns rule flags.
    seen_ids: transaction_ids already accepted in EARLIER chunks (so duplicates are caught across chunks)."""
    qty_ok = t.quantity.notna() & (t.quantity > 0) & (t.quantity == t.quantity.round())
    price_known = t.price_inr.notna()
    r = pd.DataFrame({
        "missing_transaction_id": t.transaction_id.eq(""),
        "invalid_date": t.date.isna(),
        "date_out_of_range": t.date.notna() & ((t.date < pd.Timestamp(C.DATE_MIN)) | (t.date > pd.Timestamp(C.DATE_MAX))),
        "missing_region": t.region_status.eq("missing"),
        "unknown_region": t.region_status.eq("unknown"),
        "unknown_product": ~t.product_known,
        "invalid_quantity": ~qty_ok,
        "missing_price_and_revenue": ~price_known & t.revenue_inr.isna(),
        "invalid_price": price_known & (t.price_inr < 0),
        "invalid_discount": ~t.discount_pct.between(*C.DISCOUNT_RANGE),
        "invalid_fx_rate": ~(t.fx_inr_per_usd > 0),
        "revenue_mismatch": price_known & t.revenue_inr.notna() & qty_ok
                            & ((t.revenue_inr - t.price_inr * t.quantity).abs() > C.REVENUE_TOLERANCE_INR),
        "usd_inr_mismatch": price_known & t.price_usd.notna() & (t.fx_inr_per_usd > 0)
                            & ((t.price_usd - t.price_inr / t.fx_inr_per_usd).abs() > C.USD_TOLERANCE),
    }, index=t.index)
    # a repair that could not be completed (price missing, revenue present, quantity unusable)
    r["missing_price"] = ~price_known & t.revenue_inr.notna() & ~qty_ok & ~r.invalid_quantity
    # duplicates are judged only among otherwise-valid rows; the first occurrence is kept
    ok = ~r.any(axis=1)
    ids = t.loc[ok, "transaction_id"]
    dup = ids.duplicated().to_numpy() | ids.isin(seen_ids or set()).to_numpy()
    r["duplicate_transaction_id"] = t.index.isin(t.index[ok][dup])
    return r


def competitor_rules(c: pd.DataFrame) -> pd.DataFrame:
    r = pd.DataFrame({
        "invalid_date": c.date.isna(),
        "date_out_of_range": c.date.notna() & ((c.date < pd.Timestamp(C.DATE_MIN)) | (c.date > pd.Timestamp(C.DATE_MAX))),
        "missing_region": c.region_status.eq("missing"),
        "unknown_region": c.region_status.eq("unknown"),
        "unknown_product": ~c.product_known,
        "non_positive_price": c.competitor_price_inr.notna() & (c.competitor_price_inr <= 0),   # gaps (NaN) are kept
        "invalid_stock_rate": c.in_stock_rate.notna() & ~c.in_stock_rate.between(0, 1),
    }, index=c.index)
    ok = ~r.any(axis=1)
    keys = c.loc[ok, ["date", "region", "product_id", "competitor"]]
    dup_rows = keys.index[keys.duplicated().to_numpy()]
    r["duplicate_key"] = c.index.isin(dup_rows)
    return r


def split_by_rules(df, rules, raw, strict, source):
    bad = rules.any(axis=1)
    if strict and bad.any():
        counts = rules.sum()
        raise ValidationError(f"{source}: {int(bad.sum())} invalid rows -> {counts[counts > 0].to_dict()}")
    rejected = raw.loc[bad].copy()
    rejected["reject_reason"] = (rules[bad].apply(lambda r: ",".join(r.index[r.values]), axis=1)
                                 if len(rejected) else pd.Series(dtype=str))
    return df[~bad].copy(), rejected
