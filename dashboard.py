"""Weekly RFI dashboard for the OAC (Owner-Architect-Contractor) meeting.

What this script does:
  1. Reads rfi_log.csv (it never changes that file).
  2. Works out the "as of" date = the latest date_submitted or date_answered in the file.
  3. Recalculates every number on the dashboard from the data (nothing is typed in by hand).
  4. Writes two files:
       index.html               the dashboard as one self-contained web page (fonts included)
       outputs/rfi_dashboard.png  a picture of that same page

Judgment calls:
  - Durations are CALENDAR days (weekends count).
  - Void RFIs (withdrawn or duplicates) are left out of EVERY number, including the
    "logged" total. They are only mentioned in the footnote.
  - "Past due" = still Open AND the required date is before the as-of date.
    Due exactly on the as-of date is "due today", not late.

Run it with:  python dashboard.py
(The picture step needs a browser once:  playwright install chromium)
"""

import base64
import math
from html import escape
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------- settings
HERE = Path(__file__).resolve().parent  # the folder this script lives in
CSV_PATH = HERE / "rfi_log.csv"
FONT_DIR = HERE / "fonts"
OUT_DIR = HERE / "outputs"
OUT_DIR.mkdir(exist_ok=True)  # create outputs/ if it does not exist yet

# Colors, copied from the design.
INK, MUTED, BODY = "#0F1B2D", "#5B6777", "#334155"
NAVY, BORDER = "#0B2A4A", "#D9E0E8"
BLUE_DARK, BLUE_LIGHT, TRACK = "#0B3A75", "#5B8DD6", "#E3E8EF"
GOLD, GOLD_LINE, GOLD_TEXT, GREEN = "#F2B91B", "#D4A017", "#8F6200", "#15803D"
# GOLD = past-due tile; GOLD_LINE = bars and the average line; GOLD_TEXT = darker gold for
# small text, so it stays easy to read on white.

# ---------------------------------------------------------------- 1. load
# parse_dates turns the text dates into real dates so we can subtract them.
raw = pd.read_csv(
    CSV_PATH,
    parse_dates=["date_submitted", "date_required", "date_answered"],
)

# ---------------------------------------------------------------- 2. as-of date
# Latest date anywhere in date_submitted or date_answered (never today's date).
# This uses ALL rows, because a void RFI still happened on a real date.
as_of = max(raw["date_submitted"].max(), raw["date_answered"].max())

# ---------------------------------------------------------------- 3. leave Void out
n_void = int((raw["status"] == "Void").sum())  # only used in the footnote
df = raw[raw["status"] != "Void"].copy()  # every number below uses this table

# ---------------------------------------------------------------- 4. the numbers
n_logged = len(df)
n_closed = int((df["status"] == "Closed").sum())

# Open RFIs, with how long they have been open and how late they are.
open_rfis = df[df["status"] == "Open"].copy()
n_open = len(open_rfis)
open_rfis["days_open"] = (as_of - open_rfis["date_submitted"]).dt.days
open_rfis["days_past_due"] = (as_of - open_rfis["date_required"]).dt.days  # <= 0: not late
past_due = open_rfis[open_rfis["days_past_due"] > 0]
n_past_due = len(past_due)
pct_past_due = round(100 * n_past_due / n_open) if n_open else 0
n_30_late = int((past_due["days_past_due"] >= 30).sum())
n_100_late = int((past_due["days_past_due"] >= 100).sum())
due_today = open_rfis[open_rfis["days_past_due"] == 0]["rfi_id"].tolist()

# Days to answer: Closed RFIs only (they have an answer date).
closed = df[(df["status"] == "Closed") & df["date_answered"].notna()].copy()
closed["days_to_answer"] = (closed["date_answered"] - closed["date_submitted"]).dt.days
overall_avg = closed["days_to_answer"].mean()
by_discipline = (
    closed.groupby("discipline")["days_to_answer"]
    .agg(n="count", avg="mean")
    .sort_values("avg", ascending=False)
    .reset_index()
)

# "This week" = the 7 days ending on the as-of date.
week_start = as_of - pd.Timedelta(days=6)
week_new = int(df["date_submitted"].between(week_start, as_of).sum())
week_answered = int(df["date_answered"].between(week_start, as_of).sum())
if week_start.month == as_of.month:
    week_label = f"{week_start:%b} {week_start.day}–{as_of.day}"
else:
    week_label = f"{week_start:%b} {week_start.day}–{as_of:%b} {as_of.day}"

# Ball in court: who holds the open RFIs. Structural and Civil are combined into one row.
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
    detail = ""
    if name == "MEP Engineer" and len(mine):  # list which disciplines the MEP RFIs belong to
        detail = " · ".join(f"{d} {c}" for d, c in mine["discipline"].value_counts().items())
    holders.append({
        "name": name,
        "total": len(mine),
        "late": int((mine["days_past_due"] > 0).sum()),
        "detail": detail,
    })
holders.sort(key=lambda h: -h["total"])  # biggest first; ties keep the order above

# Oldest open RFIs: the 6 earliest submitted.
oldest = open_rfis.sort_values(["date_submitted", "rfi_id"]).head(6)
oldest_holders = oldest["assigned_to"].unique()
n_tbd = int((open_rfis["cost_impact"] == "TBD").sum())
yes_ids = open_rfis[open_rfis["cost_impact"] == "Yes"].sort_values("rfi_id")["rfi_id"].tolist()


# ---------------------------------------------------------------- 5. HTML pieces
def font_face(weight, file_name):
    """One @font-face rule with the font file packed inside the page (base64 text)."""
    data = base64.b64encode((FONT_DIR / file_name).read_bytes()).decode()
    return (
        "@font-face{font-family:'Inter';font-style:normal;font-weight:%d;"
        "src:url(data:font/woff2;base64,%s) format('woff2')}" % (weight, data)
    )


def discipline_rows():
    """One bar per discipline; dark = slower than the overall average, light = faster."""
    scale_max = math.ceil(by_discipline["avg"].max())  # full bar length = this many days
    line_left = 100 * overall_avg / scale_max
    out = []
    for r in by_discipline.itertuples():
        color = BLUE_DARK if r.avg > overall_avg else BLUE_LIGHT
        out.append(f"""
          <div style="height:37px;display:grid;grid-template-columns:190px minmax(0,1fr) 120px;gap:14px;align-items:center">
            <div style="font-size:22px;font-weight:600">{escape(r.discipline)}</div>
            <div style="position:relative;height:22px;background:{TRACK};border-radius:4px"><div style="width:{100 * r.avg / scale_max:.1f}%;height:100%;background:{color};border-radius:4px"></div><div style="position:absolute;left:{line_left:.1f}%;top:-7px;bottom:-7px;border-left:3px dashed {GOLD_LINE}"></div></div>
            <div style="font-size:26px;font-weight:700">{r.avg:.1f} <span style="font-size:18px;font-weight:500;color:{MUTED}">({r.n})</span></div>
          </div>""")
    return "".join(out)


def holder_rows():
    """One row per group holding open RFIs; gold part = past due, navy part = not yet late."""
    biggest = max(h["total"] for h in holders) or 1
    out = []
    for h in holders:
        late_pct = 100 * h["late"] / biggest
        ontime_pct = 100 * (h["total"] - h["late"]) / biggest
        segments = f'<div style="width:{late_pct:.2f}%;background:{GOLD_LINE}"></div><div style="width:{ontime_pct:.2f}%;background:{BLUE_DARK}"></div>'
        if h["detail"]:  # taller row with the discipline breakdown underneath
            out.append(f"""
          <div style="display:grid;grid-template-columns:210px minmax(0,1fr) 70px;gap:14px;align-items:start">
            <div style="font-size:22px;font-weight:600;line-height:24px">{escape(h['name'])}</div>
            <div>
              <div style="display:flex;height:24px;background:{TRACK};border-radius:4px;overflow:hidden">{segments}</div>
              <div class="wrap" style="margin-top:4px;font-size:18px;font-weight:500;color:{MUTED};line-height:22px">{escape(h['detail'])}</div>
            </div>
            <div style="font-size:26px;font-weight:700;line-height:24px">{h['total']}</div>
          </div>""")
        else:
            out.append(f"""
          <div style="display:grid;grid-template-columns:210px minmax(0,1fr) 70px;gap:14px;align-items:center;height:32px">
            <div style="font-size:22px;font-weight:600">{escape(h['name'])}</div>
            <div style="display:flex;height:24px;background:{TRACK};border-radius:4px;overflow:hidden">{segments}</div>
            <div style="font-size:26px;font-weight:700">{h['total']}</div>
          </div>""")
    return "".join(out)


def oldest_rows():
    """The table rows for the oldest open RFIs."""
    cols = "110px minmax(0,1fr) 120px 140px 130px"
    cost_style = {
        "Yes": f"font-weight:700;color:{NAVY}",
        "TBD": f"font-weight:700;color:{GOLD_TEXT}",
        "No": f"font-weight:600;color:{MUTED}",
    }
    out = []
    for r in oldest.itertuples():
        late_color = GOLD_TEXT if r.days_past_due > 0 else INK
        out.append(f"""
          <div style="height:64px;box-sizing:border-box;border-top:1px solid {BORDER};display:grid;grid-template-columns:{cols};gap:16px;align-items:center">
            <div style="font-size:22px;font-weight:700;font-variant-numeric:normal">{escape(r.rfi_id)}</div>
            <div><div style="font-size:22px;font-weight:600;line-height:28px">{escape(r.subject)}</div><div style="font-size:18px;font-weight:500;color:{MUTED};line-height:22px">{escape(r.discipline)} · {escape(r.submitted_by)}</div></div>
            <div style="font-size:28px;font-weight:700;text-align:center">{r.days_open}</div>
            <div style="font-size:28px;font-weight:700;text-align:center;color:{late_color}">{max(r.days_past_due, 0)}</div>
            <div style="font-size:22px;text-align:center;{cost_style.get(r.cost_impact, cost_style['No'])}">{escape(str(r.cost_impact))}</div>
          </div>""")
    return "".join(out)


def kpi_card(fill, border, label_color, label, number, number_color, line1, line2, line2_color):
    """A tile with a label on top and a big number with two short lines beside it."""
    return f"""
    <div style="background:{fill};{border}color:{number_color};border-radius:14px;padding:18px 28px;display:flex;flex-direction:column;justify-content:space-between">
      <div style="font-size:18px;font-weight:700;letter-spacing:0.1em;color:{label_color}">{label}</div>
      <div style="display:flex;align-items:center;gap:22px">
        <div style="font-size:92px;font-weight:800;line-height:92px">{number}</div>
        <div style="display:flex;flex-direction:column;gap:2px">
          <div style="font-size:24px;font-weight:600;line-height:30px">{line1}</div>
          <div style="font-size:20px;font-weight:500;color:{line2_color};line-height:26px">{line2}</div>
        </div>
      </div>
    </div>"""


# ---------------------------------------------------------------- 6. text that depends on the data
who = f" · all are with the {escape(oldest_holders[0])}" if len(oldest_holders) == 1 else ""

definitions = f"Past due: required date before {as_of:%b} {as_of.day}"
if due_today:
    definitions += f"; {', '.join(due_today)} {'is' if len(due_today) == 1 else 'are'} due today"
definitions += (
    ". Avg days: submitted to answered, closed RFIs only. "
    f"Void RFIs ({n_void}) are left out of every number."
)

flag = f"{n_tbd} of {n_open} open RFIs still show cost impact TBD"
if yes_ids:
    flag += f"; {len(yes_ids)} show Yes ({', '.join(yes_ids)})"
flag += f". {n_100_late} open RFIs are 100+ days past due."

card = f"background:#FFFFFF;border:1px solid {BORDER};border-radius:14px;"
box = card + "box-sizing:border-box;padding:24px;display:flex;flex-direction:column;gap:12px;"
h2 = "margin:0;font-size:28px;font-weight:700;line-height:34px"
sub = f"font-size:18px;font-weight:500;color:{MUTED};line-height:24px"
th = f"height:44px;display:grid;grid-template-columns:110px minmax(0,1fr) 120px 140px 130px;gap:16px;align-items:center;font-size:18px;font-weight:700;color:{MUTED}"
note_head = f"font-size:17px;font-weight:700;letter-spacing:0.1em;color:{MUTED};line-height:22px"
note_body = f"font-size:18px;font-weight:500;color:{BODY};line-height:25px"

fonts_css = "\n".join(font_face(w, f) for w, f in [
    (400, "Inter-Regular.woff2"), (500, "Inter-Medium.woff2"), (600, "Inter-SemiBold.woff2"),
    (700, "Inter-Bold.woff2"), (800, "Inter-ExtraBold.woff2"),
])

# ---------------------------------------------------------------- 7. the page
page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Weekly RFI Dashboard</title>
<style>
{fonts_css}
html,body{{margin:0;background:#EEF2F6}}
#stage *{{white-space:nowrap}}
#stage .wrap{{white-space:normal}}
#stage{{transform-origin:0 0}}
</style>
</head>
<body>
<div id="stage">
<div style="width:1920px;height:1080px;box-sizing:border-box;padding:40px 48px;background:#EEF2F6;color:{INK};font-family:'Inter',system-ui,sans-serif;font-variant-numeric:tabular-nums;letter-spacing:-0.012em;display:flex;flex-direction:column;gap:24px">

  <!-- Header -->
  <div style="height:76px;display:flex;justify-content:space-between;align-items:flex-end">
    <div style="display:flex;flex-direction:column;gap:2px">
      <div style="font-size:20px;font-weight:700;letter-spacing:0.12em;color:#1F5FBF;line-height:24px">4-STORY MEDICAL OFFICE BUILDING · OAC MEETING</div>
      <h1 style="margin:0;font-size:48px;font-weight:800;line-height:52px;letter-spacing:-0.01em">Weekly RFI Dashboard</h1>
    </div>
    <div style="text-align:right;display:flex;flex-direction:column;gap:2px">
      <div style="font-size:18px;font-weight:600;color:{MUTED};line-height:22px">Log status as of</div>
      <div style="font-size:30px;font-weight:700;line-height:36px">{as_of:%A, %B} {as_of.day}, {as_of.year}</div>
    </div>
  </div>

  <!-- KPI row -->
  <div style="height:160px;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:24px">
    {kpi_card(GOLD, "", NAVY, "PAST DUE", n_past_due, NAVY, f"{pct_past_due}% of open RFIs", f"{n_30_late} are 30+ days late", "#1F3550")}
    {kpi_card(NAVY, "", "#C9D8EA", "OPEN RFIs", n_open, "#FFFFFF", f"of {n_logged} logged", f"{n_closed} closed · void excluded", "#C9D8EA")}
    {kpi_card("#FFFFFF", f"border:1px solid {BORDER};", MUTED, "AVG DAYS TO ANSWER", f"{overall_avg:.1f}", INK, "days, all disciplines", f"{len(closed)} closed RFIs", MUTED)}
    <div style="{card}padding:18px 28px;display:flex;flex-direction:column;justify-content:space-between">
      <div style="font-size:18px;font-weight:700;letter-spacing:0.1em;color:{MUTED}">THIS WEEK · {week_label.upper()}</div>
      <div style="display:flex;align-items:center;gap:40px">
        <div style="display:flex;align-items:center;gap:14px">
          <div style="font-size:92px;font-weight:800;line-height:92px">{week_new}</div>
          <div style="font-size:24px;font-weight:600;line-height:30px">new</div>
        </div>
        <div style="display:flex;align-items:center;gap:14px">
          <div style="font-size:92px;font-weight:800;line-height:92px;color:{GREEN}">{week_answered}</div>
          <div style="font-size:24px;font-weight:600;line-height:30px;color:{GREEN}">answered</div>
        </div>
      </div>
    </div>
  </div>

  <!-- Main -->
  <div style="flex:1;min-height:0;display:flex;gap:24px">

    <!-- Left column -->
    <div style="width:760px;display:flex;flex-direction:column;gap:24px">

      <div style="height:396px;{box}">
        <div>
          <h2 style="{h2}">Average days to answer, by discipline</h2>
          <div style="{sub}">Closed RFIs only · (n) = RFIs answered · gold line = overall average, {overall_avg:.1f} days</div>
        </div>
        <div style="display:flex;flex-direction:column;gap:3px">{discipline_rows()}
        </div>
      </div>

      <div style="flex:1;min-height:0;{box}">
        <div>
          <h2 style="{h2}">Who is holding the open RFIs</h2>
          <div style="{sub}">Ball in court · {n_open} open · gold = past due, navy = due today or later</div>
        </div>
        <div style="display:flex;flex-direction:column;gap:8px">{holder_rows()}
        </div>
      </div>
    </div>

    <!-- Right column -->
    <div style="width:1040px;display:flex;flex-direction:column;gap:24px">

      <div style="height:548px;{box}">
        <div>
          <h2 style="{h2}">Oldest open RFIs</h2>
          <div style="{sub}">{len(oldest)} oldest of {n_open} open · sorted by date submitted{who}</div>
        </div>
        <div style="display:flex;flex-direction:column">
          <div style="{th}">
            <div>RFI</div>
            <div>Subject</div>
            <div style="text-align:center">Days open</div>
            <div style="text-align:center">Days past due</div>
            <div style="text-align:center">Cost impact</div>
          </div>{oldest_rows()}
        </div>
      </div>

      <div style="flex:1;min-height:0;{card}box-sizing:border-box;padding:16px 24px;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:32px">
        <div>
          <div style="{note_head}">DEFINITIONS</div>
          <div class="wrap" style="{note_body}">{escape(definitions)}</div>
        </div>
        <div>
          <div style="{note_head}">FLAG FOR DISCUSSION</div>
          <div class="wrap" style="{note_body}">{escape(flag)}</div>
        </div>
      </div>
    </div>
  </div>
</div>
</div>
<script>
// The dashboard is drawn 1920 px wide. On a smaller window, shrink it to fit.
function fit() {{
  var s = Math.min(1, window.innerWidth / 1920);
  var stage = document.getElementById('stage');
  stage.style.transform = 'scale(' + s + ')';
  document.body.style.height = (1080 * s) + 'px';
}}
window.addEventListener('resize', fit);
fit();
</script>
</body>
</html>
"""
(HERE / "index.html").write_text(page, encoding="utf-8")

# ---------------------------------------------------------------- 8. the picture
# Open index.html in a headless (invisible) browser and take a screenshot of it.
# deviceScaleFactor=2 makes the picture twice as sharp (3840 x 2160).
from playwright.sync_api import sync_playwright  # imported here so the HTML still builds without it

with sync_playwright() as p:
    browser = p.chromium.launch()
    shot = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=2)
    shot.goto((HERE / "index.html").as_uri())
    shot.evaluate("document.fonts.ready")  # wait until the fonts are loaded
    shot.screenshot(path=str(OUT_DIR / "rfi_dashboard.png"))
    browser.close()

# ---------------------------------------------------------------- console summary
print(f"As-of date: {as_of:%Y-%m-%d} (Void RFIs left out: {n_void})")
print(f"Logged (non-void): {n_logged} | Closed: {n_closed} | Open: {n_open}")
print(f"Past due: {n_past_due} ({pct_past_due}% of open); 30+ days late: {n_30_late}; 100+: {n_100_late}")
print(f"Average days to answer: {overall_avg:.1f} over {len(closed)} closed RFIs")
print(f"This week ({week_label}): {week_new} new, {week_answered} answered")
print("By discipline:", ", ".join(f"{r.discipline} {r.avg:.1f} ({r.n})" for r in by_discipline.itertuples()))
print("Ball in court:", ", ".join(f"{h['name']} {h['total']} ({h['late']} late)" for h in holders))
print(f"Cost impact TBD: {n_tbd}; Yes: {yes_ids}")
print("Saved index.html and outputs/rfi_dashboard.png")
