import math
def _validate_inputs(present, total, target_pct):
    """Validate attendance numbers and target percentage."""
    if not isinstance(present, int) or not isinstance(total, int):
        raise ValueError("Present and total classes must be integers.")
    if present < 0 or total < 0:
        raise ValueError("Class counts cannot be negative.")
    if present > total:
        raise ValueError("Present classes cannot exceed total classes held.")
    if not (0 < target_pct < 100):
        raise ValueError("Target percentage must be strictly between 0 and 100.")
    
def calculate_percentage(present, total):
    """Return attendance percentage rounded to 2 decimal places."""
    if total == 0:
        return 0.0
    return round((present / total) * 100, 2)

def calculate_status(present, total, target_pct=75.0):
    """Calculate status, safe bunks, or classes needed using O(1) formulas."""
    _validate_inputs(present, total, target_pct)

    if total == 0:
        return {
            "status": "NO_DATA",
            "percentage": 0.0,
            "safe_bunks": 0,
            "classes_needed": 0,
        }

    pct = calculate_percentage(present, total)

    # Check if current attendance meets or exceeds the target
    if (100 * present) >= (target_pct * total) - 1e-9:
        safe_bunks = math.floor(
            round((100 * present - target_pct * total) / target_pct, 9)
        )
        return {
            "status": "SAFE",
            "percentage": pct,
            "safe_bunks": max(0, safe_bunks),
            "classes_needed": 0,
        }

    # Below target: calculate consecutive classes needed to recover
    classes_needed = math.ceil(
        round((target_pct * total - 100 * present) / (100 - target_pct), 9)
    )
    return {
        "status": "DANGER",
        "percentage": pct,
        "safe_bunks": 0,
        "classes_needed": classes_needed,
    }


def calculate_status_bruteforce(present, total, target_pct=75.0):
    """Simulate class-by-class in a loop to cross-check the O(1) formula."""
    _validate_inputs(present, total, target_pct)

    if total == 0:
        return {
            "status": "NO_DATA",
            "percentage": 0.0,
            "safe_bunks": 0,
            "classes_needed": 0,
        }

    pct = calculate_percentage(present, total)

    if (100 * present) >= (target_pct * total) - 1e-9:
        bunks = 0
        while (100 * present) >= (target_pct * (total + bunks + 1)) - 1e-9:
            bunks += 1
        return {
            "status": "SAFE",
            "percentage": pct,
            "safe_bunks": bunks,
            "classes_needed": 0,
        }

    needed = 0
    while (100 * (present + needed)) < (target_pct * (total + needed)) - 1e-9:
        needed += 1
    return {
        "status": "DANGER",
        "percentage": pct,
        "safe_bunks": 0,
        "classes_needed": needed,
    }


def forecast_semester(present, total, remaining_classes, target_pct=75.0):
    """Project best/worst end-of-semester outcomes given remaining classes."""
    _validate_inputs(present, total, target_pct)

    if not isinstance(remaining_classes, int) or remaining_classes < 0:
        raise ValueError("Remaining classes must be a non-negative integer.")

    final_total = total + remaining_classes
    max_possible_pct = calculate_percentage(present + remaining_classes, final_total)
    min_possible_pct = calculate_percentage(present, final_total)

    if final_total == 0:
        return {
            "final_total": 0,
            "max_possible_pct": 0.0,
            "min_possible_pct": 0.0,
            "is_reachable": True,
            "must_attend_remaining": 0,
            "can_skip_remaining": 0,
        }

    min_present_needed = math.ceil(round((target_pct / 100) * final_total, 9))
    is_reachable = (present + remaining_classes) >= min_present_needed

    if is_reachable:
        must_attend = max(0, min_present_needed - present)
        can_skip = remaining_classes - must_attend
    else:
        must_attend = remaining_classes
        can_skip = 0

    return {
        "final_total": final_total,
        "max_possible_pct": max_possible_pct,
        "min_possible_pct": min_possible_pct,
        "is_reachable": is_reachable,
        "must_attend_remaining": must_attend,
        "can_skip_remaining": can_skip,
    }

def summarize_by_subject(df, target_pct=75.0):
    """Compute subject-wise attendance stats from a Pandas DataFrame."""
    if df.empty:
        return []

    summary = []
    for subject in df["subject"].unique():
        sub_df = df[df["subject"] == subject]

        # Ignore cancelled ('C') classes when counting total held weight
        held_df = sub_df[sub_df["status"].isin(["P", "A"])]
        present_df = sub_df[sub_df["status"] == "P"]

        total = int(held_df["weight"].sum())
        present = int(present_df["weight"].sum())

        stats = calculate_status(present, total, target_pct)
        stats["subject"] = subject
        stats["present"] = present
        stats["total"] = total
        summary.append(stats)

    # Sort by percentage ascending so the riskiest subjects appear first
    summary.sort(key=lambda item: item["percentage"])
    return summary

if __name__ == "__main__":
    # Quick sanity check using generic sample data
    for sample_present, sample_total in [(18, 20), (60, 100), (75, 100)]:
        fast = calculate_status(sample_present, sample_total)
        slow = calculate_status_bruteforce(sample_present, sample_total)
        assert fast == slow, "Mismatch between O(1) formula and brute-force loop!"

    forecast = forecast_semester(60, 100, remaining_classes=20)
    print("Sample status (60/100):", calculate_status(60, 100))
    print("Sample forecast (20 left):", forecast)
    print("Formula matches brute-force check")