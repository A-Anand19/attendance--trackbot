import csv
import os
from datetime import date, datetime
import pandas as pd

# Project root directory path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")

ATTENDANCE_FILE = os.path.join(DATA_DIR, "attendance_log.csv")
TIMETABLE_FILE = os.path.join(DATA_DIR, "timetable.csv")
HOLIDAYS_FILE = os.path.join(DATA_DIR, "holidays.csv")

VALID_STATUSES = {"P", "A", "C"}  # Present, Absent, Cancelled
VALID_DAYS = {
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"
}


def init_storage():
    """Create data/ and outputs/ folders and initialize CSV files with headers."""
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    files_with_headers = {
        ATTENDANCE_FILE: ["date", "subject", "status", "weight"],
        TIMETABLE_FILE: ["day", "subject", "weight"],
        HOLIDAYS_FILE: ["date", "reason"],
    }

    for filepath, headers in files_with_headers.items():
        if not os.path.exists(filepath):
            with open(filepath, mode="w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(headers)


def load_attendance():
    init_storage()
    return pd.read_csv(ATTENDANCE_FILE)


def load_timetable():
    init_storage()
    return pd.read_csv(TIMETABLE_FILE)


def load_holidays():
    init_storage()
    return pd.read_csv(HOLIDAYS_FILE)


def add_attendance(date_str, subject, status, weight=1, allow_duplicate=False):
    """Validate and append a new attendance record to attendance_log.csv."""
    init_storage()

    # 1. Validate date format and block future dates
    try:
        entry_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("Invalid date format. Use YYYY-MM-DD (e.g., 2026-12-03).")

    if entry_date > date.today():
        raise ValueError("Cannot log attendance for a future date.")

    # 2. Validate subject, status, and weight
    subject = subject.strip()
    if not subject:
        raise ValueError("Subject name cannot be empty.")

    status = status.strip().upper()
    if status not in VALID_STATUSES:
        raise ValueError("Status must be 'P' (Present), 'A' (Absent), or 'C' (Cancelled).")

    if not isinstance(weight, int) or weight <= 0:
        raise ValueError("Weight must be a positive integer (e.g., 1 for lecture, 2 for lab).")

    # 3. Check for duplicate entry (same date and subject)
    df = load_attendance()
    if not allow_duplicate and not df.empty:
        already_exists = (
            (df["date"] == date_str)
            & (df["subject"].str.lower() == subject.lower())
        ).any()
        if already_exists:
            raise ValueError(f"Attendance for '{subject}' on {date_str} is already logged.")

    with open(ATTENDANCE_FILE, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([date_str, subject, status, weight])


def add_timetable_entry(day, subject, weight=1):
    """Validate and append a class slot to timetable.csv."""
    init_storage()

    day = day.strip().capitalize()
    if day not in VALID_DAYS:
        raise ValueError(f"Invalid day: '{day}'. Must be Monday through Sunday.")

    subject = subject.strip()
    if not subject:
        raise ValueError("Subject name cannot be empty.")

    if not isinstance(weight, int) or weight <= 0:
        raise ValueError("Weight must be a positive integer.")

    with open(TIMETABLE_FILE, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([day, subject, weight])


def add_holiday(date_str, reason="Holiday"):
    """Validate and append a holiday date to holidays.csv."""
    init_storage()

    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Invalid date format. Use YYYY-MM-DD.")

    df = load_holidays()
    if not df.empty and (df["date"] == date_str).any():
        raise ValueError(f"Holiday on {date_str} is already recorded.")

    with open(HOLIDAYS_FILE, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([date_str, reason.strip() or "Holiday"])


if __name__ == "__main__":
    init_storage()
    print("Storage initialized successfully. Check the 'data' folder for the 3 CSV files.")