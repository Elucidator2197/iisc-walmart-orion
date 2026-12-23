"""24-M item 3: writes docs/build_log/M_24M_item3.md from the CSVs in reports/m_24m/ (item3a_*, item3b_*, item3c_*, item3d_*). Run from the project root with .venv/bin/python -I."""
import pandas as pd
from pathlib import Path
R = Path("reports/m_24m")
def md(df, fmt=None):
    df = df.copy(); out = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(("" if (isinstance(x, float) and pd.isna(x)) else (f"{x:,}" if isinstance(x, int) else str(x))) for x in r) + " |")
    return "\n".join(out)
F = pd.read_csv(R / "item3a_families.csv"); L = pd.read_csv(R / "item3a_issue_family_links.csv")
READ = {"cpu_kernel": "performance score, CPU use, CPU kernel time; Orion CPU events (daily and performance-event tables)", "memory": "memory use; system memory events; Orion memory events (both tables)",
        "disk_space": "disk used, free disk; Orion disk-capacity events (both tables)", "disk_health": "disk bad-block share, disk errors, non-compliant checks, SMART errors; Orion disk-latency events (both tables)",
        "restarts_uptime": "uptime, crash count; Orion boot-time, logon-time and system-crash events (both tables)", "app_crash_perf": "application crashes (core count, Orion events, crash table: total, maximum, processes, rows), application performance (CPU, memory, crash counts: maximum, mean, sum, rows) and the daily count of applications changed",
        "orion_winlog": "Orion total events, rows, no-result and other-text counts; Windows system log: 5 level counts, 24 event-number counts, 4 further counts, 2 no-result columns", "battery": "battery cycles, battery health",
        "network": "network latency and outage events (core, Orion, performance events), Wi-Fi signal events; network adapters (adapters, 16 manufacturer counts); DHCP interfaces (total, wired, wireless)", "drivers": "driver errors (error rows, drivers, 7 error-code counts) and the daily count of drivers changed",
        "gpu": "graphics-card utilisation (average, maximum, minimum), sample counts, number of cards, names, periods, rows", "top_processes": "top-process load (maximum, mean, sum, top 1, 3 to 7), processes listed, rows"}
F["readings scored"] = F["family"].map(READ)
fam = F[["label", "readings scored", "tables_scored", "source_columns", "change_series"]].rename(columns={"label": "family", "tables_scored": "tables (source columns in each)", "source_columns": "input columns", "change_series": "change series"})
P = pd.read_csv(R / "item3b_population_by_saturday.csv")
pop = pd.DataFrame({"Saturday": P.saturday, "registry PCs": P.registry_population_pcs, "any telemetry reading in the 7 days before": P.any_telemetry_reading_7d, "any reading in any of the 13 daily tables, 7 days before": P.any_reading_in_any_of_12_tables_7d,
                    "scored (7+ days of readings in the 43 days before)": P.scored_pcs, "scored AND a reading in the 7 days before": P.scored_with_any_table_7d,
                    "share scored of PCs with a reading in the 7 days": (P.share_scored_of_any_table_7d * 100).round(2).astype(str) + "%", "scored with a GPU-table row in the 7 days": P.scored_with_gpu_row_7d, "scored with no reading in the 7 days": P.scored_pcs - P.scored_with_any_table_7d})
osr = pd.read_csv(R / "item3c_os_values_week15.csv"); osr["share"] = (osr["share"] * 100).round(3).astype(str) + "%"
maj = pd.read_csv(R / "item3c_os_major_week15.csv"); maj["share"] = (maj["share"] * 100).round(2).astype(str) + "%"
cl = pd.read_csv(R / "item3c_os_class_week15.csv"); cl["share"] = (cl["share"] * 100).round(2).astype(str) + "%"
ev = pd.read_csv(R / "item3d_system_event_numbers.csv")[["event_id", "source", "level"]].rename(columns={"event_id": "event number", "source": "Windows event source (provider)", "level": "level that wrote most rows"})
rl = pd.read_csv(R / "item3d_role_counts_week15.csv"); rl["share"] = (rl["share"] * 100).round(2).astype(str) + "%"
txt = f"""# M_24M item 3: facts for the method chapter (5 Nov 2026)

Read from code, config and saved tables; the few counts computed here come from the saved registry, the saved eligibility matrix and the daily tables on disk (read only, DuckDB 4 GB, 2 threads, no scoring, no fit, no pull). Aggregates only: no PC name, serial, user, ticket number or ticket text. Scripts: `docs/build_log/M_24M_item3_scripts/` (n3a, n3b, n3c, n3_make_md). CSVs: `reports/m_24m/item3*.csv`.

## a. The 12 reading families of the mixed design, and the 12 issue to family links

Source: `configs/mixed_families.yaml` (the 12 families, each daily source column of the 13 tables in exactly one family; header lines 1-6). Column counts are the listed source columns per family, computed by `n3a_families.py`: **147 source columns in total** (agrees with MIXED_V2.md line 9: 147 columns + 2 change series). "Input columns" = source columns; each family score of mixed_v2 is computed from these columns, not from the 624 frame inputs. Table names are those of `configs/contests/frame_v3b.yaml` (`sources`, lines 55-71).

{md(fam)}

Total: 147 source columns + 2 change series (applications changed per day, drivers changed per day).

**Issue to reading-family links of the knowledge graph (Table 3.7, fixed).** SEEN_IN edges are built from the `issues` list of each family in the same file (`src/ew/kg/graph.py` line 69; edge added at line 172). 12 links; 4 families link to no issue (disk health, app crashes and app performance, graphics card, top processes). The issue numbers are those of `mixed_families.yaml` line 6.

{md(L[["issue_number", "issue", "reading_family"]])}

Per family: CPU and kernel 2 issues (0, 1); Memory 2 (0, 1); Disk space 1 (4); Restarts and uptime 2 (2, 3); Orion events and Windows system log 2 (2, 3); Battery 1 (7); Network 1 (6); Driver errors and driver changes 1 (5). Total 12.

## b. Population on each validation Saturday

Registry population = {int(P.registry_population_pcs.iloc[0]):,} PCs (`in_population` of the fleet registry; `src/ew/direct_daily/eligible.py` `universe()`). **Scored** = a registry PC with readings (a telemetry row) on 7 or more of the 43 days ending the day before the Saturday (`eligible.py` `scorable()`, `MIN_DAYS = 7`, `SPAN = 43`); the saved matrix is `results/final_v1/scores/validation_v2/eligible.npy` (columns = the 5 Saturdays; 1,446,092 PC-Saturdays in all, equal to the sum below). The scoring then reads all 13 daily reading tables including the GPU table, with a missing value where a PC has no row; the GPU table is not an eligibility condition. "Any reading in the 7 days before" = a row in the telemetry table on at least one of the 7 days [Saturday - 7, Saturday - 1] (`readings.npy`); the any-table column adds the other 12 daily reading tables (computed here, `n3b_population.py`).

{md(pop)}

Reading: the scored count is larger than the count with a reading in the last 7 days because a PC is scored on 7 of 43 days of history, not on the last 7 days. The share asked for (scored of the PCs with any reading in the 7 days before) is **{(P.share_scored_of_any_table_7d.min() * 100):.2f}% to {(P.share_scored_of_any_table_7d.max() * 100):.2f}%** over the five Saturdays (telemetry only: {(P.share_scored_of_any_telemetry_7d.min() * 100):.2f}% to {(P.share_scored_of_any_telemetry_7d.max() * 100):.2f}%); the PCs with a reading in the last 7 days that are not scored are {int((P.any_reading_in_any_of_12_tables_7d - P.scored_with_any_table_7d).min()):,} to {int((P.any_reading_in_any_of_12_tables_7d - P.scored_with_any_table_7d).max()):,} per Saturday (fewer than 7 days of readings in 43). Scored PCs with a row in the GPU table in the 7 days before: {int(P.scored_with_gpu_row_7d.min()):,} to {int(P.scored_with_gpu_row_7d.max()):,} (the rest are scored with the GPU inputs missing). Per-table counts: `reports/m_24m/item3b_tables_7d_by_saturday.csv`.

## c. Operating systems of the scored PCs, Saturday 5 Sep 2026 (week 15)

Field: registry `operating_system` (the field behind the 7 `pf_os` inputs; `src/ew/frame_v3b/static.py` lines 29-38 `_os_class` and 56-58). Scored PCs that day: {int(osr.scored_pcs.sum()):,} (equals the 289,018 of the table above). **No scored PC is not Windows** (all {int(osr.scored_pcs.sum()):,} carry a Windows 10 or Windows 11 name). **The field is not missing for any scored PC** (0 missing or empty; 0 missing in the whole registry population of 358,733). {len(osr)} distinct raw values (localised editions appear as separate values).

Major release:

{md(maj)}

Version class used by the model (`pf_os`; Windows 11 Enterprise, 10 Enterprise, 11 Pro, 10 Pro exact names, other 11 or 10 editions, other; the class "other" has 0 scored PCs that day):

{md(cl)}

Raw values (exact registry strings, counts of scored PCs; edition names in other languages are the localised names of Enterprise editions):

{md(osr)}

## d. Definitions

**Role (`pf_role`).** Source: registry `device_role_type`, the role label that the device-management tool reports for the PC (e.g. a standard office PC, a kiosk, or a placeholder for not provided / not available). `static.py` lines 50-55: the 6 most common values of the registry population are kept as separate values, all others are grouped as "other". Number of values: **10 distinct raw values** in the registry population (358,733 PCs); **7 classes** after the top-6-plus-other rule; **6 kept inputs** (`pf_role__*`; the frame dropped 1 of the 7). Counts of the scored PCs on 5 Sep by class (ranked, labels not shown): 

{md(rl)}

(A separate input, `pf_store_pc`, is built from the D3 device-table field `provisioning_role` and is not the role field above.)

**Version class (`pf_os`).** Source: registry `operating_system`, mapped by `_os_class` to **7 classes** (win11_ent, win10_ent, win11_pro, win10_pro, win11_other, win10_other, other); all 7 are kept inputs; 6 of the 7 occur among the scored PCs on 5 Sep (24 distinct raw values in the registry population, {len(osr)} among those scored). In `DATA_DESCRIPTION_V1.md` (lines 25 and 54) this field is called the operating-system version class.

**Orion problem-event categories (vendor names).** The raw Orion event table (`event_details_daily_log`, column `event_category`) and the daily count table (`d3_events`, columns `ev_*`) use 11 categories. Vendor strings, checked on one raw file (`2026-W32/backfill_extra`, distinct values only): Process Network Latency, WiFi Signal, App Crash, CPU, Network Outage, Memory, Disk Capacity, Disk Latency, Boot Time, Logon Time, System Crash. Columns: `ev_process_network_latency`, `ev_wifi_signal`, `ev_app_crash`, `ev_cpu`, `ev_network_outage`, `ev_memory`, `ev_disk_capacity`, `ev_disk_latency`, `ev_boot_time`, `ev_logon_time`, `ev_system_crash`, plus `ev_no_results` (the vendor's "[no results]" rows), `ev_other_text` (error or exception text instead of a category: sensor, collector and performance-error messages) and `ev_rows` (all events of the PC-day): 14 columns (L0.md line 30; DATA_EXPLAINED.md lines 496-498, which counts "12 named" categories: its own total list names 11 plus the two non-category columns). Of the 146 kept inputs of the group Events, 42 come from the daily-event table (`d3_events`) and 104 from the system-event table (`d3_system_events`; DATA_DESCRIPTION_V1.md line 38 gives 42 for the first).

**The 25 system event numbers (`evid_*` columns of `d3_system_events`) with their Windows event source.** Source: `data/_build/event_id_lookup.csv` (EVENT_LOOKUP.md section 3): provider and level that wrote most of the ID's rows. Events 18 and 86 have no message text in any raw file, so no provider is known. 24 of the 25 are kept inputs in the frame (`evid_18` has no row in `inputs_table.csv`); the mixed-design family "Orion events and Windows system log" holds the same 24.

{md(ev)}

## e. Text of the ticket vector for the FAISS fix-type assignment, and the sentence model

**Fix-type assignment (`src/ew/kg_v2/fixtypes.py`, KG_V2.md section 2).** The vector of a ticket is built from **one field only: the close notes** (`close_notes`). Steps: close_notes cleaned by `kg.tickets.clean` (missing, blank or "nan" to missing), runs of white space collapsed to one space, trimmed; a ticket enters when the note has 3 or more characters (`fixtypes.py` lines 39-56). Short description and description are **not** read for the fix type. There is therefore no field order. Tickets: the 8 issues, resolved before 7 Sep 2026 (12,025 with a note of 3 or more characters, KG_V2.md line 21). The 50 centres come from Ward clustering of the unit vectors of the {4359:,} tickets opened W22-W31 and resolved before 8 Aug with a note (KG_V2.md line 23); every ticket with a note then takes its nearest centre by an exact FAISS `IndexFlatIP` search over the 50 centres (inner product of unit vectors = cosine; `fixtypes.py` lines 171-174).

**Sentence model.** `sentence-transformers/all-MiniLM-L6-v2`, run locally from the cache (offline), 384-dimensional vectors, `max_seq_length` 256, batch size 64, vectors normalised to length 1 (`configs/algorithms.yaml` lines 136-140; `src/ew/algos/embedder/minilm.py`).

**For comparison (not the fix-type text).** The text-neighbour vector of kg_v1 (method B4, the 5 nearest past tickets) is built from three fields in this order, joined by " . " when not empty: short description, description, close notes (`src/ew/kg/tickets.py` lines 21 and 57-59; same model, same FAISS index type). The triage text models of 24-K use the opening text instead (not part of item 3).
"""
Path("docs/build_log/M_24M_item3.md").write_text(txt)
print(len(txt))
