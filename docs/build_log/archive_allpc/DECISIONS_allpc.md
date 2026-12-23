# DECISIONS: all-PC section (moved from docs/DECISIONS.md in step 20-D)

## 2 Nov 2026: the ALL-PC system and the new split (owner decisions)

Added on 2 Nov 2026 for contest `allpc_compare_v1` (`docs/build_log/ALLPC_COMPARE_V1.md`). Nothing above this line was deleted or changed; where a decision below touches an earlier one, it supersedes it for stage 1. Machine-readable copies: `configs/issues_allpc.yaml`, `configs/split_allpc.yaml`, rules `docs/eda/issues/scripts/issue_rules_allpc.py`.

**2N-A. One system for ALL PCs.** Windows, Mac and virtual machines are one population, one input builder (an input a PC type does not report is missing; the PC type is an input), one model per issue, one ranking. The alert budget is a share of ALL eligible PCs; there is no quota per PC type. PC type appears only as a breakdown row (like issues). Supersedes the Windows-only scope of the first analysis (ALLPC_EDA_V1.md section 0) and fixes the open question of ALLPC_V1.md section 5 (budgets are shares of all eligible PCs).

**2N-B. Eleven issues.** In this order (also the order in which a ticket is counted once): Slow / unresponsive, Driver reinstall, Component failure, Windows OS issue, Crash / blue screen / restart, Disk space / storage, Freezing / hanging, Wi-Fi, Boot / power, Battery / charger, Network connectivity. Left out: Monitor, peripherals, whole-unit replacement, PC offline, Memory (RAM), templates. Supersedes 28A (8 issues, 7 excluded).

**2N-C. Issue rules.** The current rules plus the fixes C1-C10 of `configs/issue_rules_proposal.yaml`, as a NEW file `issue_rules_allpc.py`; `issue_rules.py` is not edited.

**2N-D. Links.** Full name, serial and name in the text; the short-name rule is dropped (it tied 5,149 tickets to 3 PCs).

**2N-E. Population and filters.** Windows, Mac and VM PCs in use; dropped: tickets with no PC, conflicting links, no reading before the ticket, retired or unknown PCs; a row needs 7+ reading days in the input window; an issue the PC has open is never offered; the 15 bulk-closed Freezing tickets (group OPS - PS - Learning, opened 14-26 Aug, resolved 6-8 Oct) are out.

**2N-F. Split.** Development W22-W37 (Saturdays 30 May - 12 Sep). Rolling folds: fold 1 train W22-W27 / check W28-W31; fold 2 train W22-W31 / check W32-W34; fold 3 train W22-W34 / check W35-W37. Final model: train W22-W33, calibration W34-W37. Final test W38-W42 (Saturdays 19 Sep - 17 Oct), used in step 22 only. W43 and later dropped. W05-W21 is history only. Tickets are counted by the alert's Saturday-to-Friday week, as the labels are. Supersedes 28C (train W22-W31, validation W32-W36, test W37-W41, live W42-W43); the project guards `weeks.locked_test` (W37-W41) and `folds.locked_test_weeks` in the old YAMLs are NOT changed here: the new code does not use them and never reads a reading after Fri 18 Sep.

**2N-G. Hours and intervals.** One hours number: resolved minus opened as recorded, uncapped; every hours figure is shown with its ticket count and median hours; tickets with no resolved time are counted and have no hours. Intervals: 1,000 resamples of PCs, paired.

**2N-H. Choosing stage-1 settings.** Settings are chosen on the rolling folds: score = tickets named correctly in the top 3 (and caught on the 1% list) on each fold's check weeks, averaged over the 3 folds; calibration inside a fold uses out-of-fold scores of its last 4 training weeks; large grids by successive halving; the current choice is kept unless another beats it beyond the seed spread with a pooled paired interval above zero.

