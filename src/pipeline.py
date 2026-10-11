"""
Day 1 pipeline:  raw CSV -> validate -> enrich -> save.
Run from the repo root:   python -m src.pipeline
"""
import argparse, json
from pathlib import Path
import pandas as pd
from src.data import (load_transactions, add_region_and_dates, load_competitor_prices,
                      validate_transactions, validate_competitor_prices)


def run_day1(raw_dir="data/raw", out_dir="data/processed", strict=False):
    raw, out = Path(raw_dir), Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    markets = pd.read_csv(raw / "market_attributes.csv").market_id

    tx, tx_rej, tx_rep = validate_transactions(load_transactions(raw / "transactions.csv"),
                                               known_markets=markets, strict=strict)
    tx = add_region_and_dates(tx, raw / "market_attributes.csv")
    cp, cp_rej, cp_rep = validate_competitor_prices(load_competitor_prices(raw / "competitor_prices.csv"),
                                                    known_markets=markets, strict=strict)

    tx.to_csv(out / "validated_transactions.csv", index=False)
    cp.to_csv(out / "validated_competitor_prices.csv", index=False)
    tx_rej.to_csv(out / "rejected_transactions.csv", index=False)
    cp_rej.to_csv(out / "rejected_competitor_prices.csv", index=False)
    report = {"transactions": tx_rep, "competitor_prices": cp_rep}
    (out / "validation_report.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", default="data/raw")
    ap.add_argument("--out-dir", default="data/processed")
    ap.add_argument("--strict", action="store_true", help="stop with an error on the first invalid row")
    a = ap.parse_args()
    print(json.dumps(run_day1(a.raw_dir, a.out_dir, a.strict), indent=2))
