# final_v1: date caps on the frozen scoring path, and the completeness check (5 Nov 2026)

Company data only; counts and shares. Written after the test inputs were found truncated (see the status note at the top of FINAL_V1.md).

## 1. Audit: every date cap on the path (file:line before the change)

| # | Where | What it does | Action |
|---|---|---|---|
| 1 | frame_v3b/settings.py:24 `LAST_READ_DAY` = 6 Sep | no reading dated after it is read (used by 2, 4, 5, 8, 9) | lifted at run time to the day before the last Saturday of the set (9 Oct for test) |
| 2 | frame_v3b/features.py:46, 62 `LAST_WEEK_FILE` = 36 | daily tables: week files after W36 are not opened | now `LAST_READ_WEEK` (settings.py:25, default 36); raised to 43 at run time |
| 3 | frame_v3b/features.py:107, 139 | `read_days`, `daily_stats`: `hi = min(hi, LAST_READ_DAY)` | follows 1 |
| 4 | direct_daily/features.py:93 | `load_arrays`: `last = min(last, LAST_READ_DAY)` | follows 1 |
| 5 | direct_daily/features.py:143, 145 | first battery reading per PC: files up to W36 and days up to the cap | W36 literal now `LAST_READ_WEEK`; day follows 1 |
| 6 | frame_v3b/static.py:64 | device table (days since first seen, RAM, store PC): files up to W36 | now `LAST_READ_WEEK` |
| 7 | frame_v3b/static.py:107, 110 | `has_battery_reading` (frame path, not the direct scorer) | same change |
| 8 | frame_v3b/static.py:286 | driver presence table cut at W36 (the table holds W15-W43) | now `LAST_READ_WEEK` |
| 9 | frame_v3b/static.py:307 | change counts (apps, drivers): `hi = LAST_READ_DAY` | follows 1 |
| 10 | final_v1/evaluate.py:142 -> frame_v3b.features.read_days | free-disk share for the simple rule b | follows 1 |

Not capped: ticket history (P.parquet holds tickets opened to 28 Oct; `history()` keeps tickets opened before S; the open-ticket cache of 29 Oct covers the new tickets), eligibility of final_v1 (own code, no cap), the isotonic maps (last 4 training weeks, fixed), the boosters.
Not on the path, left unchanged: direct_daily/eligible.py:27, 28, 55 and settings.py:24 (daily validation scoring), kg, kg_v2 and dashboard `END_VAL` = 7 Sep (labels of the earlier contests; Block 2 builds its own extended table in final_v1/kgx.py), mixed `READ_LAST` = 5 Sep and `N_AD` = 105 (family scores), dashboard age band (W36 back to W30).
The window of every Saturday S still ends on S-1 (the window statistics cut each PC's array at S); presence uses the last full ISO week before the window end; the device table and change counts are read between the window start and end only. Defaults of the two constants are the old values, so earlier contests are unchanged.

## 2. Completeness (15,000 PCs scorable on all ten Saturdays; caps lifted; reports/final_v1/completeness.csv)

Mean days of 43 with a value in the window (validation 8 Aug-5 Sep, test 12 Sep-10 Oct):

| input | 8 Aug | 15 Aug | 22 Aug | 29 Aug | 5 Sep | 12 Sep | 19 Sep | 26 Sep | 3 Oct | 10 Oct |
|---|---|---|---|---|---|---|---|---|---|---|
| telemetry (and 10 other daily tables) | 41.9 | 42.2 | 42.4 | 42.6 | 42.7 | 42.7 | 42.6 | 42.5 | 42.3 | 42.1 |
| hygiene | 41.9 | 42.2 | 42.4 | 42.5 | 42.7 | 42.7 | 42.6 | 42.5 | **37.5** | **30.5** |
| battery (laptops, 36% of PCs) | 14.9 | 15.0 | 15.2 | 15.3 | 15.4 | 15.4 | 15.4 | 15.3 | **13.5** | **11.0** |

Share of PCs with a value in the last 7 days of the window: hygiene 100 / 100 / 100 / 100 / 100 / 99 / 99 / 98 / 97 / **0**; battery 36 / 36 / 36 / 36 / 36 / 36 / 36 / 35 / 35 / **0**.
The other 11 daily tables stay at 97-100%.
Driver presence (share of PCs with a flag row): 99.3 99.4 99.5 99.5 99.6 | 99.5 99.0 98.2 97.8 97.2; application presence 97.5-97.6 throughout; mean flags present (drivers) 25.8-26.2, (apps) 80.8-81.3. Change counts, profile, device table: 100%.
History: PCs with a ticket of the 8 issues before the Saturday 2.2% -> 2.8% (grows with the weeks).

Cause of the gap: the battery and hygiene tables end with the file of W39 (27 Sep) in the store; wifi ends at W36 (not in the frame); perf_summary has files only for W15-W30 and W43-W44 (also empty for validation after 26 Jul).
Weight in the saved A4 boosters (total gain, mean of the 8 issues): hygiene 9.1%, battery 0.9%; by issue, hygiene + battery 2% to 15%.

Result: 12, 19 and 26 Sep look like validation. 3 Oct is a little short in hygiene and battery; 10 Oct has no hygiene or battery reading in its last 7 days and 7 (hygiene) to 4 (battery) fewer days of values. Nothing re-scored; waiting for the owner.

## 3. Declaration (5 Nov, owner decision; written before the test Saturdays were scored)

"Primary test = the Saturdays of 12, 19 and 26 Sep (weeks 16-18), same metrics, lists, simple rules and intervals as validation; these are the headline test numbers. 3 Oct and 10 Oct are reported separately, by issue, as a stale-data check (hygiene and battery end 27 Sep) and are excluded from every headline number. The overlap check uses 19 and 26 Sep alone (weeks 17-18)."

Order of work, as instructed: (1) re-score the five validation Saturdays with the caps lifted and confirm maximum difference 0 (stop and report if not); (2) re-score test once, all five Saturdays; (3) rerun Blocks 1 and 2 into new files (`v2_*`), primary test and stale-data check apart, the invalid run kept and marked superseded (its status note is at the top of FINAL_V1.md); (4) family scores for the test Saturdays: estimate of time and disk first, battery and hygiene families left out, W40-W41 not pulled; (5) Block 3 only if no new modelling is needed. Optional: validation scored with hygiene and battery cut 5 and 12 days early. The 21-W queue stays paused.
Note on timing: the validation re-score (step 1) had already started when this wording arrived; no test Saturday had been scored.
