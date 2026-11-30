"""RFI log analysis for the Canyon View Medical Office Building (synthetic data).

What this script does:
  1. Reads rfi_log.csv (it never changes that file).
  2. Works out the "as of" date = the latest date_submitted or date_answered in the file.
  3. Average calendar days to answer, by discipline and by assigned_to (Void RFIs left out).
  4. Open RFIs that are past due as of that date.
  5. RFIs submitted per month.
  6. Saves tables (CSV) and a bar chart to outputs/, and writes REPORT.md.

Run it with:  python rfi_analysis.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw charts to files only (no pop-up window needed)
import matplotlib.pyplot as plt
import pandas as pd

# ---------------------------------------------------------------- settings
HERE = Path(__file__).resolve().parent  # the folder this script lives in
CSV_PATH = HERE / "rfi_log.csv"
OUT_DIR = HERE / "outputs"
OUT_DIR.mkdir(exist_ok=True)  # create outputs/ if it does not exist yet

# ---------------------------------------------------------------- 1. load
# parse_dates turns the text dates into real dates so we can subtract them.
df = pd.read_csv(
    CSV_PATH,
    parse_dates=["date_submitted", "date_required", "date_answered"],
)

# ---------------------------------------------------------------- 2. as-of date
# Latest date anywhere in date_submitted or date_answered. Using the data itself
# (not today's date) means a future export automatically gets its own as-of date.
as_of = max(df["date_submitted"].max(), df["date_answered"].max())

# ---------------------------------------------------------------- 3. days to answer
# Calendar days = answered date minus submitted date (weekends count).
# Void RFIs were withdrawn or duplicates, so they are excluded.
# Open RFIs have no answer date yet, so they drop out here too.
answered = df[(df["status"] != "Void") & df["date_answered"].notna()].copy()
answered["days_to_answer"] = (answered["date_answered"] - answered["date_submitted"]).dt.days


def summarize(group_col):
    """Count and average days to answer for each value of group_col."""
    table = (
        answered.groupby(group_col)["days_to_answer"]
        .agg(rfis_answered="count", avg_days_to_answer="mean")
        .round(1)
        .sort_values("avg_days_to_answer", ascending=False)
        .reset_index()
    )
    return table


by_discipline = summarize("discipline")
by_assigned = summarize("assigned_to")
by_discipline.to_csv(OUT_DIR / "avg_days_by_discipline.csv", index=False)
by_assigned.to_csv(OUT_DIR / "avg_days_by_assigned_to.csv", index=False)

# ---------------------------------------------------------------- 4. past-due open RFIs
# Past due = still Open AND the due date is before the as-of date.
# (Due exactly on the as-of date is not yet late.)
past_due = df[(df["status"] == "Open") & (df["date_required"] < as_of)].copy()
past_due["days_past_due"] = (as_of - past_due["date_required"]).dt.days
past_due = past_due.sort_values("days_past_due", ascending=False)
past_due_cols = [
    "rfi_id", "subject", "discipline", "assigned_to", "priority",
    "date_submitted", "date_required", "days_past_due",
]
past_due[past_due_cols].to_csv(OUT_DIR / "past_due_open_rfis.csv", index=False)
n_open = int((df["status"] == "Open").sum())

# ---------------------------------------------------------------- 5. RFIs per month
# to_period("M") turns a date into its month, e.g. 2025-11. All statuses are
# counted (it is about how many were submitted); Void is shown separately.
df["month"] = df["date_submitted"].dt.to_period("M")
per_month = df.groupby("month").agg(
    rfis_submitted=("rfi_id", "count"),
    of_which_void=("status", lambda s: int((s == "Void").sum())),
)
# Include months with zero RFIs so gaps are visible.
full_range = pd.period_range(per_month.index.min(), per_month.index.max(), freq="M")
per_month = per_month.reindex(full_range, fill_value=0)
per_month.index = per_month.index.astype(str)
per_month.index.name = "month"
per_month.reset_index().to_csv(OUT_DIR / "rfis_per_month.csv", index=False)

# ---------------------------------------------------------------- 6. chart
fig, ax = plt.subplots(figsize=(8, 5))
# Sort so the longest bar is at the top of the horizontal chart.
plot_data = by_discipline.sort_values("avg_days_to_answer")
bars = ax.barh(plot_data["discipline"], plot_data["avg_days_to_answer"], color="#2a6f97")
ax.bar_label(bars, fmt="%.1f", padding=3)  # write the number at the end of each bar
ax.set_xlabel("Average calendar days from submittal to answer")
ax.set_title(f"Average days to answer RFIs by discipline\n(Closed RFIs, Void excluded; as of {as_of:%Y-%m-%d})")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(OUT_DIR / "avg_days_by_discipline.png", dpi=150)
plt.close(fig)

# ---------------------------------------------------------------- 7. REPORT.md
overall = answered["days_to_answer"].mean()
slow_d, fast_d = by_discipline.iloc[0], by_discipline.iloc[-1]
slow_a, fast_a = by_assigned.iloc[0], by_assigned.iloc[-1]
busiest = per_month["rfis_submitted"].idxmax()


def md_table(frame):
    """Turn a small DataFrame into a Markdown table (no extra packages needed)."""
    cols = list(frame.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for row in frame.itertuples(index=False):
        lines.append("| " + " | ".join(str(v) for v in row) + " |")
    return "\n".join(lines)


pd_show = past_due[past_due_cols].copy()
pd_show["date_submitted"] = pd_show["date_submitted"].dt.strftime("%Y-%m-%d")
pd_show["date_required"] = pd_show["date_required"].dt.strftime("%Y-%m-%d")

report = f"""# RFI Analysis Report

**As-of date:** {as_of:%B %d, %Y} (the latest date_submitted or date_answered in `rfi_log.csv`)
**Method:** calendar days (weekends included). Void RFIs are excluded from the days-to-answer averages.

## Key findings

- {len(answered)} RFIs were answered (Closed); they took **{overall:.1f} days** on average.
- Slowest discipline: **{slow_d['discipline']}** ({slow_d['avg_days_to_answer']} days). Fastest: **{fast_d['discipline']}** ({fast_d['avg_days_to_answer']} days).
- Slowest responder: **{slow_a['assigned_to']}** ({slow_a['avg_days_to_answer']} days). Fastest: **{fast_a['assigned_to']}** ({fast_a['avg_days_to_answer']} days).
- **{len(past_due)} of {n_open} open RFIs are past due** as of {as_of:%Y-%m-%d}.
- Busiest month: **{busiest}** with {int(per_month.loc[busiest, 'rfis_submitted'])} RFIs submitted.

## Average days to answer by discipline

![Average days to answer by discipline](outputs/avg_days_by_discipline.png)

{md_table(by_discipline)}

## Average days to answer by assigned_to

{md_table(by_assigned)}

## Open RFIs past due

{md_table(pd_show) if len(pd_show) else "None."}

## RFIs submitted per month

All statuses are counted; the Void column shows how many of them were later voided.

{md_table(per_month.reset_index())}

Tables are also saved as CSV files in `outputs/`.
"""
(HERE / "REPORT.md").write_text(report, encoding="utf-8")

# ---------------------------------------------------------------- console summary
print(f"As-of date: {as_of:%Y-%m-%d}")
print(f"Answered RFIs: {len(answered)}, overall average {overall:.1f} days")
print("\nBy discipline:\n", by_discipline.to_string(index=False))
print("\nBy assigned_to:\n", by_assigned.to_string(index=False))
print(f"\nOpen RFIs past due: {len(past_due)} of {n_open}")
print("\nPer month:\n", per_month.to_string())
