from datetime import date, datetime, timedelta
import math


def parse_date(date_str):
    """Convert a YYYY-MM-DD string into a datetime.date object."""
    try:
        return datetime.strptime(date_str.strip(), "%Y-%m-%d").date()
    except (ValueError, AttributeError):
        raise ValueError("Invalid date format. Use YYYY-MM-DD (e.g., 2026-12-03).")


def get_day_name(date_str):
    """Return the weekday name (e.g., 'Thursday') for a YYYY-MM-DD date string."""
    return parse_date(date_str).strftime("%A")


def _extract_holiday_set(holidays_df):
    """Return a set of holiday date strings for O(1) lookup."""
    if holidays_df is None or holidays_df.empty:
        return set()
    return set(holidays_df["date"].astype(str).str.strip())


def get_classes_for_date(date_str, timetable_df, holidays_df=None):
    """Return scheduled classes for a specific date, or an empty list on holidays."""
    target_date = parse_date(date_str)
    normalized_date = target_date.strftime("%Y-%m-%d")

    holiday_dates = _extract_holiday_set(holidays_df)
    if normalized_date in holiday_dates:
        return []

    if timetable_df is None or timetable_df.empty:
        return []

    day_name = target_date.strftime("%A")
    day_classes = timetable_df[
        timetable_df["day"].astype(str).str.strip().str.capitalize() == day_name
    ]

    classes = []
    for _, row in day_classes.iterrows():
        classes.append({
            "subject": str(row["subject"]).strip(),
            "weight": int(row["weight"]),
        })
    return classes


def count_remaining_classes(end_date_str, timetable_df, holidays_df=None, start_date_str=None):
    """Count remaining class periods per subject from start_date through end_date."""
    end_date = parse_date(end_date_str)

    if start_date_str is None:
        current_date = date.today() + timedelta(days=1)
    else:
        current_date = parse_date(start_date_str)

    if current_date > end_date or timetable_df is None or timetable_df.empty:
        return {}

    holiday_dates = _extract_holiday_set(holidays_df)

    # Pre-group timetable by weekday into a dictionary for fast O(1) daily lookup
    schedule_by_day = {}
    for _, row in timetable_df.iterrows():
        day = str(row["day"]).strip().capitalize()
        subject = str(row["subject"]).strip()
        weight = int(row["weight"])
        schedule_by_day.setdefault(day, []).append((subject, weight))

    remaining = {}
    while current_date <= end_date:
        date_key = current_date.strftime("%Y-%m-%d")

        if date_key not in holiday_dates:
            day_name = current_date.strftime("%A")
            for subject, weight in schedule_by_day.get(day_name, []):
                remaining[subject] = remaining.get(subject, 0) + weight

        current_date += timedelta(days=1)

    return remaining


def apply_cancellation_buffer(remaining_classes, cancel_rate=0.15):
    """Return conservative remaining counts assuming a fraction of classes get cancelled."""
    if not (0.0 <= cancel_rate < 1.0):
        raise ValueError("Cancellation rate must be between 0.0 and 1.0 (exclusive).")

    buffered = {}
    for subject, count in remaining_classes.items():
        buffered[subject] = math.floor(count * (1 - cancel_rate))
    return buffered


if __name__ == "__main__":
    import pandas as pd

    sample_timetable = pd.DataFrame([
        {"day": "Monday", "subject": "Math", "weight": 1},
        {"day": "Monday", "subject": "Physics Lab", "weight": 2},
        {"day": "Wednesday", "subject": "Math", "weight": 1},
    ])
    sample_holidays = pd.DataFrame([
        {"date": "2026-12-07", "reason": "Sample Break"},
    ])

    remaining = count_remaining_classes(
        end_date_str="2026-12-16",
        timetable_df=sample_timetable,
        holidays_df=sample_holidays,
        start_date_str="2026-12-07",
    )
    print("Classes on 2026-12-09 (Wednesday):", get_classes_for_date("2026-12-09", sample_timetable, sample_holidays))
    print("Remaining (exact schedule):", remaining)
    print("Remaining (with 15% cancellation buffer):", apply_cancellation_buffer(remaining))