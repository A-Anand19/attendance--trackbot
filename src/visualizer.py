import os
import matplotlib.pyplot as plt

# Default output location inside the project's outputs/ folder
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_OUTPUT_PATH = os.path.join(BASE_DIR, "outputs", "attendance_chart.png")

# Theme palette
BG_COLOR = "#CFCFCF"
TEXT_COLOR = "#000000"
GRID_COLOR = "#2FC8DA60"
SAFE_COLOR = "#1CA4C6FF"
DANGER_COLOR = "#B00625DA"
NO_DATA_COLOR = "#64748B"
TARGET_LINE_COLOR = "#F59E0B"


def generate_attendance_chart(
    summary,
    target_pct=75.0,
    output_path=DEFAULT_OUTPUT_PATH,
    show=False,
):
    """Generate and save a horizontal attendance risk bar chart as a PNG."""
    if not summary:
        raise ValueError("No attendance data available to plot.")

    subjects = [item["subject"] for item in summary]
    percentages = [item["percentage"] for item in summary]

    colors = []
    for item in summary:
        if item["status"] == "SAFE":
            colors.append(SAFE_COLOR)
        elif item["status"] == "DANGER":
            colors.append(DANGER_COLOR)
        else:
            colors.append(NO_DATA_COLOR)

    # Scale figure height dynamically with the number of subjects
    fig_height = max(4.2, len(subjects) * 0.85 + 1.5)
    fig, ax = plt.subplots(figsize=(10, fig_height))

    fig.patch.set_facecolor(BG_COLOR)
    ax.set_facecolor(BG_COLOR)

    bars = ax.barh(subjects, percentages, color=colors, height=0.55, edgecolor="none")

    # Put the lowest-percentage (highest-risk) subject at the very top
    ax.invert_yaxis()

    # Draw vertical target threshold line
    ax.axvline(
        target_pct,
        color=TARGET_LINE_COLOR,
        linestyle="--",
        linewidth=1.8,
        label=f"Target Cutoff ({target_pct:.0f}%)",
    )

    # Print exact percentage and ratio next to each bar
    for bar, item in zip(bars, summary):
        pct = item["percentage"]
        label_text = f"{pct:.1f}% ({item['present']}/{item['total']})"
        ax.text(
            pct + 1.5,
            bar.get_y() + bar.get_height() / 2,
            label_text,
            va="center",
            ha="left",
            color=TEXT_COLOR,
            fontsize=10,
            fontweight="bold",
        )

    # Axes styling and limits (extra room on the right for text labels)
    ax.set_xlim(0, 122)
    ax.set_xlabel("Attendance Percentage (%)", color=TEXT_COLOR, fontsize=11, labelpad=10)
    ax.set_title(
        "Subject-Wise Attendance Risk Report",
        color=TEXT_COLOR,
        fontsize=14,
        fontweight="bold",
        pad=16,
    )

    ax.tick_params(axis="both", colors=TEXT_COLOR, labelsize=10)
    ax.grid(axis="x", color=GRID_COLOR, linestyle=":", linewidth=1.0)
    ax.set_axisbelow(True)

    # Remove top and right borders for a cleaner look
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(GRID_COLOR)
    ax.spines["bottom"].set_color(GRID_COLOR)

    legend = ax.legend(loc="lower right", facecolor=BG_COLOR, edgecolor=GRID_COLOR)
    for text in legend.get_texts():
        text.set_color(TEXT_COLOR)

    plt.tight_layout()

    # Ensure output directory exists and save the chart
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    plt.savefig(output_path, dpi=150, facecolor=fig.get_facecolor())

    if show:
        plt.show()

    plt.close(fig)
    return output_path


if __name__ == "__main__":
    sample_summary = [
        {"subject": "Electromagnetism", "percentage": 62.5, "present": 15, "total": 24, "status": "DANGER"},
        {"subject": "Digital Design", "percentage": 72.0, "present": 18, "total": 25, "status": "DANGER"},
        {"subject": "Calculus", "percentage": 78.6, "present": 22, "total": 28, "status": "SAFE"},
        {"subject": "Computational Thinking and Programming", "percentage": 91.7, "present": 22, "total": 24, "status": "SAFE"},
    ]

    saved_file = generate_attendance_chart(sample_summary)
    print(f"Sample chart saved to: {saved_file}") 
    