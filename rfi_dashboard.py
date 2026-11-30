"""Weekly RFI dashboard for the OAC (Owner-Architect-Contractor) meeting.

What this script does:
  1. Reads rfi_log.csv (it never changes that file).
  2. Works out the "as of" date = the latest date_submitted or date_answered in the file.
  3. Calculates the numbers on the dashboard (open, past due, average days, this week, ...).
  4. Draws a 1920 x 1080 picture and saves it to outputs/weekly_rfi_dashboard.png.

Judgment calls (same as rfi_analysis.py):
  - Durations are CALENDAR days (weekends count).
  - Void RFIs are left out of every count except the "void" total on the Open RFIs tile.
  - "Past due" = still Open AND required date is before the as-of date
    (due exactly on the as-of date is "due today", not late).

Run it with:  python rfi_dashboard.py
"""

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to a file only (no pop-up window needed)
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle

# ---------------------------------------------------------------- settings
HERE = Path(__file__).resolve().parent  # the folder this script lives in
CSV_PATH = HERE / "rfi_log.csv"
OUT_DIR = HERE / "outputs"
OUT_DIR.mkdir(exist_ok=True)  # create outputs/ if it does not exist yet

# Colors, copied from the design.
INK = "#0F1B2D"        # main text
MUTED = "#5B6777"      # secondary text
BODY = "#334155"       # paragraph text
PAGE_BG = "#EEF2F6"    # page background
BORDER = "#D9E0E8"     # card outline
TRACK = "#E3E8EF"      # empty part of a bar
RED = "#B42318"        # past due
NAVY = "#0B2A4A"       # "open" tile
BLUE_DARK = "#0B3A75"  # bar above the overall average
BLUE_LIGHT = "#5B8DD6" # bar at or below the overall average
AMBER = "#D97706"      # overall-average line
AMBER_TEXT = "#92400E" # "TBD" text
GREEN = "#15803D"      # answered this week
ACCENT = "#1F5FBF"     # eyebrow text

FONT = "Inter"  # the design's font; matplotlib falls back to its default if missing
PX = 0.72       # the picture is 100 dpi, so 1 CSS pixel = 0.72 points of font size

# ---------------------------------------------------------------- 1. load
# parse_dates turns the text dates into real dates so we can subtract them.
df = pd.read_csv(
    CSV_PATH,
    parse_dates=["date_submitted", "date_required", "date_answered"],
)

# ---------------------------------------------------------------- 2. as-of date
# Latest date anywhere in date_submitted or date_answered (never today's date).
as_of = max(df["date_submitted"].max(), df["date_answered"].max())

# ---------------------------------------------------------------- 3. the numbers
n_total = len(df)
n_closed = int((df["status"] == "Closed").sum())
n_void = int((df["status"] == "Void").sum())

# Open RFIs, with how long they have been open and how late they are.
open_rfis = df[df["status"] == "Open"].copy()
n_open = len(open_rfis)
open_rfis["days_open"] = (as_of - open_rfis["date_submitted"]).dt.days
open_rfis["days_past_due"] = (as_of - open_rfis["date_required"]).dt.days  # <= 0 means not late
past_due = open_rfis[open_rfis["days_past_due"] > 0]
n_past_due = len(past_due)
pct_past_due = round(100 * n_past_due / n_open) if n_open else 0
n_30_late = int((past_due["days_past_due"] >= 30).sum())
n_100_late = int((past_due["days_past_due"] >= 100).sum())
due_today = open_rfis[open_rfis["days_past_due"] == 0]["rfi_id"].tolist()

# Days to answer: Closed RFIs only (they have an answer date; Void is excluded).
closed = df[(df["status"] == "Closed") & df["date_answered"].notna()].copy()
closed["days_to_answer"] = (closed["date_answered"] - closed["date_submitted"]).dt.days
overall_avg = closed["days_to_answer"].mean()
by_discipline = (
    closed.groupby("discipline")["days_to_answer"]
    .agg(n="count", avg="mean")
    .sort_values("avg", ascending=False)
    .reset_index()
)

# "This week" = the 7 days ending on the as-of date (e.g. Oct 24 to Oct 30).
week_start = as_of - pd.Timedelta(days=6)
week_new = int(df["date_submitted"].between(week_start, as_of).sum())
week_answered = int(df["date_answered"].between(week_start, as_of).sum())
if week_start.month == as_of.month:
    week_label = f"{week_start:%b} {week_start.day}–{as_of.day}"
else:
    week_label = f"{week_start:%b} {week_start.day}–{as_of:%b} {as_of.day}"

# Ball in court: who holds the open RFIs. Structural and Civil engineers are combined
# into one row because each has very few open RFIs.
holder_names = {
    "MEP Engineer": "MEP Engineer",
    "Architect": "Architect",
    "Owner": "Owner",
    "Structural Engineer": "Structural / Civil",
    "Civil Engineer": "Structural / Civil",
}
open_rfis["holder"] = open_rfis["assigned_to"].map(holder_names)
holders = []
for name in ["MEP Engineer", "Architect", "Owner", "Structural / Civil"]:
    mine = open_rfis[open_rfis["holder"] == name]
    late = int((mine["days_past_due"] > 0).sum())
    # For the MEP row the design lists which disciplines the RFIs belong to.
    detail = ""
    if name == "MEP Engineer" and len(mine):
        counts = mine["discipline"].value_counts()
        detail = " · ".join(f"{d} {c}" for d, c in counts.items())
    holders.append({"name": name, "total": len(mine), "late": late, "detail": detail})
# Biggest holder first (sort is stable, so ties keep the order above).
holders.sort(key=lambda h: -h["total"])

# Oldest open RFIs: the 6 earliest submitted.
oldest = open_rfis.sort_values(["date_submitted", "rfi_id"]).head(6)
oldest_holders = oldest["assigned_to"].unique()
n_tbd = int((open_rfis["cost_impact"] == "TBD").sum())
yes_ids = open_rfis[open_rfis["cost_impact"] == "Yes"].sort_values("rfi_id")["rfi_id"].tolist()

# ---------------------------------------------------------------- 4. drawing helpers
# One big axes covers the whole picture. x runs 0..1920 left to right and y runs
# 0..1080 TOP to bottom, so every position below is in the same pixels as the design.
W, H = 1920, 1080
fig = plt.figure(figsize=(W / 100, H / 100), dpi=100, facecolor=PAGE_BG)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(H, 0)
ax.axis("off")
renderer = fig.canvas.get_renderer()  # lets us measure how wide a piece of text is


def text(x, y, s, size, weight=500, color=INK, ha="left", va="center"):
    """Write text at pixel position (x, y). `size` is in pixels, like the design."""
    return ax.text(x, y, s, fontsize=size * PX, fontweight=weight, color=color,
                   ha=ha, va=va, family=FONT)


def width_of(artist):
    """How many pixels wide a piece of text is."""
    return artist.get_window_extent(renderer).width


def card(x, y, w, h, fill="#FFFFFF", edge=BORDER):
    """A rounded rectangle (14 px corners)."""
    patch = FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0,rounding_size=14",
        facecolor=fill, edgecolor=edge, linewidth=1 * PX,
    )
    ax.add_patch(patch)


def bar_track(x, y, w, h):
    """The grey rounded track behind a bar; returned so fills can be clipped to it."""
    patch = FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0,rounding_size=4",
        facecolor=TRACK, edgecolor="none",
    )
    ax.add_patch(patch)
    return patch


def bar_fill(track, x, y, w, h, color):
    """A colored block inside a track (the track's rounded corners cut it)."""
    block = Rectangle((x, y), w, h, facecolor=color, edgecolor="none")
    ax.add_patch(block)
    block.set_clip_path(track)


def wrap(s, size, weight, max_width):
    """Split a sentence into lines that fit max_width pixels."""
    lines, current = [], ""
    for word in s.split():
        trial = (current + " " + word).strip()
        probe = text(0, 0, trial, size, weight)
        too_wide = width_of(probe) > max_width
        probe.remove()
        if too_wide and current:
            lines.append(current)
            current = word
        else:
            current = trial
    lines.append(current)
    return lines


def card_title(x, y, title, subtitle):
    """Heading plus grey sub-heading at the top of a card (24 px padding)."""
    text(x + 24, y + 24 + 17, title, 28, 700)
    text(x + 24, y + 24 + 34 + 12, subtitle, 18, 500, MUTED)


# ---------------------------------------------------------------- 5. header
text(48, 40 + 12, "4-STORY MEDICAL OFFICE BUILDING · OAC MEETING", 20, 700, ACCENT)
text(48, 40 + 24 + 2 + 26, "Weekly RFI Dashboard", 48, 800)
text(W - 48, 40 + 11 + 22, "Log status as of", 18, 600, MUTED, ha="right")
text(W - 48, 40 + 22 + 2 + 18 + 18, f"{as_of:%A, %B} {as_of.day}, {as_of.year}", 30, 700, ha="right")

# ---------------------------------------------------------------- 6. KPI tiles
KPI_Y, KPI_H = 140, 160
KPI_W = (W - 96 - 3 * 24) / 4  # four equal tiles with 24 px gaps


def kpi(i, fill, edge, label_color, label, number, number_color, line1, line2, line2_color):
    """One tile: small label on top, big number at the bottom with two lines beside it."""
    x = 48 + i * (KPI_W + 24)
    card(x, KPI_Y, KPI_W, KPI_H, fill, edge)
    text(x + 28, KPI_Y + 18 + 11, label, 18, 700, label_color)
    centre = KPI_Y + KPI_H - 18 - 46  # vertical middle of the big-number row
    big = text(x + 28, centre, number, 92, 800, number_color)
    nx = x + 28 + width_of(big) + 22
    text(nx, centre - 14, line1, 24, 600, number_color)
    text(nx, centre + 14, line2, 20, 500, line2_color)


kpi(0, RED, RED, "#FDE3E0", "PAST DUE", str(n_past_due), "#FFFFFF",
    f"{pct_past_due}% of open RFIs", f"{n_30_late} are 30+ days late", "#FDE3E0")
kpi(1, NAVY, NAVY, "#C9D8EA", "OPEN RFIs", str(n_open), "#FFFFFF",
    f"of {n_total} logged", f"{n_closed} closed · {n_void} void", "#C9D8EA")
kpi(2, "#FFFFFF", BORDER, MUTED, "AVG DAYS TO ANSWER", f"{overall_avg:.1f}", INK,
    "days, all disciplines", f"{len(closed)} closed RFIs", MUTED)

# Fourth tile is different: two numbers side by side.
x4 = 48 + 3 * (KPI_W + 24)
card(x4, KPI_Y, KPI_W, KPI_H)
text(x4 + 28, KPI_Y + 18 + 11, f"THIS WEEK · {week_label.upper()}", 18, 700, MUTED)
centre = KPI_Y + KPI_H - 18 - 46
cursor = x4 + 28
for number, word, color in [(str(week_new), "new", INK), (str(week_answered), "answered", GREEN)]:
    big = text(cursor, centre, number, 92, 800, color)
    cursor += width_of(big) + 14
    label = text(cursor, centre, word, 24, 600, color)
    cursor += width_of(label) + 40

# ---------------------------------------------------------------- 7. avg days by discipline
LX, LW = 48, 760  # left column
RX, RW = 832, 1040  # right column
TOP = 324
card(LX, TOP, LW, 396)
card_title(LX, TOP, "Average days to answer, by discipline",
           f"Closed RFIs only · (n) = RFIs answered · amber line = overall average, {overall_avg:.1f} days")

scale_max = math.ceil(by_discipline["avg"].max())  # the full bar length stands for this many days
bar_x = LX + 24 + 190 + 14
bar_w = LW - 48 - 190 - 120 - 28
for i, row in by_discipline.iterrows():
    cy = TOP + 24 + 34 + 24 + 12 + i * 40 + 18.5  # vertical middle of this row
    text(LX + 24, cy, row["discipline"], 22, 600)
    track = bar_track(bar_x, cy - 11, bar_w, 22)
    color = BLUE_DARK if row["avg"] > overall_avg else BLUE_LIGHT  # dark = slower than average
    bar_fill(track, bar_x, cy - 11, bar_w * row["avg"] / scale_max, 22, color)
    mark_x = bar_x + bar_w * overall_avg / scale_max
    ax.plot([mark_x, mark_x], [cy - 18, cy + 18], color=AMBER, linewidth=3 * PX,
            linestyle=(0, (1.2, 1.2)), solid_capstyle="butt", dash_capstyle="butt")
    value = text(bar_x + bar_w + 14, cy, f"{row['avg']:.1f} ", 26, 700)
    text(bar_x + bar_w + 14 + width_of(value), cy + 1, f"({int(row['n'])})", 18, 500, MUTED)

# ---------------------------------------------------------------- 8. who is holding
WY = TOP + 396 + 24
card(LX, WY, LW, 1040 - WY)
card_title(LX, WY, "Who is holding the open RFIs",
           f"Ball in court · {n_open} open · red = past due, blue = due today or later")
h_bar_x = LX + 24 + 210 + 14
h_bar_w = LW - 48 - 210 - 70 - 28
biggest = max(h["total"] for h in holders) or 1
y = WY + 24 + 34 + 24 + 12
for h in holders:
    row_h = 32 + (4 + 22 if h["detail"] else 0)
    cy = y + 12  # middle of the 24 px bar
    text(LX + 24, cy, h["name"], 22, 600)
    track = bar_track(h_bar_x, y, h_bar_w, 24)
    late_w = h_bar_w * h["late"] / biggest
    ontime_w = h_bar_w * (h["total"] - h["late"]) / biggest
    bar_fill(track, h_bar_x, y, late_w, 24, RED)
    bar_fill(track, h_bar_x + late_w, y, ontime_w, 24, BLUE_LIGHT)
    if h["detail"]:
        text(h_bar_x, y + 24 + 4 + 11, h["detail"], 18, 500, MUTED)
    text(LX + LW - 24 - 70 + 0, cy, str(h["total"]), 26, 700)
    y += row_h + 8

# ---------------------------------------------------------------- 9. oldest open RFIs
card(RX, TOP, RW, 548)
if len(oldest_holders) == 1:
    who = f" · all are with the {oldest_holders[0]}"
else:
    who = ""
card_title(RX, TOP, "Oldest open RFIs",
           f"{len(oldest)} oldest of {n_open} open · sorted by date submitted{who}")

# Column x-positions: RFI | Subject | Days open | Days past due | Cost impact
inner_x, inner_w = RX + 24, RW - 48
fr = inner_w - (110 + 120 + 140 + 130) - 4 * 16
col_rfi = inner_x
col_subject = col_rfi + 110 + 16
col_open = col_subject + fr + 16
col_late = col_open + 120 + 16
col_cost = col_late + 140 + 16
centers = {"open": col_open + 60, "late": col_late + 70, "cost": col_cost + 65}

hy = TOP + 24 + 34 + 24 + 12  # top of the table header row
text(col_rfi, hy + 22, "RFI", 18, 700, MUTED)
text(col_subject, hy + 22, "Subject", 18, 700, MUTED)
text(centers["open"], hy + 22, "Days open", 18, 700, MUTED, ha="center")
text(centers["late"], hy + 22, "Days past due", 18, 700, MUTED, ha="center")
text(centers["cost"], hy + 22, "Cost impact", 18, 700, MUTED, ha="center")

cost_style = {"Yes": (RED, 700), "TBD": (AMBER_TEXT, 700), "No": (MUTED, 600)}
for n, (_, r) in enumerate(oldest.iterrows()):
    ry = hy + 44 + n * 64  # top of this row
    cy = ry + 32
    ax.plot([inner_x, inner_x + inner_w], [ry, ry], color=BORDER, linewidth=1 * PX)
    text(col_rfi, cy, r["rfi_id"], 22, 700)
    text(col_subject, cy - 11, r["subject"], 22, 600)
    text(col_subject, cy + 16, f"{r['discipline']} · {r['submitted_by']}", 18, 500, MUTED)
    text(centers["open"], cy, str(r["days_open"]), 28, 700, ha="center")
    late_color = RED if r["days_past_due"] > 0 else INK
    text(centers["late"], cy, str(max(r["days_past_due"], 0)), 28, 700, late_color, ha="center")
    color, weight = cost_style.get(r["cost_impact"], (MUTED, 600))
    text(centers["cost"], cy, r["cost_impact"], 22, weight, color, ha="center")

# ---------------------------------------------------------------- 10. notes
NY = TOP + 548 + 24
card(RX, NY, RW, 1040 - NY)
col_w = (RW - 48 - 32) / 2

definitions = "Past due: required date before " + f"{as_of:%b} {as_of.day}"
if due_today:
    definitions += f"; {', '.join(due_today)} {'is' if len(due_today) == 1 else 'are'} due today"
definitions += ". Avg days: submitted to answered, closed RFIs only; void RFIs excluded."

flag = f"{n_tbd} of {n_open} open RFIs still show cost impact TBD"
if yes_ids:
    flag += f"; {len(yes_ids)} show Yes ({', '.join(yes_ids)})"
flag += f". {n_100_late} open RFIs are 100+ days past due."

for k, (heading, body) in enumerate([("DEFINITIONS", definitions), ("FLAG FOR DISCUSSION", flag)]):
    nx = RX + 24 + k * (col_w + 32)
    text(nx, NY + 16 + 11, heading, 17, 700, MUTED)
    for j, line in enumerate(wrap(body, 18, 500, col_w)):
        text(nx, NY + 16 + 22 + 12.5 + j * 25, line, 18, 500, BODY)

# ---------------------------------------------------------------- 11. save
out_path = OUT_DIR / "weekly_rfi_dashboard.png"
fig.savefig(out_path, dpi=100, facecolor=PAGE_BG)
plt.close(fig)

# ---------------------------------------------------------------- console summary
print(f"As-of date: {as_of:%Y-%m-%d}")
print(f"Open: {n_open} | Closed: {n_closed} | Void: {n_void} | Total: {n_total}")
print(f"Past due: {n_past_due} ({pct_past_due}% of open); 30+ days late: {n_30_late}; 100+: {n_100_late}")
print(f"Average days to answer: {overall_avg:.1f} over {len(closed)} closed RFIs")
print(f"This week ({week_label}): {week_new} new, {week_answered} answered")
print(f"Cost impact TBD: {n_tbd}; Yes: {yes_ids}")
print(f"Saved {out_path}")
