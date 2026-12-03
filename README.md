# Attendance Trackbot

A modular Python CLI tool that tracks subject-wise college attendance against a customizable cutoff (default **75%**), forecasts end-of-semester outcomes with a cancellation buffer, and generates visual risk charts.

Built with pure Python, `pandas`, `matplotlib`, and `datetime`, with every core formula verified by automated `pytest` tests.

## Features

- **Timetable-Driven Daily Logging:** Set up your weekly timetable once; the CLI detects the weekday automatically, skips holidays, and prompts `[P / A / C]` for that day's classes.
- **Real-World Edge Cases:** Ignores cancelled (`C`) lectures, supports weighted sessions (e.g., `weight=2` for 2-hour labs), blocks future dates and duplicate entries, and allows unscheduled extra classes.
- **O(1) Attendance Math:** Instantly computes how many classes you can safely bunk when above target, or the exact consecutive streak needed to recover when below target.
- **End-of-Semester Reality Check:** Counts remaining scheduled periods through your last day of classes, applies a conservative 15% cancellation buffer, and calculates your best-case finish if the target is mathematically unreachable.
- **Visual Risk Charts:** Exports a high-contrast dark-mode horizontal bar chart (`outputs/attendance_chart.png`) with a vertical target cutoff line and exact `present/total` ratios.
- **Quick Manual Calculator:** Run instant what-if calculations without setting up a timetable or saving to CSV.
- **Verified Math Engine:** Includes 17 automated `pytest` tests—including a 1,485-case grid cross-check comparing the O(1) formulas against a brute-force simulator.

## Project Structure

```text
attendance-trackbot/
├── data/                    # Auto-generated CSVs (timetable, attendance_log, holidays)
├── outputs/                 # Exported Matplotlib risk charts
├── src/
│   ├── __init__.py
│   ├── storage.py           # CSV initialization, Pandas loading, input validation
│   ├── calculator.py        # O(1) attendance math, brute-force checker, forecasting
│   ├── calendar_utils.py    # Weekday lookup, holiday skipping, remaining class counter
│   └── visualizer.py        # Matplotlib horizontal bar chart generator
├── tests/
│   └── test_calculator.py   # Automated pytest suite
├── main.py                  # Interactive terminal menu
├── LICENSE
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.9+
- `pandas`, `matplotlib`, and `pytest`

### Installation

```bash
git clone [https://github.com/A-Anand19/attendance-trackbot.git](https://github.com/A-Anand19/attendance-trackbot.git)
cd attendance-trackbot
pip install pandas matplotlib pytest
```

### Run the App

```bash
python main.py
```

### Run Automated Tests

```bash
python -m pytest -v
```

## Sample Risk Chart

Once you log attendance and select **Option 6 (Generate Attendance Risk Chart)**, the chart is saved to `outputs/attendance_chart.png`:

![Attendance Risk Chart](outputs/attendance_chart.png)

## Author

Built by [Aditya Anand](https://github.com/A-Anand19)
