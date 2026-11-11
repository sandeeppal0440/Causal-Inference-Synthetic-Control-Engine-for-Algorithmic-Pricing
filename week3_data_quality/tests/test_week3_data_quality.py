import sys
from pathlib import Path

import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from common import (KEYS, OUTCOME, TREATMENT, TREATED_REGION, COVARIATES, FORBIDDEN,   # noqa: E402
                    INTERVENTION_START, INTERVENTION_END, REPORTS, load_analysis_frame)


@pytest.fixture(scope="module")
def frame():
    return load_analysis_frame()


def read_report(name):
    return pd.read_csv(REPORTS / name)


# ---------- Day 1: data gates ----------
def test_row_count(frame):
    assert len(frame) == 11660


def test_no_duplicate_keys(frame):
    assert frame.duplicated(KEYS).sum() == 0


def test_no_missing_outcome_or_treatment(frame):
    assert frame[[OUTCOME, TREATMENT, TREATED_REGION]].isna().sum().sum() == 0


def test_dates_valid_and_in_range(frame):
    dates = pd.to_datetime(frame["analysis_date"], errors="coerce")
    assert dates.notna().all()
    assert dates.min() >= pd.Timestamp("2026-01-01") and dates.max() <= pd.Timestamp("2026-08-31")


def test_prices_positive(frame):
    assert (frame["average_selling_price"] > 0).all()
    assert (frame["competitor_avg_price"] > 0).all()


def test_treatment_matches_calendar(frame):
    d = pd.to_datetime(frame["analysis_date"])
    expected = ((frame[TREATED_REGION] == 1) & (d >= INTERVENTION_START) & (d <= INTERVENTION_END)).astype(int)
    assert (frame[TREATMENT] == expected).all()


def test_no_forbidden_covariates():
    assert not set(COVARIATES) & set(FORBIDDEN)


def test_day1_gates_have_no_failures():
    assert "FAIL" not in read_report("week3_day1_gate_results.csv")["status"].tolist()


# ---------- Day 2: overlap and balance ----------
def test_balance_table_covers_all_covariates():
    bal = read_report("week3_day2_covariate_balance.csv")
    assert set(bal["covariate"]) == set(COVARIATES)


def test_sample_sizes_have_four_cells():
    assert len(read_report("week3_day2_sample_sizes.csv")) == 4


# ---------- Day 3: subgroup support ----------
def test_segment_leakage_checks_pass():
    assert "FAIL" not in read_report("week3_day3_segment_leakage_checks.csv")["status"].tolist()


def test_region_segments_flagged_no_support():
    seg = read_report("week3_day3_subgroup_support.csv")
    regions = seg[seg["segment_type"] == "region_id"]
    assert (regions["flags"] == "NO_SUPPORT").all()


# ---------- Day 4: robustness ----------
def test_full_sample_passes_sample_gates():
    qa = read_report("week3_day4_robustness_qa.csv")
    row = qa[qa["subset"] == "full_sample"].iloc[0]
    assert row["status"] != "FAIL"


# ---------- Day 5: time-aware folds ----------
def test_folds_train_before_test_with_gap():
    ft = read_report("week3_day5_fold_table.csv")
    assert (ft["gap_days"] >= 7).all()
    assert (pd.to_datetime(ft["train_end"]) < pd.to_datetime(ft["test_start"])).all()


def test_folds_have_no_key_overlap():
    assert read_report("week3_day5_fold_table.csv")["key_overlap_rows"].sum() == 0


def test_test_blocks_do_not_overlap():
    ft = read_report("week3_day5_fold_table.csv")
    starts = pd.to_datetime(ft["test_start"]).tolist()
    ends = pd.to_datetime(ft["test_end"]).tolist()
    assert all(starts[i + 1] > ends[i] for i in range(len(ft) - 1))


def test_fold_checks_have_no_failures():
    assert "FAIL" not in read_report("week3_day5_fold_checks.csv")["status"].tolist()