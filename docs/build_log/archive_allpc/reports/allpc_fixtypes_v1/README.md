# reports/allpc_fixtypes_v1

Fix types and support teams in numbers (ALLPC_FIXTYPES_V1; full text `docs/build_log/ALLPC_FIXTYPES_V1.md`, every table also in `tables.md`). Aggregates only: no PC, ticket key, ticket number, user, ticket or close-note text. Fix-type word labels are from KG_V2; team names are shown.

| file | content |
|---|---|
| `table1_funnel.csv` | funnel of the 11-issue tickets to a usable fix label and a usable team: tickets, tickets with hours, hours, median hours per block (history W05-W21, development W22-W37, test W38-W42 = counts only) |
| `table2_per_fix_type.csv` | the 50 fix types: tickets, hours, median hours per block; shares and top 3 issues (history, development, W05-W37 pooled) |
| `table3_spread_per_issue.csv` | per issue (and all 11): tickets with a label, distinct types or teams, top 1 / 3 / 5 share, per block (test: tickets only) |
| `table3_top5_per_issue.csv` | the 5 most common fix types and teams per issue: tickets, share, hours, median hours |
| `table4_validation_windows_round.csv` | Windows round, validation W32-W36 (not all PCs): hit@1, hit@3 and end-to-end right-label counts (tickets, hours) per issue and per fix type (15 largest), for issue popularity (B1), the PC's own history (B3), the ranker without (LTRNOPR) and with (LTR) the graph score, and stage-2 triage (TRI) |
| `table5_inputs.csv` | the counts behind the plain-words summary |
