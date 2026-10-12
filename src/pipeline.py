"""
Day 1 pipeline:  raw CSV -> parse/repair -> validate -> save clean + rejected + report.
Transactions are processed in chunks (memory stays flat). Run from the repo root:
    python -m src.pipeline            (add --strict to stop on the first bad row)
"""
import argparse, json
from collections import Counter
from pathlib import Path
import pandas as pd
from . import config as C
from .data import (load_transactions, load_competitor_prices, clean_transactions, clean_competitor,
                   transaction_rules, competitor_rules, split_by_rules, check_columns)

OUT_COLS = ["transaction_id", "date", "order_time", "region", "state", "product_id", "product", "category",
            "channel", "payment_method", "customer_id", "list_price_inr", "discount_pct", "price_inr", "quantity",
            "revenue_inr", "fx_inr_per_usd", "price_usd", "revenue_usd", "data_quality_flags", "_source_row"]


def _flag_counts(series):
    return series[series != ""].str.split(",").explode().value_counts().to_dict()


def run_day1(raw_dir="data/raw", out_dir="data/processed", strict=False, chunksize=C.CHUNKSIZE):
    raw_dir, out_dir = Path(raw_dir), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    markets = pd.read_csv(raw_dir / "market_master.csv", encoding="utf-8-sig")
    products = pd.read_csv(raw_dir / "product_master.csv", encoding="utf-8-sig")
    check_columns(markets, C.MARKET_REQUIRED, "market_master")
    check_columns(products, C.PRODUCT_REQUIRED, "product_master")

    # ---------------- transactions (chunked)
    seen, first = set(), True
    n_in = n_clean = n_rej = zero_price = 0
    reasons, repairs = Counter(), Counter()
    rev_inr = rev_usd = 0.0
    dmin = dmax = None
    pairs, regions, prods = [], set(), set()
    for raw in load_transactions(raw_dir / "transactions.csv", chunksize):
        if first:
            check_columns(raw, C.TX_REQUIRED, "transactions")
        t = clean_transactions(raw, markets, products)
        rules = transaction_rules(t, seen)
        clean, rejected = split_by_rules(t, rules, raw, strict, "transactions")
        seen.update(clean.transaction_id)
        clean["date"] = clean["date"].dt.strftime("%Y-%m-%d")
        clean[OUT_COLS].to_csv(out_dir / "validated_transactions.csv", index=False, encoding="utf-8",
                               mode="w" if first else "a", header=first)
        rejected.to_csv(out_dir / "rejected_transactions.csv", index=False, encoding="utf-8",
                        mode="w" if first else "a", header=first)
        first = False
        n_in += len(raw); n_clean += len(clean); n_rej += len(rejected)
        reasons.update({k: int(v) for k, v in rules.sum().items() if v > 0})
        repairs.update(_flag_counts(clean["data_quality_flags"]))
        zero_price += int((clean.price_inr == 0).sum())
        rev_inr += float(clean.revenue_inr.sum()); rev_usd += float(clean.revenue_usd.sum())
        if len(clean):
            dmin = min(filter(None, [dmin, clean.date.min()])); dmax = max(filter(None, [dmax, clean.date.max()]))
            pairs.append(clean[["region", "date"]].drop_duplicates())
            regions.update(clean.region.unique()); prods.update(clean.product_id.unique())
    cover = pd.concat(pairs).drop_duplicates()
    cover["date"] = pd.to_datetime(cover["date"])
    cov = cover.groupby("region").date.agg(["min", "max", "nunique"])
    days_without_sales = int(((cov["max"] - cov["min"]).dt.days + 1 - cov["nunique"]).sum())

    # ---------------- competitor prices (small file, one pass)
    craw = load_competitor_prices(raw_dir / "competitor_prices.csv")
    check_columns(craw, C.COMP_REQUIRED, "competitor_prices")
    c = clean_competitor(craw, markets, products)
    crules = competitor_rules(c)
    cclean, crej = split_by_rules(c, crules, craw, strict, "competitor_prices")
    cclean["date"] = cclean["date"].dt.strftime("%Y-%m-%d")
    cclean.drop(columns=["region_status", "product_known"]).to_csv(
        out_dir / "validated_competitor_prices.csv", index=False, encoding="utf-8")
    crej.to_csv(out_dir / "rejected_competitor_prices.csv", index=False, encoding="utf-8")

    report = {
        "transactions": {
            "rows_in": n_in, "rows_clean": n_clean, "rows_rejected": n_rej,
            "rejection_rate_pct": round(100 * n_rej / n_in, 3),
            "rejected_by_reason": dict(reasons), "repairs": dict(repairs),
            "warnings": {"zero_price_kept": zero_price},
            "date_range": [dmin, dmax], "regions": len(regions), "products": len(prods),
            "total_revenue_inr": round(rev_inr, 2), "total_revenue_usd": round(rev_usd, 2),
            "region_days_without_sales": days_without_sales,
        },
        "competitor_prices": {
            "rows_in": len(craw), "rows_clean": len(cclean), "rows_rejected": len(crej),
            "rejected_by_reason": {k: int(v) for k, v in crules.sum().items() if v > 0},
            "repairs": _flag_counts(cclean["data_quality_flags"]),
            "missing_price_rows_kept": int(cclean.competitor_price_inr.isna().sum()),
            "missing_stock_rate_rows_kept": int(cclean.in_stock_rate.isna().sum()),
        },
    }
    (out_dir / "ingestion_report.json").write_text(json.dumps(report, indent=2, default=str))
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", default="data/raw")
    ap.add_argument("--out-dir", default="data/processed")
    ap.add_argument("--strict", action="store_true", help="stop with an error on the first invalid row")
    ap.add_argument("--chunksize", type=int, default=C.CHUNKSIZE)
    a = ap.parse_args()
    print(json.dumps(run_day1(a.raw_dir, a.out_dir, a.strict, a.chunksize), indent=2, default=str))
