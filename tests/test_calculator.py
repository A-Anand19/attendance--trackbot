import pandas as pd
import pytest

from src.calculator import (
    calculate_percentage,
    calculate_status,
    calculate_status_bruteforce,
    forecast_semester,
    summarize_by_subject,
)


def test_empty_semester_no_crash():
    """0/0 classes should return NO_DATA without a ZeroDivisionError."""
    assert calculate_percentage(0, 0) == 0.0
    result = calculate_status(0, 0)
    assert result == {
        "status": "NO_DATA",
        "percentage": 0.0,
        "safe_bunks": 0,
        "classes_needed": 0,
    }


def test_exact_boundary_75_percent():
    """Exactly 75% should be SAFE with 0 bunks allowed and 0 classes needed."""
    result = calculate_status(75, 100)
    assert result["status"] == "SAFE"
    assert result["percentage"] == 75.0
    assert result["safe_bunks"] == 0
    assert result["classes_needed"] == 0


def test_safe_bunks_above_target():
    """16/20 (80%) can skip 1 class (16/21 = 76.19%), but not 2 (16/22 = 72.73%)."""
    result = calculate_status(16, 20)
    assert result["status"] == "SAFE"
    assert result["percentage"] == 80.0
    assert result["safe_bunks"] == 1
    assert result["classes_needed"] == 0


def test_classes_needed_below_target():
    """14/20 (70%) needs 4 consecutive classes to hit 18/24 (75%)."""
    result = calculate_status(14, 20)
    assert result["status"] == "DANGER"
    assert result["percentage"] == 70.0
    assert result["safe_bunks"] == 0
    assert result["classes_needed"] == 4


def test_custom_target_percentage():
    """15/20 (75%) under an 80% requirement needs 5 classes to reach 20/25."""
    result = calculate_status(15, 20, target_pct=80.0)
    assert result["status"] == "DANGER"
    assert result["classes_needed"] == 5


@pytest.mark.parametrize("target_pct", [65.0, 75.0, 80.0])
def test_formula_matches_bruteforce_grid(target_pct):
    """Cross-check the O(1) formula against the loop simulator across all pairs."""
    for total in range(1, 31):
        for present in range(0, total + 1):
            fast = calculate_status(present, total, target_pct=target_pct)
            slow = calculate_status_bruteforce(present, total, target_pct=target_pct)
            assert fast == slow, (
                f"Mismatch at {present}/{total} (target {target_pct}%): "
                f"fast={fast}, slow={slow}"
            )


@pytest.mark.parametrize(
    "present, total, target_pct",
    [
        (-1, 10, 75.0),     # Negative present count
        (5, -10, 75.0),     # Negative total count
        (12, 10, 75.0),     # Present exceeds total
        (5.5, 10, 75.0),    # Non-integer present
        (5, 10, 0.0),       # Target at 0%
        (5, 10, 100.0),     # Target at 100%
    ],
)
def test_invalid_inputs_raise_value_error(present, total, target_pct):
    """Invalid numbers should raise ValueError instead of returning bad math."""
    with pytest.raises(ValueError):
        calculate_status(present, total, target_pct=target_pct)


def test_forecast_reachable_target():
    """30/40 with 20 remaining (final total 60) needs 15 more to hit 45/60 (75%)."""
    result = forecast_semester(30, 40, remaining_classes=20, target_pct=75.0)
    assert result["final_total"] == 60
    assert result["max_possible_pct"] == 83.33
    assert result["min_possible_pct"] == 50.0
    assert result["is_reachable"] is True
    assert result["must_attend_remaining"] == 15
    assert result["can_skip_remaining"] == 5


def test_forecast_unreachable_target():
    """20/50 with 10 remaining maxes out at 30/60 (50%), so 75% is unreachable."""
    result = forecast_semester(20, 50, remaining_classes=10, target_pct=75.0)
    assert result["final_total"] == 60
    assert result["max_possible_pct"] == 50.0
    assert result["min_possible_pct"] == 33.33
    assert result["is_reachable"] is False
    assert result["must_attend_remaining"] == 10
    assert result["can_skip_remaining"] == 0


def test_summarize_by_subject_ignores_cancelled_and_uses_weights():
    """Cancelled ('C') classes should be ignored, labs counted by weight, and sorted risk-first."""
    df = pd.DataFrame(
        [
            {"date": "2026-11-01", "subject": "Math", "status": "P", "weight": 1},
            {"date": "2026-11-02", "subject": "Math", "status": "P", "weight": 1},
            {"date": "2026-11-03", "subject": "Math", "status": "A", "weight": 1},
            {"date": "2026-11-04", "subject": "Math", "status": "C", "weight": 1},
            {"date": "2026-11-05", "subject": "Physics Lab", "status": "P", "weight": 2},
            {"date": "2026-11-06", "subject": "Physics Lab", "status": "P", "weight": 2},
        ]
    )

    summary = summarize_by_subject(df, target_pct=75.0)
    assert len(summary) == 2

    # Lowest percentage subject ('Math') must appear first
    assert summary[0]["subject"] == "Math"
    assert summary[0]["present"] == 2
    assert summary[0]["total"] == 3
    assert summary[0]["status"] == "DANGER"

    # Physics Lab has two 2-hour sessions -> 4/4 (100%)
    assert summary[1]["subject"] == "Physics Lab"
    assert summary[1]["present"] == 4
    assert summary[1]["total"] == 4
    assert summary[1]["percentage"] == 100.0
    assert summary[1]["status"] == "SAFE"