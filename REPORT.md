# RFI Analysis Report

**As-of date:** November 13, 2026 (the latest date_submitted or date_answered in `rfi_log.csv`)
**Method:** calendar days (weekends included). Void RFIs are excluded from the days-to-answer averages.

## Key findings

- 237 RFIs were answered (Closed); they took **10.7 days** on average.
- Slowest discipline: **Mechanical** (18.2 days). Fastest: **Structural** (5.2 days).
- Slowest responder: **Owner** (17.2 days). Fastest: **Structural Engineer** (5.0 days).
- **8 of 16 open RFIs are past due** as of 2026-11-13.
- Busiest month: **2026-05** with 33 RFIs submitted.

## Average days to answer by discipline

![Average days to answer by discipline](outputs/avg_days_by_discipline.png)

| discipline | rfis_answered | avg_days_to_answer |
|---|---|---|
| Mechanical | 41 | 18.2 |
| Electrical | 32 | 17.6 |
| Fire Protection | 22 | 10.7 |
| Plumbing | 14 | 9.0 |
| Architectural | 72 | 7.7 |
| Civil | 21 | 6.6 |
| Structural | 35 | 5.2 |

## Average days to answer by assigned_to

| assigned_to | rfis_answered | avg_days_to_answer |
|---|---|---|
| Owner | 8 | 17.2 |
| MEP Engineer | 105 | 15.4 |
| Architect | 70 | 6.9 |
| Civil Engineer | 21 | 6.6 |
| Structural Engineer | 33 | 5.0 |

## Open RFIs past due

| rfi_id | subject | discipline | assigned_to | priority | date_submitted | date_required | days_past_due |
|---|---|---|---|---|---|---|---|
| RFI-093 | RTU-2 curb dimension mismatch | Mechanical | MEP Engineer | Low | 2026-04-13 | 2026-04-23 | 204 |
| RFI-124 | Fire riser room clearance | Fire Protection | MEP Engineer | Medium | 2026-05-13 | 2026-05-20 | 177 |
| RFI-122 | Smoke damper access at corridor Level 2 | Mechanical | MEP Engineer | Low | 2026-05-12 | 2026-05-22 | 175 |
| RFI-155 | Exhaust fan EF-1 location | Mechanical | MEP Engineer | Medium | 2026-06-15 | 2026-06-22 | 144 |
| RFI-158 | Sink rough-in height in Room 336 | Plumbing | MEP Engineer | Low | 2026-06-22 | 2026-07-02 | 134 |
| RFI-176 | RTU-12 curb dimension mismatch | Mechanical | MEP Engineer | Medium | 2026-07-15 | 2026-07-22 | 114 |
| RFI-224 | Receptacle heights in Exam 312 | Electrical | MEP Engineer | Medium | 2026-09-17 | 2026-09-24 | 50 |
| RFI-257 | Light fixture type missing in Room 405 | Electrical | MEP Engineer | Medium | 2026-11-05 | 2026-11-12 | 1 |

## RFIs submitted per month

All statuses are counted; the Void column shows how many of them were later voided.

| month | rfis_submitted | of_which_void |
|---|---|---|
| 2025-11 | 5 | 0 |
| 2025-12 | 17 | 0 |
| 2026-01 | 20 | 2 |
| 2026-02 | 15 | 2 |
| 2026-03 | 25 | 1 |
| 2026-04 | 25 | 1 |
| 2026-05 | 33 | 1 |
| 2026-06 | 26 | 2 |
| 2026-07 | 20 | 1 |
| 2026-08 | 27 | 2 |
| 2026-09 | 18 | 0 |
| 2026-10 | 19 | 0 |
| 2026-11 | 16 | 1 |

Tables are also saved as CSV files in `outputs/`.
