# Orion Early Warning: architecture

Trimmed in step 20-D (3 Nov 2026). The file was written on 1 Nov 2026 for the all-PC design; no earlier version exists in any snapshot, so the all-PC parts were removed instead (the full original is `docs/build_log/archive_allpc/ARCHITECTURE_allpc.md`). It is the short description of how the first-round system is built. Company data only. Numbers elsewhere refer to the validation weeks W32-W36; the test and live weeks are not used here.

```
Orion daily tables                                   registry, ticket history
            |                                                   |
            v                                                   v
  input builder (frame_v3b)  ----------------------------->  profile, history, presence
  (43-day window ending the day before the Saturday)
            |
            v
  ONE model per issue (8 issues, XGBoost, step-16 setting)  -- trained on W22-W31
            |
            v
  calibration (isotonic, W28-W31)
            |
            v
  ONE weekly Saturday list for the whole fleet: PCs ranked by their highest calibrated chance
            |
            v
  every alert carries the likely fix and the team  ->  stage 2: what to do
```

## Stage 1: the early warning

**Population.** The PCs that `frame_v3b` makes eligible. A PC gets a row for a Saturday when it has 7 or more days with readings in the 43-day window that ends the day before; the label is a ticket of one of the 8 issues opened in [Saturday, Saturday + 7 days); an issue the PC already has open is never offered. The population is the first-round population (the one the step 15-22b results were measured on); switch `I8` (all PCs) is off.

**Input builder.** `src/ew/frame_v3b/` (readings, profile, history, presence): the telemetry readings with their summaries, the events, system events, battery, disk health, performance summary, Wi-Fi, network adapters, DHCP, application crashes, top processes, application performance, driver errors, GPU, performance events, the change counts, the profile, the ticket history, and the presence of the 100 most common applications and drivers.

**One model per issue.** XGBoost (learning rate 0.03, depth 3, 200 trees, positive weight = healthy rows / case rows), one binary model for each of the 8 issues (Slow / unresponsive, Freezing / hanging, Crash / blue screen / restart, Boot / power, Disk space / storage, Driver reinstall, Wi-Fi, Battery / charger), trained on weeks W22-W31 with 20 healthy rows per case.

**Calibration and list.** Isotonic regression per issue on the out-of-fold scores of W28-W31. The alerts are one weekly Saturday list for the whole fleet: every eligible PC is ranked by its highest calibrated chance over the issues, and the list is cut at a share of the fleet (0.25%, 1%, 5%). Every alert carries the issues in order of chance, the likely fix and the team. There are no tiers and no separate list per issue.

**Seed spread.** One seed gives the lists; the spread of 5 seeds is the yardstick for any claim of a gain or a loss (see `docs/build_log/IMPROVE_V2.md`).

## Stage 2: what to do with an alert or a ticket

- Fix type and support team for an issue: the knowledge graph (fix types from the close notes, the team) with the learned ranker and PageRank (steps 19-21).
- Triage at ticket time (switch `I1`): the team and the fix type from what is known when the ticket opens (text, PC profile, readings of the 7 days before, past tickets).
- Reasons: per-issue explanations and the SHAP view of the alert (`explain_v1`); the problems-fixed report (switch `I7`).
- Dashboard: view-only Streamlit app (`src/ew/dashboard/`), PCs shown as "PC <rank>".

## Where things are

| what | where |
|---|---|
| input builder, rows, labels | `src/ew/frame_v3b/` |
| model, calibration, lists | `src/ew/direct/`, `src/ew/improve/` (pipeline, lists) |
| switches | `configs/improvements.yaml` (I1 triage, I7 report; I8 off), `docs/build_log/IMPROVEMENTS.md` |
| earlier steps | `docs/build_log/` (DIRECT_V1, IMPROVE_V2, ...) |
| the removed all-PC round | `docs/build_log/archive_allpc/` |
