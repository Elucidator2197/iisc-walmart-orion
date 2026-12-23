#!/usr/bin/env python3
"""v4 Tier 3 - D1 fresh controls and D4 fleet count for the new weeks (W38-W41).

D1: about 10,000 random Orion devices that report in 14 Sep - 9 Oct, were never pulled before (not in
artifacts/devices.parquet) and never appear in any SNOW pull (by hostname or serial). The 4 core tables over
27 Jul - 9 Oct (the window lookback needs the weeks before 14 Sep) go to data/incoming/fresh_controls/ (filed into data/raw/ by scripts/move_raw_to_store.py --incoming) in the
weekly layout. --ingest parses them into artifacts/fresh/ only: they are never trained on (evaluation only).
D4: distinct Orion devices reporting 14 Sep - 10 Oct (fleet size for the new weeks; same table as fleet_count.sql).
Default = dry run (free). --approved runs it; every query is capped at its dry-run bytes + 10%, and the run stops
if the dry-run total passes --max-usd.
Usage:
  python3 scripts/pull_fresh_controls.py               # dry run
  python3 scripts/pull_fresh_controls.py --approved    # sample + fleet count + pull
  python3 scripts/pull_fresh_controls.py --ingest      # parse the pull into artifacts/fresh/ (no BigQuery)
"""

import argparse
import json
import math
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import pandas as pd  # noqa: E402

from orion_ew.common import config as C  # noqa: E402
from orion_ew.common.config import module_settings as _cfg  # noqa: E402

N_FRESH = _cfg("scripts", "pull_fresh_controls")["N_FRESH"]
ACTIVE = _cfg("scripts", "pull_fresh_controls")["ACTIVE"]
FLEET_WINDOW = _cfg("scripts", "pull_fresh_controls")["FLEET_WINDOW"]
SEED = _cfg("scripts", "pull_fresh_controls")["SEED"]
MIN_FREE_GB = _cfg("scripts", "pull_fresh_controls")["MIN_FREE_GB"]
from orion_ew.data import store as ST  # noqa: E402
FRESH_OUT = ST.incoming() / "fresh_controls"     # new pulls land here; move_raw_to_store.py --incoming files them
# The fixed fresh-control sample (never re-drawn): the store copy if filed, else the incoming one.
HOSTS_CSV = ST.pull_file("fresh_controls", "fresh_hosts.csv")
if not HOSTS_CSV.exists():
    HOSTS_CSV = FRESH_OUT / "fresh_hosts.csv"


def excluded():
    """Every host / serial already pulled or seen in a SNOW ticket."""
    from orion_ew.data.acquire import incident_identity
    hosts, serials, _ = incident_identity()
    hosts = set(hosts)
    hosts |= set(pd.read_parquet(C.DEVICES, columns=["host"])["host"].dropna().astype(str))
    hosts |= set(pd.read_parquet(C.INCIDENTS, columns=["host"])["host"].dropna().astype(str))
    for f in (ST.pull_file("option_a", "resolved_ticket_devices.csv"),
              ST.pull_file("option_a_topup", "resolved_ticket_devices.csv")):
        if f.exists():
            r = pd.read_csv(f)
            hosts |= set(r["host"].dropna().astype(str))
            serials |= set(r["serial"].dropna().astype(str))
    return sorted(h for h in hosts if h), sorted(s for s in serials if s)


def sample_sql(src, host):
    return (f"WITH d AS (SELECT {host} AS host, LOWER(TRIM(serial_number)) AS serial FROM `{src}.device_daily_detail` "
            "WHERE load_date BETWEEN @start AND @end AND computer_name IS NOT NULL), "
            "bad AS (SELECT DISTINCT host FROM d WHERE host IN UNNEST(@xh) OR serial IN UNNEST(@xs)) "
            "SELECT host FROM (SELECT DISTINCT host FROM d WHERE host NOT IN (SELECT host FROM bad)) "
            "ORDER BY FARM_FINGERPRINT(CONCAT(host, @seed)) LIMIT @n")


def fleet_sql(src, host):
    return (f"SELECT COUNT(DISTINCT {host}) AS orion_devices FROM `{src}.device_performance_daily_summary` "
            "WHERE load_date BETWEEN @start AND @end AND computer_name IS NOT NULL")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--approved", action="store_true", help="Run the queries (costs money).")
    ap.add_argument("--ingest", action="store_true", help="Parse the finished pull into artifacts/fresh/.")
    ap.add_argument("--max-usd", type=float, default=1.5, help="Stop if the dry-run total is above this.")
    ap.add_argument("--max-gb", type=float, default=2.0, help="Stop if the pull folder passes this size.")
    a = ap.parse_args()
    if a.ingest:
        return ingest()

    from google.cloud import bigquery
    import pull_option_a as PA
    SOURCE_DATASET = C.cfg("bigquery")["SOURCE_DATASET"]

    free = shutil.disk_usage(ROOT).free / 1e9
    if free < MIN_FREE_GB:
        raise SystemExit(f"only {free:.1f} GB free; need {MIN_FREE_GB} GB")
    client = bigquery.Client(project=PA.QUERY_PROJECT)
    xh, xs = excluded()
    sp = [bigquery.ScalarQueryParameter("start", "STRING", ACTIVE[0]),
          bigquery.ScalarQueryParameter("end", "STRING", ACTIVE[1]),
          bigquery.ArrayQueryParameter("xh", "STRING", xh), bigquery.ArrayQueryParameter("xs", "STRING", xs),
          bigquery.ScalarQueryParameter("seed", "STRING", SEED), bigquery.ScalarQueryParameter("n", "INT64", N_FRESH)]
    fp = [bigquery.ScalarQueryParameter("start", "STRING", FLEET_WINDOW[0]),
          bigquery.ScalarQueryParameter("end", "STRING", FLEET_WINDOW[1])]
    q_sample, q_fleet = sample_sql(SOURCE_DATASET, PA.HOST), fleet_sql(SOURCE_DATASET, PA.HOST)
    scans = {"sample_fresh_devices": PA.dry(client, q_sample, sp), "fleet_count_w38_w41": PA.dry(client, q_fleet, fp)}
    tp = PA.params(hosts=["placeholder"])   # scan size does not depend on the host list (unpartitioned views)
    scans.update({t: PA.dry(client, PA.sql_for(t, False), tp) for t in PA.CORE})
    total = sum(scans.values())
    usd = total / 1e12 * PA.USD_PER_TB
    print(f"Excluded: {len(xh):,} hosts, {len(xs):,} serials | free disk {free:.1f} GB")
    for name, b in scans.items():
        print(f"  {name:<44} {b / 1e9:9.2f} GB  ${b / 1e12 * PA.USD_PER_TB:6.3f}")
    print(f"  {'TOTAL':<44} {total / 1e9:9.2f} GB  ${usd:6.3f} (list price ${PA.USD_PER_TB}/TB)")
    if not a.approved:
        print("Dry run only. Nothing was pulled or billed.")
        return
    if usd > a.max_usd:
        raise SystemExit(f"dry-run cost ${usd:.2f} is above --max-usd {a.max_usd}; not run")

    FRESH_OUT.mkdir(parents=True, exist_ok=True)
    C.FRESH.mkdir(parents=True, exist_ok=True)
    cap = lambda b: int(math.ceil(b * 1.1)) + 10**7  # noqa: E731
    if not C.FLEET_COUNT_NEW_WEEKS.exists():
        cfg = bigquery.QueryJobConfig(query_parameters=fp, maximum_bytes_billed=cap(scans["fleet_count_w38_w41"]))
        n = list(client.query(q_fleet, job_config=cfg).result())[0]["orion_devices"]
        C.FLEET_COUNT_NEW_WEEKS.write_text(json.dumps({"window": FLEET_WINDOW, "orion_devices": int(n),
                                                       "table": "device_performance_daily_summary"}, indent=2))
    print(f"D4 fleet count {FLEET_WINDOW[0]}..{FLEET_WINDOW[1]}: "
          f"{json.loads(C.FLEET_COUNT_NEW_WEEKS.read_text())['orion_devices']:,} devices")
    if not HOSTS_CSV.exists():
        cfg = bigquery.QueryJobConfig(query_parameters=sp, maximum_bytes_billed=cap(scans["sample_fresh_devices"]))
        hosts = [r["host"] for r in client.query(q_sample, job_config=cfg).result()]
        pd.DataFrame({"host": hosts}).to_csv(HOSTS_CSV, index=False)
    hosts = pd.read_csv(HOSTS_CSV)["host"].astype(str).tolist()
    clash = set(hosts) & set(xh)
    if clash:
        raise SystemExit(f"{len(clash)} sampled hosts are not fresh; check the exclusion")
    print(f"D1 fresh devices sampled: {len(hosts):,}")
    PA.OUT = FRESH_OUT
    hp = PA.params(hosts=hosts)
    for t in PA.CORE:
        PA.pull(client, t, PA.sql_for(t, False), hp, scans[t], a.max_gb)
    print(f"Done. Fresh pull folder {PA.folder_gb():.2f} GB at {FRESH_OUT.relative_to(ROOT)}; file it into the store "
          "with scripts/move_raw_to_store.py --incoming")


def ingest():
    from orion_ew.data import ingest as I
    core = ["device_performance_daily_summary", "device_daily_detail", "device_performance_event_daily_summary",
            "application_crash_daily_log"]
    missing = [t for t in core if not ST.pull_complete("fresh_controls", t)]
    if missing:
        raise SystemExit(f"pull not finished: {', '.join(missing)}")
    jobs = [("fresh_control", str(p), t) for t in core for p in ST.orion_files(t, "fresh_controls")]
    C.FRESH.mkdir(parents=True, exist_ok=True)
    tel, dev = I.ingest_telemetry(print, jobs=jobs, tel_out=C.FRESH_TELEMETRY, dev_out=C.FRESH_DEVICES)
    I.profile_history(print, jobs=[p for _, p, t in jobs if t == "device_daily_detail"],
                      out_path=C.FRESH_PROFILE_HISTORY)
    known = set(pd.read_parquet(C.DEVICES, columns=["host"])["host"].astype(str)) | \
        set(pd.read_parquet(C.INCIDENTS, columns=["host"])["host"].dropna().astype(str))
    overlap = set(dev["host"].astype(str)) & known
    print(f"Fresh store: {tel['host'].nunique():,} devices, {len(tel):,} device-days; overlap with the main data or "
          f"any ticket: {len(overlap)}")
    if overlap:
        raise SystemExit("fresh devices overlap the main data; not usable as device-disjoint controls")


if __name__ == "__main__":
    main()
