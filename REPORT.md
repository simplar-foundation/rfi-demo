# RFI Analysis Report

**As-of date:** October 30, 2026 (the latest date_submitted or date_answered in `rfi_log.csv`)
**Method:** calendar days (weekends included). Void RFIs are excluded from the days-to-answer averages.

## Key findings

- 221 RFIs were answered (Closed); they took **8.4 days** on average.
- Slowest discipline: **Fire Protection** (11.3 days). Fastest: **Structural** (5.2 days).
- Slowest responder: **Owner** (17.2 days). Fastest: **Structural Engineer** (5.0 days).
- **13 of 17 open RFIs are past due** as of 2026-10-30.
- Busiest month: **2026-05** with 33 RFIs submitted.

## Average days to answer by discipline

![Average days to answer by discipline](outputs/avg_days_by_discipline.png)

| discipline | rfis_answered | avg_days_to_answer |
|---|---|---|
| Fire Protection | 19 | 11.3 |
| Mechanical | 37 | 10.7 |
| Electrical | 29 | 9.6 |
| Plumbing | 12 | 9.4 |
| Architectural | 68 | 7.8 |
| Civil | 21 | 6.6 |
| Structural | 35 | 5.2 |

## Average days to answer by assigned_to

| assigned_to | rfis_answered | avg_days_to_answer |
|---|---|---|
| Owner | 8 | 17.2 |
| MEP Engineer | 93 | 10.2 |
| Architect | 66 | 7.0 |
| Civil Engineer | 21 | 6.6 |
| Structural Engineer | 33 | 5.0 |

## Open RFIs past due

| rfi_id | subject | discipline | assigned_to | priority | date_submitted | date_required | days_past_due |
|---|---|---|---|---|---|---|---|
| RFI-079 | Light fixture type missing in Room 213 | Electrical | MEP Engineer | Low | 2026-03-23 | 2026-04-02 | 211 |
| RFI-093 | RTU-2 curb dimension mismatch | Mechanical | MEP Engineer | Low | 2026-04-13 | 2026-04-23 | 190 |
| RFI-124 | Fire riser room clearance | Fire Protection | MEP Engineer | Medium | 2026-05-13 | 2026-05-20 | 163 |
| RFI-122 | Smoke damper access at corridor Level 2 | Mechanical | MEP Engineer | Low | 2026-05-12 | 2026-05-22 | 161 |
| RFI-139 | VAV box access clearance in Room 425 | Mechanical | MEP Engineer | Medium | 2026-05-27 | 2026-06-03 | 149 |
| RFI-145 | Condensate drain routing at Level 2 | Mechanical | MEP Engineer | Medium | 2026-06-04 | 2026-06-11 | 141 |
| RFI-155 | Exhaust fan EF-1 location | Mechanical | MEP Engineer | Medium | 2026-06-15 | 2026-06-22 | 130 |
| RFI-158 | Sink rough-in height in Room 336 | Plumbing | MEP Engineer | Low | 2026-06-22 | 2026-07-02 | 120 |
| RFI-176 | RTU-12 curb dimension mismatch | Mechanical | MEP Engineer | Medium | 2026-07-15 | 2026-07-22 | 100 |
| RFI-224 | Receptacle heights in Exam 312 | Electrical | MEP Engineer | Medium | 2026-09-17 | 2026-09-24 | 36 |
| RFI-233 | Receptacle heights in Exam 118 | Electrical | MEP Engineer | Medium | 2026-10-02 | 2026-10-09 | 21 |
| RFI-243 | Receptacle heights in Exam 104 | Electrical | MEP Engineer | Low | 2026-10-19 | 2026-10-29 | 1 |
| RFI-248 | Window sill height in Room 334 | Architectural | Architect | High | 2026-10-26 | 2026-10-29 | 1 |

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

Tables are also saved as CSV files in `outputs/`.
