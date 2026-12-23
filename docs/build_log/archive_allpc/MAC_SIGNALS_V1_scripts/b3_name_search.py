"""B3: search the table and column NAMES of the in-scope datasets (metadata files of b2: no data) for the Mac topics of the brief.
Output: reports/mac_signals_v1/b1_name_search.csv  (topic, source label, table, column, how found) and a topic summary printed to the console.
Two of the sandbox datasets carry a personal ID in their name; they appear here only under their label (see b2). Names only; no value.
Run from the project root: .venv/bin/python -I docs/build_log/MAC_SIGNALS_V1_scripts/b3_name_search.py"""

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
import bqx  # noqa: E402

TOPICS = {
    "macOS version and build": r"os_version|os_build|build_number|operating_system|os_name|os_release|macversion|os_system|os_type|os_install|osplatform|osinstall|os_version_number",
    "chip or CPU type (Apple silicon / Intel)": r"cpu|chip|processor|architecture|cores",
    "kernel panics": r"panic|kernel",
    "unexpected shutdowns or restarts": r"shutdown|restart|reboot|unexpected|bugcheck|power_off|uptime|lastreboot",
    "application crashes or hangs": r"crash|hang|not_responding|unresponsive|freeze|app_perf|application_perf|process_name",
    "battery condition and cycle count": r"batter|cycle_count|charge|capacity",
    "disk / APFS free space and SMART": r"apfs|smart|disk|storage|free_space|freespace|volume|latency|bad_block",
    "FileVault, MDM or profile status": r"filevault|encrypt|bitlocker|mdm|profile|enroll|intune|jamf|certificate|compliance|managed|supervis|escrow",
    "software update status": r"update|patch|upgrade|pending|softwareupdate",
    "memory pressure and swap": r"memory|swap|pressure|ram_|_ram|paging|page_",
    "login and boot time": r"login|logon|boot|startup|sign_in|first_seen|last_online|lastseen|firstseen",
    "thermal or CPU throttling": r"thermal|throttl|temperature|temp_|fan|heat|frequency|cpu_speed|speed",
}
ADMIN = {"computer_name", "computer_id", "load_date", "dataproc_processed_ts", "tanium_collected_ts"}

LABELS = ["orion", "tanium_test_1", "tanium_test_2", "tanium_personal", "orion_copy", "orion_test_view", "orion_inventory", "tanium_app_list"]
rows = []
tables_seen = defaultdict(set)
for lab in LABELS:
    p = bqx.RES / f"b2_{lab}_columns.csv"
    if not p.exists():
        continue
    for r in csv.DictReader(open(p, encoding="utf-8")):
        tables_seen[lab].add(r["table_name"])
        low = r["column_name"].lower()
        for topic, pat in TOPICS.items():
            if re.search(pat, low):
                rows.append([topic, lab, r["table_name"], r["column_name"], "column name"])
    # table names
    pt = bqx.RES / f"b2_{lab}_tables.csv"
    for r in csv.DictReader(open(pt, encoding="utf-8")):
        low = r["table_name"].lower()
        for topic, pat in TOPICS.items():
            if re.search(pat, low):
                rows.append([topic, lab, r["table_name"], "", "table name"])

# the snapshot inventory tables repeat the same columns in 8 tables: keep one row per (topic, source, column) with the number of tables
collapsed = {}
for topic, lab, tab, col, how in rows:
    key = (topic, lab, col, how) if lab == "orion_inventory" else (topic, lab, tab, col, how)
    if key in collapsed:
        collapsed[key][2] += 1
        continue
    collapsed[key] = [topic, lab, 1 if lab == "orion_inventory" else None, tab if lab != "orion_inventory" else "(same column in several tables)", col, how]

out = common.OUT / "b1_name_search.csv"
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["topic", "source", "tables_with_it", "table", "column", "found_by"])
    for v in collapsed.values():
        w.writerow(v)
print(f"{len(collapsed)} name matches -> {out.name}")
by = defaultdict(lambda: defaultdict(int))
for v in collapsed.values():
    by[v[0]][v[1]] += 1
for t in TOPICS:
    print(t, dict(by[t]))
