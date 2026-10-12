"""
Parsing + safe repairs. Everything here is reversible/explainable: each repair is recorded in a
`data_quality_flags` column so downstream users can see exactly what was changed.
"""
import numpy as np, pandas as pd
from .. import config as C


def parse_dates(s: pd.Series):
    """ISO yyyy-mm-dd first; fall back to dd/mm/yyyy (documented convention). Returns (dates, repaired_mask)."""
    iso = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    slash = pd.to_datetime(s.where(iso.isna()), format="%d/%m/%Y", errors="coerce")
    return iso.fillna(slash), iso.isna() & slash.notna()


def parse_money(s: pd.Series):
    """'₹1,299.00' / 'Rs. 499' / '499.00' -> number. Returns (numbers, had_symbol_mask). Blank -> NaN."""
    cleaned = s.str.replace(r"(?i)rs\.?|₹|,|\s", "", regex=True)
    num = pd.to_numeric(cleaned.where(cleaned != ""), errors="coerce")
    return num, num.notna() & (cleaned != s)


def build_alias_map(market_master: pd.DataFrame) -> dict:
    amap = {}
    for _, row in market_master.iterrows():
        names = [row["region"]] + [a for a in str(row["aliases"]).split("|") if a and a != "nan"]
        for n in names:
            k = n.strip().casefold()
            if amap.get(k, row["region"]) != row["region"]:
                raise ValueError(f"alias '{n}' maps to two regions")
            amap[k] = row["region"]
    return amap


def normalize_region(s: pd.Series, amap: dict):
    """Returns (canonical_region, status) with status in ok / repaired / missing / unknown."""
    key = s.str.strip().str.casefold()
    canon = key.map(amap)
    status = np.select([key.eq(""), canon.isna(), s != canon], ["missing", "unknown", "repaired"], "ok")
    return canon, pd.Series(status, index=s.index)


def join_flags(flags: pd.DataFrame) -> pd.Series:
    """One boolean column per repair -> a comma-separated text column ('' when nothing was changed)."""
    arr = np.full(len(flags), "", dtype=object)
    for name in flags.columns:
        m = flags[name].to_numpy(dtype=bool)
        arr[m] = np.where(arr[m] == "", name, arr[m] + "," + name)
    return pd.Series(arr, index=flags.index)


def _strip_all(df):
    out = df.copy()
    for c in out.columns:
        if c != "_source_row":
            out[c] = out[c].astype(str).str.strip()
    return out


def clean_transactions(raw: pd.DataFrame, markets: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    t = _strip_all(raw)
    fixes = pd.DataFrame(index=t.index)

    t["date"], fixes["date_format"] = parse_dates(t["date"])
    t["region"], t["region_status"] = normalize_region(raw["region"].astype(str), build_alias_map(markets))
    fixes["region_name"] = t["region_status"].eq("repaired")
    t["region"] = t["region"].where(t["region_status"].isin(["ok", "repaired"]), raw["region"])

    for col in ("price_inr", "revenue_inr", "price_usd", "revenue_usd", "list_price_inr", "fx_inr_per_usd"):
        t[col], sym = parse_money(t[col])
        if col == "price_inr":
            fixes["price_format"] = sym
    t["quantity"] = pd.to_numeric(t["quantity"].where(t["quantity"] != ""), errors="coerce")
    t["discount_pct"] = pd.to_numeric(t["discount_pct"].where(t["discount_pct"] != ""), errors="coerce")

    pm = products.set_index("product_id")                       # reference check + canonical product info
    t["product_known"] = t["product_id"].isin(pm.index)
    t["category"] = t["product_id"].map(pm["category"])
    t["product"] = t["product_id"].map(pm["product"]).fillna(t["product"])
    t["state"] = t["region"].map(markets.set_index("region")["state"])

    # safe repairs: derive ONE missing field from the other two, only when those are valid
    qty_ok = t.quantity.notna() & (t.quantity > 0) & (t.quantity == t.quantity.round())
    fix_price = t.price_inr.isna() & t.revenue_inr.notna() & qty_ok
    t.loc[fix_price, "price_inr"] = (t.revenue_inr / t.quantity).round(2)[fix_price]
    fix_rev = t.revenue_inr.isna() & t.price_inr.notna() & qty_ok & ~fix_price
    t.loc[fix_rev, "revenue_inr"] = (t.price_inr * t.quantity).round(2)[fix_rev]
    fixes["missing_price"], fixes["missing_revenue"] = fix_price, fix_rev

    t["data_quality_flags"] = join_flags(fixes)
    return t


def clean_competitor(raw: pd.DataFrame, markets: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    c = _strip_all(raw)
    fixes = pd.DataFrame(index=c.index)
    c["date"], _ = parse_dates(c["date"])
    c["region"], c["region_status"] = normalize_region(raw["region"].astype(str), build_alias_map(markets))
    fixes["region_name"] = c["region_status"].eq("repaired")
    c["region"] = c["region"].where(c["region_status"].isin(["ok", "repaired"]), raw["region"])
    for col in ("competitor_price_inr", "competitor_price_usd", "fx_inr_per_usd"):
        c[col], _ = parse_money(c[col])
    c["in_stock_rate"] = pd.to_numeric(c["in_stock_rate"].where(c["in_stock_rate"] != ""), errors="coerce")
    c["promo_flag"] = pd.to_numeric(c["promo_flag"], errors="coerce")
    c["product_known"] = c["product_id"].isin(set(products.product_id))
    c["data_quality_flags"] = join_flags(fixes)
    return c
