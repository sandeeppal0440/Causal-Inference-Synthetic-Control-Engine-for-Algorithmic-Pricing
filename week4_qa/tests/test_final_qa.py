import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from final_qa import decide, scenario_consistency, untraceable_numbers, EXPECTED_SCENARIOS  # noqa: E402
from qa_common import REPORTS                                                                # noqa: E402


def test_decision_rules():
    assert decide(["PASS", "WARN"]) == "APPROVED WITH CAVEATS"
    assert decide(["PASS", "PENDING", "WARN"]).startswith("CONDITIONAL")
    assert decide(["PASS", "FAIL", "PENDING"]) == "NOT APPROVED"
    assert decide(["PASS", "INFO"]) == "APPROVED"


def test_untraceable_number_found():
    text = "We analysed 11,660 rows and found 5,000 treated days."
    assert untraceable_numbers(text, [11660]) == ["5,000"]


def test_traceable_numbers_pass():
    assert untraceable_numbers("11,660 rows in 2026 across 744 treated rows", [11660, 744]) == []


def test_scenario_consistency_detects_wrong_status():
    cases = pd.DataFrame({"case": list(EXPECTED_SCENARIOS), "status": list(EXPECTED_SCENARIOS.values())})
    assert all(r["status"] == "PASS" for r in scenario_consistency(cases))
    cases.loc[0, "status"] = "ERROR"
    assert any(r["status"] == "FAIL" for r in scenario_consistency(cases))


def test_final_reports_exist():
    for name in ["week4_day5_final_qa_signoff.md", "week4_day5_final_issue_log.csv",
                 "week4_day5_approved_figures.csv", "week4_day5_qa_summary.csv"]:
        assert (REPORTS / name).exists()


def test_no_failures_in_final_log():
    log = pd.read_csv(REPORTS / "week4_day5_final_issue_log.csv")
    assert "FAIL" not in log["status"].tolist()


def test_every_issue_has_owner_and_action():
    log = pd.read_csv(REPORTS / "week4_day5_final_issue_log.csv")
    assert log["owner"].notna().all() and log["recommended_action"].notna().all()