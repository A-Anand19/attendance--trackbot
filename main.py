from datetime import date

from src.calculator import (
    calculate_status,
    forecast_semester,
    summarize_by_subject,
)
from src.calendar_utils import (
    apply_cancellation_buffer,
    count_remaining_classes,
    get_classes_for_date,
    get_day_name,
)
from src.storage import (
    add_attendance,
    add_holiday,
    add_timetable_entry,
    init_storage,
    load_attendance,
    load_config,
    load_holidays,
    load_timetable,
    save_config,
)
from src.visualizer import generate_attendance_chart

DAY_ORDER = [
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"
]


def _prompt_int(message, default=None):
    """Prompt until the user enters a valid integer (or presses Enter for default)."""
    while True:
        raw = input(message).strip()
        if not raw and default is not None:
            return default
        try:
            return int(raw)
        except ValueError:
            print("  Please enter a valid whole number.")


def _display_timetable(timetable_df):
    """Print the currently saved weekly timetable grouped by weekday."""
    if timetable_df.empty:
        print("No weekly timetable saved yet.")
        return

    print("\nSaved Weekly Timetable:")
    print("-" * 55)
    for day in DAY_ORDER:
        day_rows = timetable_df[
            timetable_df["day"].astype(str).str.strip().str.capitalize() == day
        ]
        if not day_rows.empty:
            slots = [
                f"{row['subject']} (w={int(row['weight'])})"
                for _, row in day_rows.iterrows()
            ]
            print(f"  {day:<10}: {', '.join(slots)}")
    print("-" * 55)


def handle_timetable():
    """View the saved weekly timetable and optionally add new class slots."""
    print("\n--- Weekly Timetable ---")
    _display_timetable(load_timetable())

    add_more = input("\nAdd a new class slot to the timetable? (y/n): ").strip().lower()
    while add_more == "y":
        day = input("  Day of week (e.g., Monday): ").strip()
        subject = input("  Subject name: ").strip()
        weight = _prompt_int("  Class weight/hours [Enter for 1]: ", default=1)

        try:
            add_timetable_entry(day, subject, weight)
            print(f"  Saved: {day.capitalize()} -> {subject} (weight {weight})")
        except ValueError as err:
            print(f"  Error: {err}")

        add_more = input("Add another slot? (y/n): ").strip().lower()


def handle_add_holiday():
    """Add a holiday date to skip during forecasts."""
    print("\n--- Add Holiday ---")
    date_str = input("Holiday date (YYYY-MM-DD): ").strip()
    reason = input("Reason [Enter for 'Holiday']: ").strip()

    try:
        add_holiday(date_str, reason or "Holiday")
        print(f"Saved holiday on {date_str}.")
    except ValueError as err:
        print(f"Error: {err}")


def handle_log_attendance():
    """Log attendance using the saved timetable (supports multiple slots per subject)."""
    print("\n--- Log Daily Attendance ---")
    today_str = date.today().strftime("%Y-%m-%d")
    date_str = input(f"Date YYYY-MM-DD [Enter for today {today_str}]: ").strip() or today_str

    try:
        day_name = get_day_name(date_str)
    except ValueError as err:
        print(f"Error: {err}")
        return

    timetable_df = load_timetable()
    holidays_df = load_holidays()
    scheduled = get_classes_for_date(date_str, timetable_df, holidays_df)

    print(f"\nDate: {date_str} ({day_name})")

    if scheduled:
        daily_slot_counts = {}
        for cls in scheduled:
            key = cls["subject"].lower()
            daily_slot_counts[key] = daily_slot_counts.get(key, 0) + 1

        seen_counts = {}
        print("Enter P (Present), A (Absent), C (Cancelled), or S (Skip for now):")
        for idx, cls in enumerate(scheduled, start=1):
            subject = cls["subject"]
            weight = cls["weight"]
            key = subject.lower()
            max_slots = daily_slot_counts[key]
            seen_counts[key] = seen_counts.get(key, 0) + 1

            slot_tag = f" [Slot {seen_counts[key]}/{max_slots}]" if max_slots > 1 else ""
            status = input(
                f"  {idx}. {subject}{slot_tag} (weight {weight}) [P/A/C/S]: "
            ).strip().upper()

            if status == "S" or not status:
                print("     Skipped.")
                continue

            try:
                add_attendance(
                    date_str, subject, status, weight, max_same_day=max_slots
                )
                print(f"     Logged {subject}{slot_tag} -> {status}")
            except ValueError as err:
                print(f"     Error: {err}")
    else:
        print("No scheduled classes found for this date (holiday or empty timetable).")

    extra = input("\nLog an extra/unscheduled class for this date? (y/n): ").strip().lower()
    while extra == "y":
        subject = input("  Subject name: ").strip()
        weight = _prompt_int("  Weight/hours [Enter for 1]: ", default=1)
        status = input("  Status [P/A/C]: ").strip().upper()
        try:
            add_attendance(date_str, subject, status, weight, allow_duplicate=True)
            print(f"  Logged extra class: {subject} -> {status}")
        except ValueError as err:
            print(f"  Error: {err}")
        extra = input("Add another extra class? (y/n): ").strip().lower()


def handle_view_report():
    """Display subject-wise attendance stats directly from attendance_log.csv."""
    config = load_config()
    target_pct = config["target_pct"]

    print(f"\n--- Subject-Wise Attendance Report (Target: {target_pct:.0f}%) ---")
    df = load_attendance()
    if df.empty:
        print("No attendance records yet. Log some classes first (Option 2).")
        return

    summary = summarize_by_subject(df, target_pct=target_pct)

    print(f"\n{'Subject':<24} {'Ratio':<10} {'Percent':<10} {'Status':<8} Action")
    print("-" * 78)

    for item in summary:
        ratio = f"{item['present']}/{item['total']}"
        pct_str = f"{item['percentage']:.2f}%"

        if item["status"] == "SAFE":
            action = f"Can safely bunk {item['safe_bunks']} class(es)"
        elif item["status"] == "DANGER":
            action = f"Attend next {item['classes_needed']} class(es) in a row"
        else:
            action = "No held classes recorded yet"

        print(f"{item['subject']:<24} {ratio:<10} {pct_str:<10} {item['status']:<8} {action}")


def handle_forecast():
    """Forecast end-of-semester outcomes directly from saved CSVs and config."""
    config = load_config()
    target_pct = config["target_pct"]
    end_date_str = config["semester_end_date"]

    print("\n--- End-of-Semester Forecast ---")
    df = load_attendance()
    timetable_df = load_timetable()
    holidays_df = load_holidays()

    if timetable_df.empty:
        print("Your timetable is empty. Add your weekly timetable first (Option 1).")
        return

    # Ask for semester end date only once, then save it permanently in config.json
    if not end_date_str:
        end_date_str = input("Set last day of classes (YYYY-MM-DD, saved for future use): ").strip()
        try:
            save_config(semester_end_date=end_date_str)
        except ValueError as err:
            print(f"Error: {err}")
            return

    try:
        remaining_exact = count_remaining_classes(end_date_str, timetable_df, holidays_df)
    except ValueError as err:
        print(f"Error: {err}")
        return

    if not remaining_exact:
        print(
            f"No remaining classes found before {end_date_str}. "
            "Update your semester end date in Option 7 (Settings) if needed."
        )
        return

    remaining_buffered = apply_cancellation_buffer(remaining_exact, cancel_rate=0.15)
    summary_map = {
        item["subject"]: item for item in summarize_by_subject(df, target_pct=target_pct)
    }

    all_subjects = sorted(set(summary_map.keys()) | set(remaining_exact.keys()))

    print(f"Forecast through {end_date_str} (Target: {target_pct:.0f}%):")
    print("-" * 78)

    for subject in all_subjects:
        present = summary_map.get(subject, {}).get("present", 0)
        total = summary_map.get(subject, {}).get("total", 0)
        rem_exact = remaining_exact.get(subject, 0)
        rem_buf = remaining_buffered.get(subject, 0)

        fc_exact = forecast_semester(present, total, rem_exact, target_pct=target_pct)
        fc_buf = forecast_semester(present, total, rem_buf, target_pct=target_pct)

        print(f"\n{subject} (Now: {present}/{total} | Est. Remaining: {rem_buf}-{rem_exact} periods)")
        if fc_exact["is_reachable"]:
            print(
                f"  Exact schedule : Must attend {fc_exact['must_attend_remaining']}/{rem_exact} "
                f"(Can skip {fc_exact['can_skip_remaining']}) | Max possible: {fc_exact['max_possible_pct']}%"
            )
        else:
            print(
                f"  Exact schedule : Target {target_pct:.0f}% UNREACHABLE | "
                f"Best possible finish: {fc_exact['max_possible_pct']}%"
            )

        if not fc_buf["is_reachable"] and fc_exact["is_reachable"]:
            print(
                f"  15% cancel risk: Becomes unreachable if ~15% classes cancel "
                f"(Max: {fc_buf['max_possible_pct']}%)"
            )


def handle_generate_chart():
    """Generate and save the Matplotlib risk bar chart using saved config."""
    config = load_config()
    target_pct = config["target_pct"]

    print(f"\n--- Generate Attendance Risk Chart (Target: {target_pct:.0f}%) ---")
    df = load_attendance()
    if df.empty:
        print("No attendance records yet. Log some classes first (Option 2).")
        return

    summary = summarize_by_subject(df, target_pct=target_pct)

    try:
        output_path = generate_attendance_chart(summary, target_pct=target_pct, show=False)
        print(f"Chart saved successfully at: {output_path}")
    except ValueError as err:
        print(f"Error: {err}")


def handle_settings():
    """View and update saved Target % and Semester End Date."""
    config = load_config()
    print("\n--- Settings (Saved in data/config.json) ---")
    print(f"Current Target Percentage : {config['target_pct']:.1f}%")
    print(f"Current Semester End Date : {config['semester_end_date'] or 'Not set'}")

    new_target = input("\nNew Target % [Enter to keep current]: ").strip()
    new_end_date = input("New Semester End Date YYYY-MM-DD [Enter to keep current]: ").strip()

    try:
        updated = save_config(
            target_pct=new_target if new_target else None,
            semester_end_date=new_end_date if new_end_date else None,
        )
        print(
            f"Settings saved -> Target: {updated['target_pct']:.1f}% | "
            f"End Date: {updated['semester_end_date'] or 'Not set'}"
        )
    except ValueError as err:
        print(f"Error: {err}")


def handle_quick_calculator():
    """Standalone manual calculator (does not read or write CSV files)."""
    config = load_config()
    target_pct = config["target_pct"]

    print(f"\n--- Quick Manual Calculator (Standalone / No CSV | Target: {target_pct:.0f}%) ---")
    present = _prompt_int("Periods attended so far: ")
    total = _prompt_int("Total periods held so far: ")
    remaining = _prompt_int("Estimated remaining periods [Enter for 0]: ", default=0)

    try:
        status = calculate_status(present, total, target_pct=target_pct)
        print(f"\nCurrent Attendance: {status['percentage']:.2f}% ({present}/{total}) -> {status['status']}")

        if status["status"] == "SAFE":
            print(f"Safe to bunk right now: {status['safe_bunks']} period(s)")
        elif status["status"] == "DANGER":
            print(f"Consecutive periods needed to reach {target_pct:.0f}%: {status['classes_needed']}")

        if remaining > 0:
            fc = forecast_semester(present, total, remaining, target_pct=target_pct)
            print(f"\nWith {remaining} remaining periods (Final total: {fc['final_total']}):")
            if fc["is_reachable"]:
                print(
                    f"  Must attend: {fc['must_attend_remaining']} | "
                    f"Can skip: {fc['can_skip_remaining']} | "
                    f"Best possible: {fc['max_possible_pct']}%"
                )
            else:
                print(
                    f"  Target {target_pct:.0f}% is mathematically unreachable. "
                    f"Best possible finish: {fc['max_possible_pct']}%"
                )
    except ValueError as err:
        print(f"Error: {err}")


def main():
    """Run the interactive CLI menu loop."""
    init_storage()

    menu_actions = {
        "1": handle_timetable,
        "2": handle_log_attendance,
        "3": handle_add_holiday,
        "4": handle_view_report,
        "5": handle_forecast,
        "6": handle_generate_chart,
        "7": handle_settings,
        "8": handle_quick_calculator,
    }

    while True:
        config = load_config()
        end_label = config["semester_end_date"] or "Not set"
        print("\n==============================================")
        print("           ATTENDANCE TRACKBOT (CLI)          ")
        print(f"   Target: {config['target_pct']:.0f}% | Semester End: {end_label}")
        print("==============================================")
        print("1. View / Add Weekly Timetable")
        print("2. Log Daily Attendance")
        print("3. Add Holiday")
        print("4. View Subject-Wise Report")
        print("5. End-of-Semester Forecast")
        print("6. Generate Attendance Risk Chart")
        print("7. Settings (Target % & End Date)")
        print("8. Quick Manual Calculator")
        print("9. Exit")

        choice = input("\nSelect an option (1-9): ").strip()

        if choice == "9":
            print("Goodbye!")
            break

        action = menu_actions.get(choice)
        if action:
            action()
        else:
            print("Invalid choice. Please enter a number from 1 to 9.")


if __name__ == "__main__":
    main()