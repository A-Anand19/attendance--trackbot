import csv
import json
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
CONFIG_FILE = os.path.join(DATA_DIR, "config.json")

DEFAULT_CONFIG = {
    "target_pct": 75.0,
    "semester_end_date": "",
}

VALID_STATUSES = {"P", "A", "C"}  # Present, Absent, Cancelled
VALID_DAYS = {
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"
}


def init_storage():
    """Create data/ and outputs/ folders, CSV files with headers, and config.json."""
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

    if not os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, mode="w", encoding="utf-8") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2)


def load_config():
    """Load saved settings (target_pct, semester_end_date) from config.json."""
    init_storage()
    try:
        with open(CONFIG_FILE, mode="r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        data = {}

    config = DEFAULT_CONFIG.copy()
    config.update(data)
    return config


def save_config(target_pct=None, semester_end_date=None):
    """Validate and save user settings to config.json."""
    config = load_config()

    if target_pct is not None:
        try:
            pct_val = float(target_pct)
        except (TypeError, ValueError):
            raise ValueError("Target percentage must be a valid number.")
        if not (0 < pct_val < 100):
            raise ValueError("Target percentage must be strictly between 0 and 100.")
        config["target_pct"] = pct_val

    if semester_end_date is not None:
        end_str = str(semester_end_date).strip()
        if end_str:
            try:
                datetime.strptime(end_str, "%Y-%m-%d")
            except ValueError:
                raise ValueError("Semester end date must use YYYY-MM-DD format.")
        config["semester_end_date"] = end_str

    with open(CONFIG_FILE, mode="w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)

    return config


def load_attendance():
    init_storage()
    return pd.read_csv(ATTENDANCE_FILE)


def load_timetable():
    init_storage()
    return pd.read_csv(TIMETABLE_FILE)


def load_holidays():
    init_storage()
    return pd.read_csv(HOLIDAYS_FILE)


def add_attendance(
    date_str, subject, status, weight=1, allow_duplicate=False, max_same_day=1
):
    """Validate and append a new attendance record to attendance_log.csv."""
    init_storage()

    # 1. Validate date format and block future dates
    try:
        entry_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("Invalid date format. Use YYYY-MM-DD (e.g., 2026-12-03).")

    if entry_date > date.today():
        raise ValueError("Cannot log attendance for a future date.")

    # 2. Validate subject, status, weight, and max_same_day
    subject = subject.strip()
    if not subject:
        raise ValueError("Subject name cannot be empty.")

    status = status.strip().upper()
    if status not in VALID_STATUSES:
        raise ValueError("Status must be 'P' (Present), 'A' (Absent), or 'C' (Cancelled).")

    if not isinstance(weight, int) or weight <= 0:
        raise ValueError("Weight must be a positive integer (e.g., 1 for lecture, 2 for lab).")

    if not isinstance(max_same_day, int) or max_same_day <= 0:
        raise ValueError("max_same_day must be a positive integer.")

    # 3. Slot-aware duplicate check (allows multiple slots scheduled on the same day)
    df = load_attendance()
    if not allow_duplicate and not df.empty:
        existing_count = int(
            (
                (df["date"].astype(str) == date_str)
                & (df["subject"].astype(str).str.lower() == subject.lower())
            ).sum()
        )
        if existing_count >= max_same_day:
            raise ValueError(
                f"Attendance for '{subject}' on {date_str} is already logged "
                f"({existing_count}/{max_same_day} slot(s))."
            )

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
    if not df.empty and (df["date"].astype(str) == date_str).any():
        raise ValueError(f"Holiday on {date_str} is already recorded.")

    with open(HOLIDAYS_FILE, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([date_str, reason.strip() or "Holiday"])


if __name__ == "__main__":
    init_storage()
    print("Storage and config initialized successfully.")
    