"""Checks for the Monoculture analysis (pure functions, no network)."""
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import analyse_mono as A  # noqa: E402


def test_right_normalises_case_suffix_and_separators():
    assert A.right("t01-ferry-passengers", "48,213")
    assert A.right("t06-bond-trustee", "corran trust company ltd")
    assert not A.right("h02-revenue-thousands", "12450")


def test_committee_one_consistent_wrong_model_accepts_wrong_always():
    D = {("h08-application-final", "m"): Counter({"deferred": 8})}
    r = A.committee(["m"] * 5, "h08-application-final", D)
    assert abs(r["wrong_accepted"] - 1.0) < 1e-9


def test_committee_mixed_catches_model_specific_error():
    D = {("h08-application-final", "bad"): Counter({"deferred": 8}),
         ("h08-application-final", "good"): Counter({"withdrawn": 8})}
    r = A.committee(["bad", "good", "good", "good", "good"], "h08-application-final", D)
    # the bad model leads 1 time in 5 and both its validators are always "good": always caught
    assert abs(r.get("wrong_accepted", 0)) < 1e-9
    assert abs(r["wrong_rejected"] - 0.2) < 1e-9


def test_committee_scattered_errors_are_caught_even_by_one_model():
    D = {("h07-maturity-computed", "m"): Counter({"2029-03-15": 1, "2028-12-15": 1, "2027-03-15": 1, "2025-03-15": 1})}
    r = A.committee(["m"] * 5, "h07-maturity-computed", D)
    assert r["wrong_rejected"] > r["wrong_accepted"]
