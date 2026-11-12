"""Week 4 Day 2: validation rules for what-if pricing scenarios.

A scenario is a dict: {"product_id", "region_id", "date", "own_price"}.
Result statuses: OK, WARN, UNSUPPORTED (blocks a causal estimate), ERROR (invalid input).
A user-entered price is a scenario input, not a validated causal forecast.
"""
import math
import pandas as pd
from qa_common import (DATA_START, DATA_END, REPORTS, load_analysis_frame, row)

ORDER = {"OK": 0, "WARN": 1, "UNSUPPORTED": 2, "ERROR": 3}


def build_reference(df):
    """Everything the validator needs to know about the observed data."""
    ratio = (df["average_selling_price"] / df["competitor_avg_price"]).dropna()
    bench = df.dropna(subset=["competitor_avg_price"])
    return {
        "products": set(df["product_id"]),
        "regions": set(df["region_id"]),
        "date_min": pd.Timestamp(DATA_START),
        "date_max": pd.Timestamp(DATA_END),
        "price_bounds": {p: (g.min(), g.max()) for p, g in df.groupby("product_id")["average_selling_price"]},
        "benchmarks": {(str(d), r, p): v for d, r, p, v in
                       zip(bench["analysis_date"], bench["region_id"], bench["product_id"], bench["competitor_avg_price"])},
        "ratio_bounds": (float(ratio.quantile(0.01)), float(ratio.quantile(0.99))),
        # regions with no treated observations are unsupported for a causal estimate
        "low_income_regions": set(df.loc[df["region_income_index"] < 1.0, "region_id"]),
    }


def validate_scenario(s, ref):
    msgs = []

    def add(level, text):
        msgs.append((level, text))

    product, region = s.get("product_id"), s.get("region_id")
    if product not in ref["products"]:
        add("ERROR", f"Unknown product '{product}'")
    if region not in ref["regions"]:
        add("ERROR", f"Unknown region '{region}'")

    date = pd.to_datetime(s.get("date"), errors="coerce")
    if pd.isna(date):
        add("ERROR", "Date is missing or not a valid date")
    elif not (ref["date_min"] <= date <= ref["date_max"]):
        add("ERROR", f"Date outside {DATA_START} to {DATA_END}")

    try:
        price = float(s.get("own_price"))
    except (TypeError, ValueError):
        price = float("nan")
    if math.isnan(price) or math.isinf(price):
        add("ERROR", "Price is missing or not a number")
    elif price <= 0:
        add("ERROR", "Price must be above zero")

    if any(level == "ERROR" for level, _ in msgs):
        return _result(msgs, None)

    lo, hi = ref["price_bounds"][product]
    if price < lo or price > hi:
        add("UNSUPPORTED", f"Price {price:.2f} is outside the observed range {lo:.2f} to {hi:.2f}; "
                           "no causal estimate for extrapolated prices")

    bench = ref["benchmarks"].get((date.strftime("%Y-%m-%d"), region, product))
    ratio = None
    if bench is None or (isinstance(bench, float) and math.isnan(bench)):
        add("WARN", "No competitor benchmark for this product, region and date; price gap and index unavailable")
    else:
        ratio = price / bench
        rlo, rhi = ref["ratio_bounds"]
        if ratio < rlo or ratio > rhi:
            add("WARN", f"Price is {ratio:.2f}x the competitor benchmark, outside the usual {rlo:.2f} to {rhi:.2f}")

    if region in ref["low_income_regions"]:
        add("UNSUPPORTED", f"{region} is a low-income region with no treated observations; effect not supported")
    return _result(msgs, ratio)


def _result(msgs, ratio):
    status = max((lvl for lvl, _ in msgs), key=ORDER.get, default="OK")
    return {"status": status, "causal_estimate_allowed": status in ("OK", "WARN"),
            "price_ratio": None if ratio is None else round(ratio, 3),
            "messages": " | ".join(t for _, t in msgs) or "valid scenario input"}


if __name__ == "__main__":
    ref = build_reference(load_analysis_frame())
    cases = [
        ("valid scenario", {"product_id": "P001", "region_id": "R01", "date": "2026-07-15", "own_price": 33.0}),
        ("negative price", {"product_id": "P001", "region_id": "R01", "date": "2026-07-15", "own_price": -5}),
        ("zero price", {"product_id": "P001", "region_id": "R01", "date": "2026-07-15", "own_price": 0}),
        ("text price", {"product_id": "P001", "region_id": "R01", "date": "2026-07-15", "own_price": "abc"}),
        ("missing price", {"product_id": "P001", "region_id": "R01", "date": "2026-07-15", "own_price": None}),
        ("unknown product", {"product_id": "P999", "region_id": "R01", "date": "2026-07-15", "own_price": 33.0}),
        ("unknown region", {"product_id": "P001", "region_id": "R99", "date": "2026-07-15", "own_price": 33.0}),
        ("date out of range", {"product_id": "P001", "region_id": "R01", "date": "2027-01-01", "own_price": 33.0}),
        ("price above observed range", {"product_id": "P001", "region_id": "R01", "date": "2026-07-15", "own_price": 60.0}),
        ("price below observed range", {"product_id": "P001", "region_id": "R01", "date": "2026-07-15", "own_price": 10.0}),
        ("low-income region", {"product_id": "P001", "region_id": "R07", "date": "2026-07-15", "own_price": 33.0}),
    ]
    out = []
    for name, s in cases:
        r = validate_scenario(s, ref)
        out.append({"case": name, **r})
    out = pd.DataFrame(out)
    out.to_csv(REPORTS / "week4_day2_scenario_validation_cases.csv", index=False)
    print(out[["case", "status", "causal_estimate_allowed", "messages"]].to_string(index=False))