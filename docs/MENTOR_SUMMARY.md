# Orion Early Warning — Mentor Summary (4 Oct 2026)

## One line
We connect ServiceNow incidents to Orion device telemetry so we can **warn about a device-health incident up to 14 days before the user files it**, and tell the engineer **the likely root cause and the past incidents that were fixed the same way**.

## What exists today
| Piece | What it does |
|---|---|
| Data pipeline | Reads ~292K SNOW tickets and Orion telemetry for 12.8K devices; links tickets to devices by hostname **and serial number** |
| Early-warning predictor | Scores every monitored device daily: "how likely is a device-health ticket in the next 2 weeks?" |
| Risk tiers | Critical / High / Elevated with a promised precision (80% / 60% / 40%) |
| Root-cause memory | For an alert or a new ticket: likely root cause, top-3 causes, and similar past incidents with how they were fixed |
| Triage queue | Ranks open tickets that look like hidden hardware problems |
| Dashboard | 8-page Streamlit app (alerts, Device 360, triage, knowledge graph, performance, tuning evidence, feedback) |
| Feedback loop | Engineers confirm/reject alerts and root causes; this flows back into training |

## Results (on a week the models never saw)
- **Prediction:** AUC 0.71. Of the 25 highest-risk devices, **20 (80%) filed a device-health ticket**; top 10 = 10/10. Accuracy stays the same from 1 to 14 days ahead.
- **Risk is now an honest probability:** after calibration the average predicted risk is 5.4% vs 5.4% actual (before: 18.9% vs 5.4%). Every tier met its precision promise (Critical 100%, High 86%, Elevated 74%).
- **Root cause on a new ticket:** right first time 66%, in the top 3 87% (naive "most common cause": 50% / 75%).
- **Root cause on a predicted alert (no ticket yet):** top-3 80% vs 78% naive. Honest reading: telemetry alone only slightly narrows the cause; the value is the reference incidents shown with it.

## How every choice was proven
Every algorithm and setting was **compared against alternatives and the comparison is saved** (`outputs/tuning/`, also the dashboard's *Tuning & Selection* page):
- 8 studies: window (8 settings), predictor (297 combinations / 10 algorithms), text model (264 / 7), knowledge graph (36), fusion (16 methods × 25 folds), root cause (1,933 configurations), calibration (8 methods × 5 tier rules).
- Choices are made on earlier weeks only; the latest week is kept untouched and reported once. This avoids "tuning on the test".
- Simple beats complex when tied (one-standard-error rule), so we don't ship complexity that doesn't pay.

## Problems found and fixed along the way
- Orion range values like "1-4" were read as negative numbers → fixed.
- Duplicate device-days made incident devices look "busier" than healthy ones → de-duplicated.
- A data leak: the 13 extra Orion tables were downloaded only for incident devices, so a model could learn "has battery data = incident". We **refused to use them for prediction**, and tested them fairly for root cause (same devices only) — no real gain (+0.004), so not adopted.
- Root-cause picker could produce a top-3 list worse than the naive list → selection now requires top-3 ≥ naive.
- Risk scores were ~3.5× over-confident → calibrated.

## Honest limits
- Only ~7 weeks of telemetry and 3 full weeks of tickets: numbers are directional, not final.
- Only devices that Orion monitors can be scored.
- Probabilities are relative to the training mix (incident devices + a fleet sample), not yet the whole fleet.
- Labels come from a transparent keyword taxonomy over ticket text, not hand labels.

## Decisions / help needed
1. **BigQuery scan approval (~1.6 TB, one-time).** Orion views are not date-partitioned, so pulling the extra tables for healthy devices and newer weeks scans whole tables. This is the only way to test the extra signals (system event log, SMART, battery) for prediction. Script is ready (`orion_ew/acquire.py`); a cheap 40 GB option covers just more weeks + serial-matched devices.
2. **Security:** a ServiceNow service-account credential was hard-coded in an old script and appeared in logs. It is now moved to a git-ignored secret file, but **the password should be rotated**.
3. **Path to production:** scheduling, monitoring, hosting with auth, SNOW write-back of the alert/root cause, and a pilot with one support team.
