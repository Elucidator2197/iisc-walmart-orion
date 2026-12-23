"""Prompt 11f: interpretation text for the documents (read after the results were saved; numbers quoted here are
from runs/2026-10-24_11f/*.json and outputs/results/all_results.csv, prompt '11f')."""

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "runs/2026-10-24_11f"

WHAT = {
    "K_drop_W33_fold1": "control: W33 rows left out of fold 1's training (R0)",
    "K_drop_W32_fold1": "control: W32 rows left out of fold 1's training (R0)",
    "K_drop_W33_W34_fold1": "control: W33 + W34 rows left out of fold 1's training (R0)",
    "R0_seed1": "R0, Random Forest seed 1", "R0_seed2": "R0, Random Forest seed 2",
    "C_purge_seed1": "fold-safe label windows, seed 1", "C_purge_seed2": "fold-safe label windows, seed 2",
    "R1_seed1": "R1 (all four corrections), seed 1", "R1_seed2": "R1 (all four corrections), seed 2",
}
ALL_VARIANTS = ["R0", "B_asfound", "C_labels_v5", "C_serial", "C_phys_sat", "C_purge", "R1", "J_vm", "J_other", "J_retired_out",
                "J_share0", "J_allDH", "J_notext", "J_phys_kept", "J_v6from_jun", "J_salt", "J_nosat", "J_known_out",
                "M_rf10_45", "M_et_45", "M_rf_90", "M_rf10_90", "M_et_90", "M_et_90_R0"]

SETUP = ("*Setup. Choices on the folds only; W40-W43 never read (tickets cut at the 27 Sep label cut-off, telemetry before 28 Sep). "
         "Reference frame R0 = Prompt 11c's training frame rebuilt on the current data (W23-W34 Saturday design + W35-W39 v6 design, "
         "45 / 7 inputs, 182,907 rows, 3,648 device-health cases); every variant changes one rule, is trained on the four forward "
         "folds with the v6 Random Forest (400 trees, balanced, no depth limit, missing as missing, seed 42) and is scored on R0's "
         "validation rows W36 / W37 / W38 / W39 (the v6 design: the same rows and labels for every variant) and on its own validation "
         "rows. Corrections are applied because they are errors; judgement calls switch only under Prompt 11d's switching rule (mean "
         "gain >= 0.008 and better on >= 3 of 4 folds), with a paired bootstrap 95% interval (500 resamples inside each fold). "
         "Per-PC predictions: `runs/2026-10-24_11f/predictions/`; every score: `outputs/results/all_results.csv` (prompt 11f).*")

STUDIES = [
    {"id": "F1", "title": "Every place data is dropped (step 1)",
     "q": "Where, from the raw files to the served model, is data dropped, how much per week, why, and was the reason tested?",
     "why": "Exclusions had been found one at a time (Macs, retired PCs, the caller bar, the 60-day filter, the AD domain), each costing a rerun.",
     "method": "Read every pull query, script and config; located each drop point by file and line; counted what each removes per week "
               "(W23-W39 only): raw rows (DuckDB over the raw weekly files), tickets, labels, links, registry groups, example stages, "
               "serving; rebuilt Prompt 11c's frame to count the example stage.",
     "result": "44 drop points (`step1_drop_ledger.csv`), 1,148 per-week counts (`step1_drop_per_week.csv`), the raw parse counts of 36 table-weeks "
               "(`step1_raw_parse.csv`). Five errors found, not judgements: (1) the W34 tickets never reached the store (F2); (2) the "
               "fleet ticket loader still read the 217,285 caller links (by the cut-off) that Prompt 11c dropped; (3) Prompt 11c's W23-W34 "
               "examples use v4 labels, no serial links and no physical-damage rule while W35-W39 use v5, serial links and the rule; (4) its "
               "Saturday label windows reach into the validation week (W34's window ends 4 Sep; 82 of the 157 W36 validation positives are "
               "also training labels, F6); (5) its window contest ran Random Forest with depth 10 while the served forest has no depth limit. "
               "97.7% of v5 device-health tickets (195,115 of 199,711) link to no PC under the rule in use: 104,152 name a CI that is not an Orion PC (POS registers, "
               "Linux servers, VMs, business applications, debit readers), 46,272 carry no CI name and a serial not in the fleet, 44,640 carry no "
               "CI name and a junk or empty serial, 48 name a retired non-registry host, 3 a fleet-list host missing from the registry. "
               "Parse stage W31-W39: 23.6M crash rows, 15.3M of them '[no results]' (a PC-day without a crash counts 0); 3.9M event rows without "
               "a category; 126,294 PC-days (0.6%) with several raw rows (the maximum is kept); 6-12 rows without a PC name per table.",
     "source": "`runs/2026-10-24_11f/step1_drop_ledger.csv`, `step1_drop_per_week.csv`, `step1_raw_parse.csv`, `step1_drops.json`, `docs/thesis/ASSUMPTIONS.md`",
     "decision": "Errors corrected or recorded; the judgement calls that remove more than 1% of PCs, tickets or cases were tested (F6-F8); the rest are listed with what each would take to test.",
     "reason": "Requested; an error is corrected, a judgement is tested."},
    {"id": "F2", "title": "The W34 tickets were never in the ticket store",
     "q": "Does data/tickets hold every ticket of the raw ServiceNow files?",
     "why": "Step 1 counted 6 tickets for W34 (17-23 Aug) against ~100,000 in every other week.",
     "method": "Compared the raw week folder with the store; rebuilt W34 with Prompt 11d2's per-week rebuild (`scripts/p11f_fix_w34_tickets.py`: parse, v4 label, links, v5 labels, fleet links); old files kept in `runs/2026-10-24_11f/replaced/`; raw files only read.",
     "result": "`snow_history.jsonl.gz` of W34 held 100,610 tickets; the history build of 24 Oct 01:28-01:35 wrote W23-W33 and skipped W34. After the fix the store holds 8,825-17,039 tickets a day for 17-23 Aug, within 4 of the API count on every day. 22,094 v4 / 12,172 v5 device-health tickets; 268 linked to a fleet PC. Prompt 11c's W32 / W33 / W34 examples had 101 / 125 / 22 device-health cases fewer than the rebuilt frame (their 14-day label windows reach 17-23 Aug).",
     "source": "`runs/2026-10-24_11f/fix_w34_tickets.json`",
     "decision": "Fixed in the derived store (data/tickets, labels, data/fleet/ticket_links.parquet). Every study since Prompt 11d (11d, 11d2, 11e, 11c) ran without these tickets; trained with and without in F6 (B_asfound vs R0: +0.0016, 2/4, CI [-0.0082, +0.0106]) the missing tickets change the scores less than the noise, but they are cases.",
     "reason": "A missing week is an omission; Prompt 11d2's completeness check compared the API with the raw files, not with the store."},
    {"id": "F3", "title": "Every fixed number (step 2)",
     "q": "Which thresholds, cut-offs, windows, defaults and constants are fixed, and which were tested?",
     "why": "Prompt 14 needs a register to check.",
     "method": "Every leaf of every config YAML (line from the YAML node) and every module constant, numeric comparison and numeric keyword of the fleet-path code (Python syntax trees), plus the thresholds inside SQL strings; a curated table assigns tested / judgement / design / rule / grid / report setting / not used.",
     "result": "867 values: rule 254, design 172, report setting 119, not used by v6 113, values tried (grid) 85, tested 73, judgement 51. The 51 judgement values are listed in `docs/thesis/PARAMETERS.md` section 2 with a reason each.",
     "source": "`docs/thesis/PARAMETERS.md`, `runs/2026-10-24_11f/step2_parameters.csv`",
     "decision": "Register written; judgement values untested stay untested (cost / benefit in ASSUMPTIONS section 7).",
     "reason": "Most untested values are display or report settings; the ones that shape data are tested in F6-F8."},
    {"id": "F4", "title": "What the sources hold that we never took (step 3)",
     "q": "Which Orion tables and columns and ServiceNow fields were never pulled, and are any worth taking? Are there macOS logs?",
     "why": "Macs have no log signals; other sources may hold readings we lack.",
     "method": "`docs/source_catalog.csv` (28 views, 380 columns, Prompt D) against the column lists of the pull scripts; Mac PCs counted in the W35 raw files of every log / event table; all 105 stored ServiceNow fields with fill rates (W30).",
     "result": "269 of 380 columns not pulled (11 tables entirely: disk latency, GPU use, Intune certificates, remediation log, Orion's slowness / stability / storage predictions, the three Tanium target tables, user profiles); 88 pulled for the fleet, 12 for store PCs only, 11 as counts / names. macOS logs: the Windows event log (`system_events_daily_log`) holds 0 rows for the 39,996 Macs; `device_driver_errors` and `hygiene_checks` 0 Macs; the performance-event, crash, top-process and battery tables hold 37,3xx Macs each and `event_details` (15% sample) 5,653 Macs with network latency, Wi-Fi, app-crash and CPU evidence; no table of `data_oasis_orion_raw_vw` holds a macOS unified log, crash report or kernel panic, so Macs have no log signals in this dataset (other datasets: list them, NEXT_DOWNLOADS item 0). ServiceNow: 22 of 105 fields used; 17 unused fields have a use (department / store, structured resolution type, knowledge article, issue start, reopened, correlation id, contact type, opened by).",
     "source": "`runs/2026-10-24_11f/step3_source_gaps.csv`, `step3_servicenow_fields.csv`, `step3_sources.json`",
     "decision": "Eight items with a clear use written as exact queries into `docs/NEXT_DOWNLOADS.md` (Orion's own predictions, remediation log and targets, disk latency, GPU, device-detail extras, category scores, driver class, ServiceNow Feb-May, plus a metadata query for macOS log tables); none run (no VPN; 403).",
     "reason": "Each has a stated use and a test after download."},
    {"id": "F5", "title": "Every one of the 385,652 fleet PCs (step 4)",
     "q": "What is each fleet PC, and how many device-health tickets does each group have?",
     "why": "About 13,000 PCs were none of Windows desktop / laptop, Mac or virtual machine.",
     "method": "Fleet list (`fleet_pcs.csv.gz`, short host) joined to the registry; hosts without a registry row split by their readings; device-health tickets by the fleet link rule (CI short name for hosts without a registry row), opened 1 Jun - 27 Sep.",
     "result": "In the population 303,299 (3,154 device-health tickets on 2,820 PCs); Macs 39,996 (1,190 on 580 PCs); virtual machines 29,380 (102 on 98); no registry row, first device rows after 27 Sep 11,761 (6; incl. 436 Mac17,8, 368 virtual); other chassis 1,086 (3); not Windows 113 (2); ambiguous names 10 (0); performance rows only 7 (0). Sum 385,652. The ~13,000 are 11,761 + 1,086 + 113 + 10 + 7 = 12,977. Outside the list: 46,421 retired Windows PCs in the population (145 device-health tickets) and 18,609 retired non-registry hosts (10,786 virtual, 6,754 Mac; 50 tickets name them).",
     "source": "`runs/2026-10-24_11f/step4_population.json`, `step4_population.csv`, `step4_population_hosts.csv.gz`",
     "decision": "Macs and retired Macs / others join Prompt 11c2; virtual machines join 11c2 as a candidate segment (F7); other chassis, not-Windows and ambiguous PCs stay out (5 device-health tickets in 17 weeks); the 11,761 new PCs are Windows desktops / laptops that the registry (built on W31-W39) does not know: the registry must be rebuilt with the serving weeks before every list.",
     "reason": "Counts above; tests in F7."},
    {"id": "F6", "title": "Corrections to Prompt 11c's frame",
     "q": "What do the four errors change, trained with and without?",
     "why": "Prompt 11c's windows, algorithm contest, learning curve and add-ons were run on this frame.",
     "method": "R0 vs B_asfound (W34 tickets missing), C_labels_v5 (v5 labels in W23-W34), C_serial (serial links in W23-W34), C_phys_sat (physical-damage PCs left out in W23-W34), C_purge (Saturday rows whose label window reaches the validation week left out of that fold) and R1 = all four. Controls: leave out W33 / W32 / W33+W34 of fold 1 (same data loss without the leak) and seeds 1 and 2.",
     "result": "Serial links add +0.0393 (4/4, CI [+0.027, +0.051]): the validation truth contains serial-linked positives, so a model that never sees them is worse. Labels v5 +0.0046, physical damage +0.0006, missing W34 tickets +0.0016: inside the noise. Fold-safe windows: fold 1 falls from 0.7789 to 0.7129; leaving out W33 instead gives +0.0133, W32 +0.0072, W33+W34 -0.0486: the drop is the leak, not the data loss; seeds 1 and 2: -0.0543 and -0.0807 on fold 1. R1 vs R0: +0.0204 (3/4, CI [+0.0088, +0.0342]; seeds 1 and 2: +0.0180 and +0.0177). R1's fold AUCs are 0.7741 / 0.7722 / 0.7789 / 0.7954 (mean 0.7801); R0's 0.7789 / 0.7251 / 0.7579 / 0.7771 (mean 0.7597).",
     "source": "`runs/2026-10-24_11f/step5_tests.json`, `step5_controls.json`, `variants/*.json`",
     "decision": "R1 is the reference frame for Prompt 11c2: v5 labels, serial links, physical damage left out, label windows that do not reach the validation week. Every Prompt 11c result trained on `data/examples_11c` (learning curve, windows, algorithm contest, add-ons, list design) must be rerun on R1.",
     "reason": "Errors are corrected, not tested for adoption; the size of each is reported."},
    {"id": "F7", "title": "Judgement calls, trained with and without",
     "q": "Do the exclusions and design choices that remove > 1% of PCs, tickets or cases, or could change a decision, change the score?",
     "why": "Step 5 of the prompt.",
     "method": "Each against R1 on R0's validation rows: virtual machines in; other chassis and OS-unknown in; retired PCs out; clean-PC hold-out 0 (share 0.5 -> 0); every device-health ticket a positive; no text-name links; physical-damage PCs kept; W35-W39 first tickets judged on tickets from 1 Jun; healthy sample salted by week; no W23-W34 rows; known-problem rows out of training.",
     "result": "None switches. Virtual machines in -0.0010 (CI [-0.0075, +0.0059]); inside the 2,743 virtual-machine validation rows (12 device-health) the model trained with them scores 0.824 pooled (fold AUCs 0.749 / 0.999 / 0.905 / 0.880), the model trained without them 0.680 (0.597 / 0.648 / 0.923 / 0.677). Other chassis / OS unknown -0.0026 (112 validation rows, 0 cases: no AUC). Retired out -0.0034; share 0 +0.0009; every device-health ticket +0.0030; physical damage kept -0.0013; tickets from 1 Jun -0.0010; salted sample -0.0065; known-problem rows out -0.0032. No W23-W34 rows -0.0260 (CI [-0.038, -0.015]): the Saturday weeks help. No text-name links -0.0754 (0/4, CI [-0.094, -0.056]) - but text-linked positives are 55-70 of 126-163 validation positives each week and the model is better on them (R1 AUC 0.774 / 0.772 / 0.779 / 0.795 with them, 0.750 / 0.755 / 0.803 / 0.796 without), so part of the loss is that the truth contains cases the no-text model never saw; scored without them J_notext is 0.774 / 0.784 / 0.839 / 0.830.",
     "source": "`runs/2026-10-24_11f/step5_tests.json` (comparisons, posthoc), `variants/J_*.json`",
     "decision": "All current rules kept. Virtual machines join Prompt 11c2 as a candidate segment (no cost to the Windows score; better inside the group, on 12 cases); text-name links stay (but see ASSUMPTIONS section 7).",
     "reason": "The switching rule; groups with data for a model go to 11c2."},
    {"id": "F8", "title": "Window and algorithm on the corrected frame",
     "q": "Do Prompt 11c's long-window and Extra-Trees choices survive on R1?",
     "why": "Prompt 11c's contest used the leaky frame and Random Forest with depth 10 against Extra Trees without a depth limit.",
     "method": "Random Forest depth 10 / unlimited and Extra Trees at 45 and 90 days on R1, scored on the same rows; Extra Trees 90 days on R0.",
     "result": "R1 mean AUC: Random Forest 45 d 0.7801; depth 10, 45 d 0.7773 (-0.0029); Extra Trees 45 d 0.7824 (+0.0022); Random Forest 90 d 0.7843 (+0.0041, CI [-0.0071, +0.0159]); depth 10, 90 d 0.7743 (-0.0100 vs unlimited 90 d, CI [-0.0199, -0.0010]); Extra Trees 90 d 0.7885 (+0.0083 vs Random Forest 45 d, CI [-0.0013, +0.0184], 3/4 folds; +0.0042 vs unlimited Random Forest 90 d). On R0 Extra Trees 90 d scores 0.838 on fold 1 (0.779 on R1): the leak flatters long windows.",
     "source": "`runs/2026-10-24_11f/step5_tests.json`, `step5_window_vs_r1.json`",
     "decision": "Prompt 11c's +0.022 for 90 days / Extra Trees is not reproduced: on the corrected frame the gain is +0.008 with an interval that includes 0, and 'Extra Trees beats Random Forest' is mostly the depth-10 limit. Prompt 11c2 must re-run its window and algorithm contests on R1 with a depth-unlimited forest.",
     "reason": "Corrected frame; the switching rule is met only marginally (mean +0.0083, 3/4) and the interval includes 0."},
    {"id": "F9", "title": "Do the add-on inputs Prompt 11c kept still pass?",
     "q": "Prompt 11e's frame carries the caller link in its labels, and Prompt 11c's driver / app flags are joined on the example's own week (up to 6 days after the window end). Do the inputs still pass without those?",
     "why": "Two flaws in the inputs that Prompt 11c2 will use.",
     "method": "Prompt 11e's base frame with caller-free labels (data/examples_v6: identical rows, 38,410) and the flags joined on the last full week before the window end; add-on rule; same for 11e's top 25 extras without the AD domain.",
     "result": "Driver + app top-100 flags: caller labels, same week +0.0217 (4/4, kept; reproduces Prompt 11c's number); caller labels, safe week +0.0195 (4/4, not kept); caller-free labels, same week +0.0261, safe week +0.0221 (4/4, kept). 7C top 25 without the domain: caller labels +0.0254, caller-free +0.0250 (4/4, kept).",
     "source": "`runs/2026-10-24_11f/addon_recheck/addon_recheck.json`",
     "decision": "Both input sets stay for Prompt 11c2, with the flags joined on the last full week before the window end and caller-free labels.",
     "reason": "Both pass the +0.02 rule once the leaks are removed (the safe-week gain on caller-free labels is +0.0221)."},
]

ASSUMPTIONS_INTRO = ("*Prompt 11f (24 Oct 2026). Every exclusion, filter and fixed number of the fleet early warning, what it removes, why, and how it "
                     "was decided: **tested** (with the result) or **judgement** (with the reason). Built from the audit scripts "
                     "`scripts/p11f_*.py`; all counts are W23-W39 (tickets opened 1 Jun - 27 Sep) unless stated; W40-W43 were never read. "
                     "Fixed numbers: `docs/thesis/PARAMETERS.md`. Source gaps and the VPN download list: `docs/NEXT_DOWNLOADS.md`.*")

CHANGES = [
    "- **W34 tickets restored** to the ticket store (100,605 tickets, 12,172 device-health v5; labels and fleet links rebuilt; old files in `runs/2026-10-24_11f/replaced/`).",
    "- **Caller links no longer read** by `store.tickets_v5` (new `FLEET_LINK_KINDS`: full name, short name, serial, text name). The 273,183 caller rows stay in `data/fleet/ticket_links.parquet`.",
    "- **Reference frame R1** for Prompt 11c2 (v5 labels, serial links, physical damage left out, fold-safe label windows): +0.0204 over Prompt 11c's frame on the same validation rows.",
    "- Frozen models, raw files, tuning archives and hand labels untouched. Note: `data/tickets` now holds tickets back to 1 Jun, so rebuilding the v6 examples with `run_all.py` no longer reproduces the frozen v6 examples (their 'first device-health ticket' ignored tickets before 23 Aug); the frozen v6 model and its stamp are unaffected.",
]

EXTRA_LEDGER = [
    ["T1", "examples (Saturday design)", "`runs/2026-10-24_11f/step5_tests.json` (B_asfound)", "Prompt 11c's frame without the W34 tickets", "248 device-health cases (101 / 125 / 22 in W32 / W33 / W34)", "omission", "tested", "+0.0016 (2/4, CI [-0.008, +0.011]): inside the noise"],
    ["T2", "examples", "R1 vs R0", "v5 labels + serial links + physical damage left out + fold-safe windows", "-", "errors", "tested", "+0.0204 (3/4, CI [+0.009, +0.034]); serial links +0.0393"],
    ["T3", "population", "J_vm / J_other / J_retired_out", "virtual machines, other chassis, retired PCs in or out", "29,380 / 1,199 / 46,421 PCs", "D10 / design", "tested", "-0.0010 / -0.0026 / -0.0034: kept as they are"],
    ["T4", "examples", "J_share0 / J_allDH / J_salt / J_nosat / J_known_out", "hold-out share, one example per PC, sample salt, W23-W34 rows, known-problem rows", "-", "design", "tested", "+0.0009 / +0.0030 / -0.0065 / -0.0260 / -0.0032: none switches"],
    ["T5", "links / labels", "J_notext / J_phys_kept / J_v6from_jun", "text-name links, physical damage, ticket history from 1 Jun", "-", "rule", "tested", "-0.0754 / -0.0013 / -0.0010"],
]

POPULATION_INTRO = ("The fleet list (385,652 hosts with core readings 27 Jul - 21 Oct) in groups; device-health tickets (v5 labels, opened 1 Jun - 27 Sep) are those "
                    "linked by the fleet rule (full name, short name, serial, text name); for hosts without a registry row, tickets whose CI short name "
                    "equals the host. `step4_population_hosts.csv.gz` has one row per host.")

GROUPS = {
    "in": ("Windows desktops / laptops of the store chassis types", "yes (the population)"),
    "Mac": ("Apple Macs (macOS)", "yes, as its own model: Prompt 11c2 (1,190 device-health tickets on 580 PCs, 3.0 per 100 PCs against 1.0 for Windows)"),
    "virtual machine": ("is_virtual = Yes", "candidate segment: Prompt 11c2 (adds no cost to the Windows score; 0.82 vs 0.68 inside the group on 12 cases)"),
    "chassis type not among store PCs": ("Windows PCs with Detachable, Low Profile Desktop, Tower, Tablet, docking variants or sensor-error chassis", "no: 3 device-health tickets in 17 weeks"),
    "not Windows": ("OS unknown (sensor errors, '[no results]')", "no: 2 tickets"),
    "ambiguous name (case variants with disjoint serials)": ("two machines under one name", "no: 10 PCs, 0 tickets"),
    "not in registry: device rows only after 27 Sep (new PC)": ("first device rows after 27 Sep (W40-W43 arrivals), mostly Windows desktops / notebooks", "yes: serving gap - the registry must be rebuilt with the serving weeks (436 are Mac17,8, 368 virtual: to 11c2)"),
    "not in registry: performance rows only (no device-detail day)": ("7 hosts with performance rows and no device row", "no"),
}

TESTS_INTRO = ("All twenty-four frames, one row each. Gains are on R0's validation rows against the variant's base (R0 for corrections, R1 for judgement calls, the "
               "Random Forest of the same span for the window checks). The bootstrap interval is of the mean over the four folds.")

TESTS_AFTER = [
    "",
    "Controls: leaving W33 out of fold 1 (+0.0133 on that fold), W32 (+0.0072) or W33 + W34 (-0.0486) separate the leak from the data loss; seeds 1 and 2 give the same signs (`step5_controls.json`).",
    "",
    "Add-on inputs on the corrected labels and the leak-free week join: `addon_recheck.json` (driver / app flags +0.0221 4/4 kept; 7C top 25 without the domain +0.0250 4/4 kept).",
    "",
]

REMAINING = [
    "1. **Text-name links** (30% of the linked device-health tickets; 40-44% of validation positives): precision 50/50 on already-linked tickets, and the model is better on them (AUC 0.774 vs 0.750). Test: a blind hand check of 100 text-linked device-health tickets for whether the PC named is the failing one, then train with only the confirmed ones.",
    "2. **97.7% of device-health tickets link to no PC.** 104,152 name non-PC items; 90,912 name no CI and carry a serial that is junk or not in the fleet (possibly PCs). Test: link by ticket department / site to the PC's site (NEXT_DOWNLOADS item 4: gateway, tags) and hand-check 100 links; needs the download.",
    "3. **Window 45 vs 90 days and Extra Trees vs Random Forest** (R1: +0.0083, CI [-0.001, +0.018]): not decided. Test: Prompt 11c2 reruns the contests on R1 with an unlimited forest and more seeds.",
    "4. **Virtual machines** (102 device-health tickets, 12 in validation): better inside the group when trained with it, on 12 cases. Test: one more month of tickets or the Feb-May tickets (NEXT_DOWNLOADS item 7).",
    "5. **Chassis rule (>= 20 store PCs)**: removes 1,086 PCs and 3 cases; no validation cases (112 rows, 0 positives). Cannot be tested with the cases there are.",
    "6. **15% hash sample** of application performance and event details; **event-log filter** (Critical / Error / Warning on System, Application, Storage, Kernel) and the fleet_agg groups; **top-1 user per week**: set to fit disk or time. Test: needs a new pull of the full tables (hundreds of GB: ask first).",
    "7. **Label accuracy**: the 300-ticket hand check (`docs/thesis/hand_check/`) is still open; every device-health number rests on keyword labels.",
    "8. **ServiceNow `DATE_FILTER` default** is still 'Last 60 days' in `configs/servicenow.yaml`; every day 1 Jun - 21 Oct was recounted against the API and one short day re-pulled, and the W34 store gap is fixed, but a future pull with the default would cut old days short. Test: set it to 365 and recount (cheap, needs VPN).",
    "9. **Registry built on W31-W39**: group = the PC's last profile (4,516 PCs changed group within W31-W39, 18 between Mac and another group), PCs first seen later are unknown (11,761). Test: rebuild with the serving weeks and compare lists.",
    "10. **List design** (weekly 50, High 10 / Elevated 40, Monday, 14 days), **disk-full 90%**, PSI bands, ECE alarm: chosen on 4 lists with 5 hits or by convention. Test: weekly lists over the next weeks (live).",
    "11. **Sample salt** of the Saturday healthy sample is the same every week (-0.0065 when salted by week: kept), **50 healthy per case** (tested 20-167), **Saturday as the reference day**: not tested against other weekdays. Test: Wednesday / Monday reference days on R1 (one run each).",
    "12. **Prompt 11c results trained on `data/examples_11c`** (learning curve, windows, algorithm contest, add-ons, list design) are not yet rerun on R1. Test: Prompt 11c2.",
]

SOURCES = "See Prompt 11f study F4 and `runs/2026-10-24_11f/step3_source_gaps.csv` (every column with what it holds, its use and a take / no reason)."
try:
    _g = pd.read_csv(RUN / "step3_source_gaps.csv")
    _t = _g[_g["take"].astype(str).str.startswith("take")]
    _lines = ["| table.column | what it holds | likely use | decision |", "|---|---|---|---|"]
    for r in _t.itertuples():
        _lines.append(f"| {r.table}.{r.column} | {str(r.what_it_holds)[:110]} | {str(r.likely_use)[:110]} | {r.take} |")
    SOURCES = ("269 of 380 Orion catalog columns were never pulled; 11 of 28 tables entirely. macOS logs: none in `data_oasis_orion_raw_vw` "
               "(the Windows event log holds no row for any of the 39,996 Macs). The columns with a clear use (written as exact queries into "
               "`docs/NEXT_DOWNLOADS.md`):\n\n" + "\n".join(_lines) + "\n\nServiceNow: 22 of 105 stored fields are used; 17 unused fields have a use "
               "(see `step3_servicenow_fields.csv`). The full list with the reason for every column: `runs/2026-10-24_11f/step3_source_gaps.csv`.")
except Exception:                                    # noqa: BLE001
    pass

DECISIONS = [
    ("F1", "**W34 tickets restored to the ticket store** (100,605 tickets); Prompt 11c's frame had 248 device-health cases fewer in W32-W34", "the raw file was complete but the 24 Oct history build never wrote W34; found by the weekly ticket count", "`runs/2026-10-24_11f/fix_w34_tickets.json`"),
    ("F2", "**Fleet ticket loader reads only full name / short name / serial / text name** (`FLEET_LINK_KINDS`); caller rows stay in the file", "Prompt 11c dropped the caller link; `store.tickets_v5` still mapped all 273,183 caller links", "`src/orion_ew/data/store.py`"),
    ("F3", "**Reference frame R1 for Prompt 11c2**: v5 labels, serial links, physical damage left out, label windows that do not reach the validation week (+0.0204 over R0, CI [+0.009, +0.034])", "Prompt 11c's W23-W34 rows used v4 labels and no serial links, and their 14-day windows overlap the validation week (82 of 157 W36 positives are also training labels; fold 1 falls 0.7789 -> 0.7129 when they are left out, and leaving a clean week out instead raises it)", "`runs/2026-10-24_11f/step5_tests.json`, `step5_controls.json`"),
    ("F4", "**Prompt 11c's window and algorithm choices are not established**: on R1 Extra Trees 90 d is +0.0083 over Random Forest 45 d (CI [-0.001, +0.018]); the depth-10 forest of the contest explains most of 'Extra Trees wins'. Prompt 11c2 reruns them on R1", "leaky fold 1 and the depth-10 / unlimited mismatch", "`runs/2026-10-24_11f/step5_window_vs_r1.json`"),
    ("F5", "**All judgement calls kept** (virtual machines, other chassis, retired PCs, clean hold-out 0.5, one example per PC, tickets from 23 Aug, physical damage, known-problem rows, sample salt, text-name links): none passes the switching rule on R1", "mean gains -0.0065 to +0.0030; no W23-W34 rows -0.0260 and no text links -0.0754 are worse", "`step5_tests.json`"),
    ("F6", "**Groups for Prompt 11c2 with the Macs (39,996 PCs, 1,190 tickets): retired Macs / others (18,609 hosts, 6,754 Mac), virtual machines as a candidate segment (29,380 PCs, 102 tickets)**; other chassis, not-Windows and ambiguous PCs (1,209 PCs, 5 tickets) stay out; the 11,761 PCs first seen after 27 Sep need a registry rebuild", "case counts per group", "`runs/2026-10-24_11f/step4_population.json`"),
    ("F7", "**Add-on inputs stay** (driver / app top-100 flags, 7C top 25 without the domain) with caller-free labels and the flags joined on the last full week before the window end: +0.0221 and +0.0250, 4/4", "both pass the +0.02 rule after removing the caller labels and the 6-day look-ahead of the week join (the old join gave +0.0261)", "`runs/2026-10-24_11f/addon_recheck/addon_recheck.json`"),
    ("F8", "**No macOS log tables exist in `data_oasis_orion_raw_vw`**; Macs have the performance-event, crash, top-process and battery tables only; a metadata query for other datasets is in NEXT_DOWNLOADS", "catalogue and W35 raw files", "`runs/2026-10-24_11f/step3_sources.json`"),
    ("F9", "**Eight downloads with a clear use written as exact queries** into `docs/NEXT_DOWNLOADS.md`, for one short VPN prompt; each is tested after the download", "step 3", "`docs/NEXT_DOWNLOADS.md`"),
    ("F10", "**Prompt D's catalog queries scanned 9,406 GB ($58.79) against about $16 approved, because LIMIT on unpartitioned views still scans whole columns; any later VPN prompt must stop and ask before a query over 200 GB and read samples with the free table preview**", "Prompt D's query log: step 4 billed 9,406.35 GB (whole prompt 9,538.8 GB)", "`runs/2026-10-24_D/query_log.csv`, `docs/NEXT_DOWNLOADS.md`"),
    ("F11", "**Parameters register** `docs/thesis/PARAMETERS.md` (867 values: 73 tested, 51 judgement) and **assumptions** `docs/thesis/ASSUMPTIONS.md` written; Prompt 14 checks them", "requested", "`runs/2026-10-24_11f/step2_parameters.csv`"),
]

_V = {"F6": ["R0", "B_asfound", "C_labels_v5", "C_serial", "C_phys_sat", "C_purge", "R1", "K_drop_W33_fold1", "K_drop_W32_fold1",
             "K_drop_W33_W34_fold1", "R0_seed1", "C_purge_seed1", "R1_seed1", "R0_seed2", "C_purge_seed2", "R1_seed2"],
      "F7": ["R1", "J_vm", "J_other", "J_retired_out", "J_share0", "J_allDH", "J_notext", "J_phys_kept", "J_v6from_jun", "J_salt",
             "J_nosat", "J_known_out"],
      "F8": ["R1", "M_rf10_45", "M_et_45", "M_rf_90", "M_rf10_90", "M_et_90", "M_et_90_R0"]}
for _s in STUDIES:
    if _s["id"] in _V:
        _s["variants"] = _V[_s["id"]]
