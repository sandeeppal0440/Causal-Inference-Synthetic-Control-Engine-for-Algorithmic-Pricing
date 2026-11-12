import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from chart_qa import check_series, compare_to_source  # noqa: E402


def clean_chart():
    dates = pd.date_range("2026-06-28", "2026-07-04")
    actual = [100.0, 110.0, 120.0, 130.0, 140.0, 150.0, 160.0]
    synth = [100.0, 111.0, 118.0, 128.0, 135.0, 140.0, 150.0]
    gap = [a - s for a, s in zip(actual, synth)]
    return pd.DataFrame({
        "date": dates.strftime("%Y-%m-%d"), "unit_id": "R01", "actual_revenue": actual,
        "synthetic_revenue": synth, "gap": gap, "cumulative_gap": pd.Series(gap).cumsum(),
        "period": ["pre", "pre", "pre", "post", "post", "post", "post"]})


def status(results, name):
    return [r["status"] for r in results if r["check"] == name][0]


def test_clean_chart_has_no_failures():
    results = check_series(clean_chart(), "test")
    assert all(r["status"] != "FAIL" for r in results)


def test_duplicate_point_detected():
    c = pd.concat([clean_chart(), clean_chart().iloc[[2]]])
    assert status(check_series(c, "t"), "duplicate_points") == "FAIL"


def test_missing_day_detected():
    c = clean_chart().drop(index=3)
    assert status(check_series(c, "t"), "missing_periods") == "FAIL"


def test_non_positive_revenue_detected():
    c = clean_chart()
    c.loc[1, "actual_revenue"] = -5
    assert status(check_series(c, "t"), "non_positive_actual_revenue") == "FAIL"


def test_wrong_gap_detected():
    c = clean_chart()
    c.loc[4, "gap"] += 7
    assert status(check_series(c, "t"), "gap_equals_actual_minus_synthetic") == "FAIL"


def test_wrong_cumulative_gap_detected():
    c = clean_chart()
    c.loc[5, "cumulative_gap"] += 50
    assert status(check_series(c, "t"), "cumulative_gap_reconciles") == "FAIL"


def test_wrong_period_label_detected():
    c = clean_chart()
    c.loc[0, "period"] = "post"
    assert status(check_series(c, "t"), "period_labels_match_dates") == "FAIL"


def test_invalid_date_detected():
    c = clean_chart()
    c.loc[2, "date"] = "not a date"
    assert status(check_series(c, "t"), "invalid_dates") == "FAIL"


def source_from(chart):
    s = chart[["date", "unit_id", "actual_revenue"]].rename(columns={"actual_revenue": "source_revenue"})
    return s.assign(date=pd.to_datetime(s["date"]))


def test_matching_values_pass():
    c = clean_chart()
    results = compare_to_source(c, source_from(c), "t")
    assert all(r["status"] == "PASS" for r in results)


def test_changed_value_detected():
    c = clean_chart()
    src = source_from(c)
    c.loc[3, "actual_revenue"] += 25
    assert status(compare_to_source(c, src, "t"), "plotted_values_match_source") == "FAIL"


def test_thousand_times_unit_error_detected():
    c = clean_chart()
    src = source_from(c)
    c["actual_revenue"] = c["actual_revenue"] * 1000
    assert status(compare_to_source(c, src, "t"), "units_match_source") == "FAIL"


def test_unknown_unit_detected():
    c = clean_chart()
    src = source_from(c)
    c["unit_id"] = "R99"
    assert status(compare_to_source(c, src, "t"), "chart_points_found_in_source") == "FAIL"