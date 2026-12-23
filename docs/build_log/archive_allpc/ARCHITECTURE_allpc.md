# Orion Early Warning: architecture

Written 1 Nov 2026 (step 22d, `build_log/ALLPC_V1.md`). Company data only. This file replaces the deleted `ARCHITECTURE_PLAN.txt` and `architecture_diagram.html` as the short description of how the system is built. The system is for **PCs**, not for one operating system: stage 1 scores every PC that users work on with one model and ranks them in one weekly list. Numbers in this file are the validation weeks W32-W36 (8 Aug to 5 Sep 2026); the test weeks W37-W41 and the live weeks W42-W43 are not used.

```
Orion daily tables (every table, every PC type)        registry, ticket history
            |                                                   |
            v                                                   v
  ONE input builder  ----------------------------------->  PC type is an input
  (43-day window ending the day before the Saturday;
   an input a PC type does not report is missing)
            |
            v
  ONE model per issue (8 issues, XGBoost, step-16 setting)  -- trained on all PCs, W22-W31
            |
            v
  ONE calibration (isotonic, W28-W31, all PCs together)
            |
            v
  ONE weekly list: all PCs ranked by calibrated chance, per-issue budgets (a share of ALL eligible PCs)
            |
            v
  alert tiers (T technician / A automatic / R review)  ->  stage 2: what to do
```

## Stage 1: the early warning (one system for all PCs)

**Population.** Every active PC users work on: Windows physical PCs, Macs and virtual machines (`allpc_v1`: variant P2, Windows + Macs + virtual machines, is the delivered design in `configs/improvements.yaml`, entry `I8`, mode `all_pcs`, enabled; P1 is the same without virtual machines). A PC gets a row for a Saturday when it has 7 or more days with readings in the 43-day window that ends the day before; the label is a ticket of one of the 8 issues opened in [Saturday, Saturday + 7 days); an issue the PC already has open is never offered. A PC with a weak signal is ranked low, not left out.

**One input builder.** `src/ew/frame_v3b/` (readings, profile, history, presence) with `src/ew/improve/i8_mac/allpc_frame.py` (the unified layout). Every input of every table is computed for any PC by the same code: 13 telemetry readings x 9 summaries, the D3 events, the Windows system events, battery, disk health, performance summary, Wi-Fi, network adapters, DHCP, application crashes, top processes, application performance, driver errors, GPU, performance events, the change counts, the profile (model, maker, chassis, role, operating system, days since first seen, RAM, battery flag), the ticket history and the presence of the 100 most common applications and drivers. **An input a PC type does not produce is missing** (a Mac has no Windows event log, hygiene, DHCP, GPU or driver rows; a virtual machine has no battery): it is left missing, never filled with another type's value. **The PC type is one more input** (`pf_platform__mac`, `pf_platform__vm`), and the Apple model and the Mac-only readings (performance categories, memory pressure) exist only where a Mac reports them.

**One model per issue.** XGBoost (learning rate 0.03, depth 3, 200 trees, positive weight = healthy rows / case rows), one binary model for each of the 8 issues (Slow / unresponsive, Freezing / hanging, Crash / blue screen / restart, Boot / power, Disk space / storage, Driver reinstall, Wi-Fi, Battery / charger), trained on the rows of all PC types together (weeks W22-W31, 20 healthy rows per case). Inputs that are structurally missing for one PC type are left to XGBoost as missing; the median imputer fills the others.

**One calibration, one list.** Isotonic regression per issue on the out-of-fold scores of W28-W31, all PC types together. The weekly Saturday list ranks all PCs by calibrated chance with the per-issue budgets of step 21b (the budget of each issue comes from the training-week yield; budgets are a share of **all** eligible PCs: 0.25%, 1%, 5%). There is **no platform split and no platform quota**: a PC type that catches fewer tickets per alert simply gets fewer places. Per-platform numbers appear in the reports only as breakdown rows, like the per-issue rows, never as separate systems.

**Alert tiers.** `configs/alert_tiers.yaml`: T (technician), A (automatic action), R (review) by issue and budget, applied to the one list.

**Seed spread.** One seed gives the lists; the spread of 5 seeds (BASE: 1,145-1,165 tickets named in the top 3, 244-277 caught at 1%, 462-494 at 5% on the Windows tickets) is the yardstick for any claim of a gain or a loss.

## Stage 2: what to do with an alert or a ticket (unchanged)

- Fix type and support team for an issue: the knowledge graph (fix types from the close notes, the team) with the learned ranker and PageRank (steps 19-21).
- Triage at ticket time (switch `I1`): the team and the fix type from what is known when the ticket opens (text, PC profile, readings of the 7 days before, past tickets).
- Reasons: per-issue explanations and the SHAP view of the alert (`explain_v1`); the problems-fixed report (switch `I7`).
- Dashboard: view-only Streamlit app (`src/ew/dashboard/`), PCs shown as "PC <rank>".

## Where things are

| what | where |
|---|---|
| input builder, rows, labels | `src/ew/frame_v3b/`, `src/ew/improve/i8_mac/allpc_frame.py` |
| model, calibration, lists | `src/ew/direct/`, `src/ew/improve/` (pipeline, lists), `src/ew/improve/i8_mac/allpc_run.py` |
| switches | `configs/improvements.yaml` (I1 triage, I7 report, I8 all PCs), `docs/build_log/IMPROVEMENTS.md` |
| results of this step | `reports/allpc_v1/`, `docs/build_log/ALLPC_V1.md` |
| earlier steps | `docs/build_log/` (DIRECT_V1, IMPROVE_V2, MAC_V1, MAC_SIGNALS_V1, ...) |
