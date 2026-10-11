"""Day 1 - read raw transactions and enrich them with region / date / week."""
import pandas as pd


def load_transactions(path):
    """Read the raw CSV as text-safe types. Validation happens in validate.py, not here."""
    return pd.read_csv(path, dtype={"order_id": "string", "market_id": "string",
                                    "category": "string", "channel": "string"})


def add_region_and_dates(clean: pd.DataFrame, attributes_path) -> pd.DataFrame:
    """Add region (from market_attributes), product, date, week_start (Monday) and revenue."""
    attrs = pd.read_csv(attributes_path, usecols=["market_id", "region"])
    out = clean.merge(attrs, on="market_id", how="left", validate="m:1")
    out["product"] = out["category"]
    out["date"] = out["order_timestamp"].dt.normalize()
    out["week_start"] = out["date"] - pd.to_timedelta(out["date"].dt.weekday, unit="D")
    out["revenue_usd"] = out["order_value_usd"]          # order_value_usd is already the order total
    return out
