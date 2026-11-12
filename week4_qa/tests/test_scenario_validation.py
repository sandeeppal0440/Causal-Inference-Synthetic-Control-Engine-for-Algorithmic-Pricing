import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from qa_common import load_analysis_frame                       # noqa: E402
from scenario_validation import build_reference, validate_scenario  # noqa: E402


@pytest.fixture(scope="module")
def ref():
    return build_reference(load_analysis_frame())


def scenario(**kw):
    base = {"product_id": "P001", "region_id": "R01", "date": "2026-07-15", "own_price": 33.0}
    base.update(kw)
    return base


def test_valid_scenario_is_ok(ref):
    r = validate_scenario(scenario(), ref)
    assert r["status"] == "OK" and r["causal_estimate_allowed"]


@pytest.mark.parametrize("price", [-5, 0, "abc", None, float("nan"), float("inf")])
def test_invalid_prices_are_errors(ref, price):
    r = validate_scenario(scenario(own_price=price), ref)
    assert r["status"] == "ERROR" and not r["causal_estimate_allowed"]


def test_unknown_product_is_error(ref):
    assert validate_scenario(scenario(product_id="P999"), ref)["status"] == "ERROR"


def test_unknown_region_is_error(ref):
    assert validate_scenario(scenario(region_id="R99"), ref)["status"] == "ERROR"


@pytest.mark.parametrize("date", ["2025-12-31", "2026-09-01", "not a date", None])
def test_bad_dates_are_errors(ref, date):
    assert validate_scenario(scenario(date=date), ref)["status"] == "ERROR"


@pytest.mark.parametrize("price", [10.0, 60.0])
def test_price_outside_observed_range_is_unsupported(ref, price):
    r = validate_scenario(scenario(own_price=price), ref)
    assert r["status"] == "UNSUPPORTED" and not r["causal_estimate_allowed"]


def test_low_income_region_is_unsupported(ref):
    r = validate_scenario(scenario(region_id="R07"), ref)
    assert r["status"] == "UNSUPPORTED"


def test_missing_benchmark_is_warning(ref):
    no_bench = dict(ref)
    no_bench["benchmarks"] = {}
    r = validate_scenario(scenario(), no_bench)
    assert r["status"] == "WARN" and r["causal_estimate_allowed"]
    assert "benchmark" in r["messages"].lower()


def test_unusual_price_position_is_warning(ref):
    tight = dict(ref)
    tight["ratio_bounds"] = (0.99, 1.00)
    r = validate_scenario(scenario(own_price=30.0), tight)
    assert r["status"] == "WARN"


def test_errors_take_priority_over_unsupported(ref):
    r = validate_scenario(scenario(region_id="R07", own_price=-1), ref)
    assert r["status"] == "ERROR"