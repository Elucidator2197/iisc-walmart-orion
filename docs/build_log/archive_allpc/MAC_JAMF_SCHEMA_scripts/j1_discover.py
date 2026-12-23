"""J1: find the three groups of tables by their table names. Free API calls only (list_datasets, list_tables): no query is run, no row is read.
The dataset names go to the scratch folder (results/mac_jamf_schema/_tmp/, deleted at the end); the console shows roles, counts and table names, never a project or dataset name.
Run from the project root: .venv/bin/python -I -B docs/build_log/MAC_JAMF_SCHEMA_scripts/j1_discover.py"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jbq  # noqa: E402

ROLES = {
    "device_management": ("device-management dataset", "prod", [
        "alm_hardware_detail", "entraid_devices", "intune_autopilot_devices", "intune_autopilot_devices_hist", "intune_autopilot_events", "intune_managed_device_detail",
        "jamf_app_version_compliance", "jamf_applications", "jamf_device_data", "jamf_patch_releases", "jamf_software_data_catalog",
        "sccm_device_affinity", "sccm_device_data", "sccm_installed_software"]),
    "mac_engineering": ("Mac engineering dataset", "query", [
        "Slack_Info", "Slack_Info1", "active_macs", "app_performance", "cascade_data", "cpu_events", "daily_device_detail", "daily_event_details", "daily_performance_detail",
        "full_outer_join", "jamf_data_lake", "jamf_data_lookup", "jamf_data_mar26", "mac_application_reporting", "mac_os_adoption", "performance_data", "slack_info2",
        "testing_2", "testing_table", "testing_table_1"]),
    "mac_app_install": ("Mac app-install dataset", "query", [
        "first_seen_test", "mac_compliance_trends", "mac_daily_application_info", "mac_historical_application_info", "mac_hitorical_application_info",
        "slack_0220", "slack_4_48_95", "slack_info"]),
}
# first pass: only datasets whose own name looks related (fewer personal datasets are opened); second pass: the rest, only for a role not yet found
LIKELY = re.compile(r"mac|jamf|intune|sccm|device|endpoint|slack|app|cascade|cpu|perf|install|compliance|inventory|software|asset|alm|entra|autopilot|apple|osx|engineering", re.I)

s = jbq.settings()
prod = s["dataset"].split(".")[0]
qry = s["project"]
jbq.register_names(prod, qry, s["dataset"])
c = jbq.client()
projects = {"prod": prod, "query": qry}

datasets = {}
for key, proj in projects.items():
    try:
        datasets[key] = sorted(d.dataset_id for d in c.list_datasets(project=proj, max_results=2000))
    except Exception as e:      # noqa: BLE001
        print(f"list_datasets ({key} project) failed: {type(e).__name__}: {jbq.scrub(e)[:300]}")
        datasets[key] = []
    jbq.register_names(*datasets[key])
print({k: len(v) for k, v in datasets.items()}, "datasets listed (production project, query project)")

jbq.TMP.mkdir(parents=True, exist_ok=True)
jbq.DATASETS_TXT.write_text("\n".join(sorted({d for v in datasets.values() for d in v})) + "\n", encoding="utf-8")

tables_cache = {}
unreadable = 0


def tables_of(key: str, ds: str):
    """Table ids of one dataset (free API call), cached; None if the listing is refused."""
    global unreadable
    k = (key, ds)
    if k not in tables_cache:
        try:
            tables_cache[k] = [t.table_id for t in c.list_tables(f"{projects[key]}.{ds}", max_results=3000)]
        except Exception:       # noqa: BLE001
            tables_cache[k] = None
            unreadable += 1
    return tables_cache[k]


def score(found, expected):
    f, e = {t.lower() for t in found}, {t.lower() for t in expected}
    return len(f & e) / len(e), len(f - e)


found = {}
for pass_no in (1, 2):
    for role, (label, home, expected) in ROLES.items():
        if role in found:
            continue
        best = None
        for key in ([home] + [k for k in projects if k != home]):
            for ds in datasets[key]:
                if pass_no == 1 and not LIKELY.search(ds):
                    continue
                if pass_no == 2 and (key, ds) in tables_cache and tables_cache[(key, ds)] is None:
                    continue
                t = tables_of(key, ds)
                if not t:
                    continue
                ov, extra = score(t, expected)
                if ov >= 0.75 and (best is None or (ov, -extra) > (best[0], -best[1])):
                    best = (ov, extra, key, ds, t)
        if best and best[0] >= 0.99:
            found[role] = best
        elif best and pass_no == 2:
            found[role] = best
    if len(found) == len(ROLES):
        break

print(f"table listings opened: {len(tables_cache)} datasets ({unreadable} refused)")
out = {}
for role, (label, home, expected) in ROLES.items():
    if role not in found:
        print(f"{label}: NOT FOUND")
        continue
    ov, extra, key, ds, t = found[role]
    missing = sorted(set(x.lower() for x in expected) - set(x.lower() for x in t))
    added = sorted(x for x in t if x.lower() not in {y.lower() for y in expected})
    print(f"{label}: found in the {key} project, {len(t)} tables listed ({len(expected)} expected), overlap {ov:.0%}; missing {missing}; new {added}")
    out[role] = {"label": label, "project": projects[key], "dataset": ds, "tables": sorted(t)}
jbq.ROLES_JSON.write_text(json.dumps(out, indent=1), encoding="utf-8")
print(f"roles written to scratch: {len(out)} of {len(ROLES)}")
