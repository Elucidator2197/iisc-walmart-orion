"""The one data store under C.DATA (docs/DATA_CATALOG.md): where every raw pull and data layer lives.

Layout (DATA_LAYOUT = "store", configs/paths.yaml):
  raw/orion/<table>/<week>/<pull>.jsonl[.gz]   one Orion pull of one table for one ISO week (+ <pull>.done marker)
  raw/orion/_pulls/<pull>/                     pull-level files: <table>.done (pull complete), host lists
  raw/snow/incidents/<week>/snow_week_pull.jsonl[.gz]   ServiceNow incidents created in that ISO week
  raw/snow/_pulls/                             ServiceNow pull checkpoints
  raw/phase1/                                  first-phase files (read only by archive/ code)
  daily/telemetry/<week>.parquet               one row per PC per day, the 15 readings
  daily/extra/<table>/<week>.parquet           extra tables per PC per day (and driver / app versions per week)
  tickets/<week>.parquet                       every SNOW column, linked to PCs, labelled with the current rule
  MANIFEST.csv                                 every file: layer, source, table, week, rows, dates, size, sha256, ...
Raw files never change (the only change allowed was the checked lossless gzip of the plain .jsonl pulls).

Pulls: option_a (S0, every monitored PC, all 17 tables), option_a_topup (core tables, PCs first seen in W38-W41
tickets), fresh_controls (core tables, never-ticketed PCs; evaluation only), sep_incident_pull (September per-ticket-week
pull, all tables; its <week> is the TICKET week and its rows span ~30 days before it), sep_controls (September control
pull, core tables; one file per table under week "2026-W31_W37").

DATA_LAYOUT = "legacy" returns the files the readers used before the store existed, in the old folders under
data/monthly_pull (after scripts/move_raw_to_store.py --undo). Both layouts accept .jsonl and .jsonl.gz.
"""

import gzip
import os
from functools import lru_cache
import re
from pathlib import Path

from orion_ew.common import config as C

# October-format pulls: their rows win; September-format pulls (and the backfill of missing runs, which also carries
# extra columns) only add PC-days the October pulls lack.
OCT_PULLS = ("option_a", "option_a_topup", "fresh_controls", "oct_extend", "new_pcs", "text_pcs")
SEP_PULLS = ("sep_incident_pull", "sep_controls", "backfill_extra")
PULLS = OCT_PULLS + SEP_PULLS
SEP_CONTROLS_WEEK = "2026-W31_W37"
_LEGACY_DIR = {"option_a": "option_a", "option_a_topup": "option_a_topup", "fresh_controls": "fresh_controls",
               "sep_controls": "controls"}


def legacy():
    return C.DATA_LAYOUT == "legacy"


def open_text(path):
    """Text handle for .jsonl or .jsonl.gz."""
    path = str(path)
    return gzip.open(path, "rt", encoding="utf-8") if path.endswith(".gz") else open(path, encoding="utf-8")


def _both(pattern):
    """Files matching pattern + '.jsonl' or '.jsonl.gz' (sorted; one entry per file)."""
    return sorted({*Path("/").glob(pattern.lstrip("/") + ".jsonl"), *Path("/").glob(pattern.lstrip("/") + ".jsonl.gz")},
                  key=str)


def orion_files(table, pull):
    """Every raw file of one Orion table from one pull (all weeks), as paths."""
    if pull not in PULLS:
        raise ValueError(pull)
    if not legacy():
        return _both(str(C.RAW / "orion" / table / "*" / pull))
    if pull == "sep_incident_pull":
        return _both(str(C.MONTHLY / "orion_week_*" / table))
    if pull == "sep_controls":
        return _both(str(C.MONTHLY / "controls" / table))
    return _both(str(C.MONTHLY / _LEGACY_DIR[pull] / "orion_week_*" / table))


def pull_complete(pull, table):
    """True when the pull finished this table (its pull-level <table>.done marker exists)."""
    if not legacy():
        return (C.RAW / "orion" / "_pulls" / pull / f"{table}.done").exists()
    return (C.MONTHLY / _LEGACY_DIR[pull] / f"{table}.done").exists()


def pull_file(pull, name):
    """A pull-level file (host lists, control_hosts.json cache, ...)."""
    if not legacy():
        return C.RAW / "orion" / "_pulls" / pull / name
    if name == "control_hosts.json":
        return C.DATA / "bq" / name
    return C.MONTHLY / _LEGACY_DIR[pull] / name


def snow_files():
    """Raw ServiceNow pulls, in week order: weekly pulls (snow_week_pull), gap days (snow_gap_days_<day>) and refreshed
    weeks (snow_refresh_<date>); build_data_store.tickets() decides which copy of a ticket wins."""
    if not legacy():
        return _both(str(C.RAW / "snow" / "incidents" / "*" / "snow_*"))
    return _both(str(C.MONTHLY / "snow_incidents_week_*"))


def incoming():
    """Where pull scripts write new pulls (old folder layout); scripts/move_raw_to_store.py files them into raw/."""
    return C.MONTHLY if legacy() else C.INCOMING


def week_of(path):
    """ISO week folder of a raw file ('2026-W38'; sep_controls: '2026-W31_W37')."""
    m = re.search(r"(\d{4}-W\d{2}(?:_W\d{2})?)", str(path))
    return m.group(1) if m else None


def pull_of(path):
    """Pull name of a raw file."""
    p = Path(path)
    if not legacy():
        return p.name.split(".")[0]
    s = str(p)
    for pull, d in _LEGACY_DIR.items():
        if f"/{d}/" in s:
            return pull
    return "sep_incident_pull"


# ================================================================================ v5 readers (data/daily, data/tickets)
# v5 reads ONLY the store layers, keyed by pc_key (salted hash of the full computer name). `until` cuts every reader
# at a day (the label cut-off for training / tuning), so later rows are never even loaded.
def _end(until):
    import pandas as pd
    return None if until is None else pd.Timestamp(until).normalize() + pd.Timedelta(days=1)


FLEET = C.DATA / "fleet"                 # uniform fleet download (scripts/build_fleet_store.py), variant v6
FLEET_LINK_KINDS = ("full name", "short name", "serial", "text name")   # ticket -> PC links used (Prompt 11f)


def fleet():
    """True when the variant's population is the uniform fleet (configs/splits.yaml variants.<v>.population)."""
    from orion_ew.selection import splits as SP
    return SP.population() == "fleet"


def pcs_v5():
    """One row per PC: pc_key, host, pool (main / fresh), ambiguous, is_virtual, profile, serials.
    Fleet population: data/fleet/pcs.parquet (pool main; in_population = Windows desktops and laptops)."""
    import pandas as pd
    if fleet():
        return pd.read_parquet(FLEET / "pcs.parquet").assign(pool="main")
    return pd.read_parquet(C.DAILY / "pcs.parquet")


def usable_pcs_v5(pools=("main",), population=None):
    """pc_keys v5 may use: the given pools, not ambiguous, and no virtual machines when EXCLUDE_VIRTUAL (D10).
    Population 'store' (variant v5.1): main-pool PCs only from the uniform store pulls (pc_pulls() == 'store').
    population overrides the variant's (daily scoring passes 'all': every PC is scored in operation)."""
    r = pcs_v5()
    if fleet():                                  # the uniform fleet: Windows desktops and laptops, one download
        return set(r.loc[r["in_population"], "pc_key"]) if "main" in pools else set()
    keep = r["pool"].isin(pools) & ~r["ambiguous"]
    if C.EXCLUDE_VIRTUAL:
        keep &= r["is_virtual"].fillna("") != "Yes"
    out = set(r.loc[keep, "pc_key"])
    from orion_ew.selection import splits as SP
    if (population or SP.population()) == "store":
        pulls = pc_pulls()
        out = {k for k in out if pulls.get(k) in ("store", "fresh")}
    return out


@lru_cache(maxsize=1)
def _pc_pulls():
    import duckdb
    p = duckdb.connect().execute(f"SELECT pc_key, string_agg(DISTINCT pulls, '+') AS pulls FROM "
                                 f"'{C.DAILY / 'telemetry'}/*.parquet' GROUP BY 1").df()
    store = {"option_a", "option_a_topup", "sep_incident_pull", "sep_controls"}

    def kind(s):
        s = set(str(s).split("+"))
        return "store" if s & store else "fresh" if "fresh_controls" in s else \
            "new_or_text" if s & {"new_pcs", "text_pcs"} else "other"
    return dict(zip(p["pc_key"], p["pulls"].map(kind)))


def pc_pulls():
    """{pc_key: pull provenance}: store (original uniform pulls: option_a, top-up, September pulls; extended by
    oct_extend / backfill_extra), fresh (fresh_controls), new_or_text (only in new_pcs / text_pcs: selected by
    tickets), other. Fleet population: every PC comes from one download, fleet_uniform."""
    if fleet():
        return {k: "fleet_uniform" for k in usable_pcs_v5(("main",))}
    return _pc_pulls()


def telemetry_v5(until=None, pools=("main",)):
    """data/daily/telemetry -> host (= pc_key), date, the 15 readings; rows of usable PCs up to `until`."""
    import pandas as pd
    cols = ["pc_key", "date"] + C.METRICS
    base = FLEET / "telemetry" if fleet() else C.DAILY / "telemetry"
    end = _end(until)
    files = sorted(base.glob("*.parquet"))
    if end is not None:                          # weekly files wholly after the cut-off are not read (memory)
        wk_end = f"{end.isocalendar()[0]}-W{end.isocalendar()[1]:02d}"
        files = [f for f in files if f.stem <= wk_end]
    tel = pd.concat([pd.read_parquet(f, columns=cols) for f in files], ignore_index=True)
    if end is not None:
        tel = tel[tel["date"] < end]
    tel = tel[tel["pc_key"].isin(usable_pcs_v5(pools))]
    return tel.rename(columns={"pc_key": "host"}).sort_values(["host", "date"]).reset_index(drop=True)


TICKET_COLS = ["number", "opened_at_ts", "resolved_at", "closed_at", "state", "priority", "category", "subcategory",
               "short_description", "description", "close_notes", "close_code", "assignment_group", "u_ci_class_name",
               "u_serial_number", "pc_key_v5", "link_v5", "issue_type", "resolution", "is_device_health", "source_week"]


def label_version(version=None):
    """Label version to read: the argument, else env ORION_LABEL_VERSION, else configs/labels.yaml LABEL_VERSION (v4)."""
    v = version or os.environ.get("ORION_LABEL_VERSION") or C.LABEL_VERSION
    if v not in C.LABEL_VERSIONS:
        raise ValueError(f"label version must be one of {C.LABEL_VERSIONS}, not {v!r}")
    return v


def ticket_labels(version):
    """data/tickets/labels/<week>.parquet rows of one label version: number, issue_type, is_device_health, label_rule."""
    import pandas as pd
    files = sorted((C.TICKETS_STORE / "labels").glob("*.parquet"))
    if not files:
        raise FileNotFoundError("data/tickets/labels/ is empty: run scripts/build_labels_v5.py")
    t = pd.concat([pd.read_parquet(f, filters=[("label_version", "==", version)]) for f in files], ignore_index=True)
    return t.drop(columns="label_version")


def tickets_v5(until=None, link="v5", labels=None):
    """data/tickets -> the incidents frame the pipeline code expects (host = the v5-linked pc_key, '' if unlinked),
    tickets opened up to `until`. Text fields cut to 1,500 characters as ingest did (labels were made on that text).
    link="v4" uses v4's link (short hostname, else serial) mapped to pc_key - only to measure what the v5 rule changes.
    labels: label version (label_version(); default v4 = the issue_type / is_device_health columns, unchanged)."""
    import pandas as pd
    cols = TICKET_COLS + (["pc_key_v4"] if link == "v4" else [])
    t = pd.concat([pd.read_parquet(f, columns=cols) for f in sorted(C.TICKETS_STORE.glob("*.parquet"))],
                  ignore_index=True)
    version = label_version(labels)
    if version != "v4":
        lab = ticket_labels(version).set_index("number")
        num = t["number"].astype(str)
        if not num.isin(lab.index).all():
            raise ValueError(f"{int((~num.isin(lab.index)).sum())} tickets have no {version} label: rebuild the labels")
        t["issue_type"] = num.map(lab["issue_type"]).to_numpy()
        t["is_device_health"] = num.map(lab["is_device_health"]).astype(bool).to_numpy()
        for c in ("physical_damage", "ticket_side_hardware"):           # v5 only (v4 frames keep their columns)
            t[c] = num.map(lab[c]).astype(bool).to_numpy()
    if link == "v4":
        t["pc_key_v5"] = t.pop("pc_key_v4")
    if fleet():                                  # link to fleet PCs (current rule + PC name in the ticket text)
        lk = pd.read_parquet(FLEET / "ticket_links.parquet")
        # Prompt 11f: only the link kinds in use; the 'caller' rows Prompt 11d2 wrote stay in the file but are not
        # links (Prompt 11c dropped the caller link: its gain's CI included 0)
        lk = lk[lk["link_fleet"].isin(FLEET_LINK_KINDS)].drop_duplicates("number", keep="last").set_index("number")
        num = t["number"].astype(str)
        t["pc_key_v5"] = num.map(lk["pc_key_fleet"]).astype(object).where(lambda s: s.notna(), None)
        t["link_v5"] = num.map(lk["link_fleet"]).fillna("none")
    end = _end(until)
    if end is not None:
        t = t[t["opened_at_ts"] < end]
    t = t.rename(columns={"opened_at_ts": "opened_at", "pc_key_v5": "host", "link_v5": "match",
                          "is_device_health": "is_hardware"})
    for c in ("resolved_at", "closed_at"):
        t[c] = pd.to_datetime(t[c], errors="coerce")
    for c in ("description", "close_notes"):
        t[c] = t[c].fillna("").str.slice(0, 1500)
    t["host"] = t["host"].fillna("")
    t.loc[~t["host"].isin(usable_pcs_v5(("main",))), "host"] = ""     # tickets on VMs / ambiguous PCs: unlinked
    return t.reset_index(drop=True)


def devices_v5(pools=("main",)):
    """Registry in the devices.parquet shape (host = pc_key) for the code that reads device attributes."""
    r = pcs_v5()
    r = r[r["pc_key"].isin(usable_pcs_v5(pools))]
    return r.rename(columns={"pc_key": "host", "host": "short_host"}).assign(
        pool=lambda d: d["pool"].map({"main": "control_or_ticket", "fresh": "fresh_control"}))


def profile_history_v5(until=None):
    """(host = pc_key, day int, model, manufacturer, chassis_type, operating_system): one row per profile change, from
    data/daily/extra/device_daily_detail (as of each day, so a later reimage never leaks into an earlier window)."""
    import duckdb
    end = _end(until)
    if fleet():                                  # data/fleet/profile_history.parquet: first day of each profile
        import numpy as np
        import pandas as pd
        df = pd.read_parquet(FLEET / "profile_history.parquet")
        if end is not None:
            df = df[df["day"] < end]
        df["day"] = (df["day"].to_numpy(dtype="datetime64[D]") - np.datetime64("1970-01-01", "D")).astype(int)
        return df.sort_values(["host", "day"]).reset_index(drop=True)
    where = f"WHERE TRY_CAST(day AS DATE) < DATE '{end.date()}'" if end is not None else "WHERE TRY_CAST(day AS DATE) IS NOT NULL"
    df = duckdb.connect().execute(f"""SELECT pc_key AS host, day, arg_max(model, load_date) AS model,
            arg_max(manufacturer, load_date) AS manufacturer, arg_max(chassis_type, load_date) AS chassis_type,
            arg_max(operating_system, load_date) AS operating_system
            FROM '{C.DAILY / "extra" / "device_daily_detail"}/*.parquet' {where} GROUP BY pc_key, day""").df()
    import numpy as np
    df["day"] = (np.asarray(df["day"], dtype="datetime64[D]") - np.datetime64("1970-01-01", "D")).astype(int)
    df = df.sort_values(["host", "day"])
    cols = ["model", "manufacturer", "chassis_type", "operating_system"]
    prev = df.groupby("host")[cols].shift()
    changed = prev.isna().all(axis=1) | (df[cols].fillna("") != prev.fillna("")).any(axis=1)
    return df.loc[changed].reset_index(drop=True)


# ingest.parse_value as SQL: range buckets -> midpoint, "less than X" -> X/2, units stripped, sentinels -> NULL
_NUM = """(CASE WHEN {c} IS NULL OR lower(trim({c})) IN ('', 'none', 'nan', 'null', '[no results]', 'no data', 'n/a')
      OR starts_with(lower(trim({c})), 'not available') OR strpos(lower({c}), 'error') > 0 THEN NULL
    WHEN starts_with(lower(trim({c})), 'less than') THEN TRY_CAST(regexp_extract({c}, '(\\d+(?:\\.\\d+)?)', 1) AS DOUBLE) / 2
    WHEN regexp_matches(trim({c}), '^\\s*\\d+(\\.\\d+)?\\s*-\\s*\\d+(\\.\\d+)?\\s*$') THEN
      (TRY_CAST(regexp_extract({c}, '^\\s*(\\d+(?:\\.\\d+)?)', 1) AS DOUBLE)
       + TRY_CAST(regexp_extract({c}, '-\\s*(\\d+(?:\\.\\d+)?)\\s*$', 1) AS DOUBLE)) / 2
    ELSE TRY_CAST(regexp_extract({c}, '(\\d+(?:\\.\\d+)?)', 1) AS DOUBLE) END)"""


def extra_metrics_v5(until=None, pools=("main",), per_table=False):
    """The 29 extra-table metrics (config EXTRA_GROUPS) per PC and day, from data/daily/extra with ingest_extra's
    rules (October and September pulls together - the fix for the September-only telemetry_extra of v4).
    per_table=True: {table: daily frame} with each table's own metrics and days (no fill across tables)."""
    import duckdb
    import pandas as pd
    from orion_ew.data import ingest as I
    n = lambda c: _NUM.format(c=c)                                              # noqa: E731
    X = lambda t: f"'{C.DAILY / 'extra' / t}/*.parquet'"                        # noqa: E731
    end = _end(until)
    cut = f"AND TRY_CAST(day AS DATE) < DATE '{end.date()}'" if end is not None else ""
    cat = ", ".join(f"max(CASE WHEN trim(performance_key) = '{k}' THEN "
                    f"CASE lower(trim(health_status)) WHEN 'good' THEN 0 WHEN 'fair' THEN 1 WHEN 'poor' THEN 2 "
                    f"WHEN 'very poor' THEN 3 END END) AS {m}" for k, m in I.CATEGORY_KEYS.items())
    sysc = {"sys_storage_err": "source = 'Microsoft-Windows-StorDiag' AND level = 'Error'",
            "sys_whea": "source = 'Microsoft-Windows-WHEA-Logger'",
            "sys_unexpected_shutdown": "source = 'Microsoft-Windows-Kernel-Power' AND event_id = '41'",
            "sys_update_fail": "source = 'Microsoft-Windows-WindowsUpdateClient' AND event_id = '20'",
            "sys_pnp_warn": "source = 'Microsoft-Windows-Kernel-PnP' AND level = 'Warning'",
            "sys_cpu_throttle": "source = 'Microsoft-Windows-Kernel-Processor-Power' AND event_id = '37'",
            "sys_acpi_err": "source = 'ACPI'",
            "sys_driver_critical": "source = 'Microsoft-Windows-DriverFrameworks-UserMode' AND level = 'Critical'",
            "sys_errors_total": "level IN ('Error', 'Critical')"}
    ident = "coalesce(time_created, '') || '|' || coalesce(event_id, '') || '|' || coalesce(source, '')"
    sys_sql = ", ".join(f"count(DISTINCT CASE WHEN {c} THEN {ident} END) AS {m}" for m, c in sysc.items())
    js = lambda k: (f"CASE WHEN starts_with(trim(additional_data), '{{') THEN "                      # noqa: E731
                    f"{_NUM.format(c=f'json_extract_string(trim(additional_data), {chr(39)}$.{k}{chr(39)})')} END")
    q = {
        "device_performance_category_daily_detail": f"SELECT pc_key, day, {cat}",
        "system_events_daily_log": f"SELECT pc_key, day, {sys_sql}",
        "hygiene_checks_daily_summary": f"SELECT pc_key, day, max({js('totalDiskErrors')}) AS hyg_disk_errors, "
                                        f"max({js('smartErrors')}) AS hyg_smart_errors, max({js('badBlockPercent')}) AS "
                                        f"hyg_bad_block_pct, count(*) FILTER (WHERE trim(status) = 'Non-Compliant') AS hyg_noncompliant",
        "battery_daily_detail": f"SELECT pc_key, day, min(100 * {n('current_full_charge_capacity_mwh')} / "
                                f"nullif({n('designed_capacity_mwh')}, 0)) AS bat_health_pct, max({n('battery_cycle_count')}) AS bat_cycles",
        "device_driver_errors_daily_detail": "SELECT pc_key, day, count(DISTINCT CASE WHEN coalesce(driver_id, '') NOT IN "
                                             "('', '[no results]') THEN driver_id END) AS drv_errors",
        "application_performance_daily_summary": f"SELECT pc_key, day, count(DISTINCT CASE WHEN metric_name = 'Daily "
                                                 f"Application Crashes' AND {n('metric_value')} > 0 THEN application_name END) AS "
                                                 f"app_crashing_apps, max(CASE WHEN metric_name = 'Average Daily Memory' THEN "
                                                 f"{n('metric_value')} END) AS app_max_mem",
        "top_process_metric_daily_detail": f"SELECT pc_key, day, max(CASE WHEN metric_category = 'Avg CPU Kernel' THEN "
                                           f"{n('metric')} END) AS proc_max_kernel",
        "wireless_network_daily_detail": f"SELECT pc_key, day, min(CASE WHEN ssid IS DISTINCT FROM ':Wired:' THEN "
                                         f"{n('signal_strength')} END) AS wifi_signal"}
    con = duckdb.connect(config={"threads": 8, "memory_limit": "12GB"})
    # one weekly file at a time (files hold whole days, the query groups by PC and day): same result, bounded memory
    # (22 Oct: system events grew to 247M rows and one query over all of them ran out of memory)
    parts = []
    for t, sel in q.items():
        files = sorted((C.DAILY / "extra" / t).glob("*.parquet"))
        parts.append(pd.concat([con.execute(f"{sel} FROM '{f}' WHERE TRY_CAST(day AS DATE) IS NOT NULL {cut} "
                                            "GROUP BY pc_key, day").df() for f in files], ignore_index=True))
    if per_table:                    # one daily frame per table (host, date, its metrics), no cross-table fill
        out = {}
        for t, p in zip(q, parts):
            p = p[p["pc_key"].isin(usable_pcs_v5(pools))].copy()
            p["date"] = pd.to_datetime(p["day"], errors="coerce")
            ms = [c for c in p.columns if c not in ("pc_key", "day", "date")]
            for m in ms:
                p[m] = pd.to_numeric(p[m], errors="coerce").astype("float32")
            out[t] = (p.dropna(subset=["date"]).drop(columns="day").rename(columns={"pc_key": "host"})[["host", "date"] + ms]
                      .sort_values(["host", "date"]).reset_index(drop=True))
        return out
    days = pd.concat([p[["pc_key", "day"]] for p in parts]).drop_duplicates()
    out = days
    for p in parts:
        out = out.merge(p, on=["pc_key", "day"], how="left")
    counted = {"hyg_noncompliant", "drv_errors", "app_crashing_apps"} | set(sysc)
    for m in C.EXTRA_METRICS:
        if m not in out:
            out[m] = pd.NA
        out[m] = pd.to_numeric(out[m], errors="coerce").astype("float32")
        if m in counted:
            out[m] = out[m].fillna(0.0)
    out = out[out["pc_key"].isin(usable_pcs_v5(pools))]
    out["date"] = pd.to_datetime(out["day"], errors="coerce")
    out = out.dropna(subset=["date"])
    return (out.drop(columns="day").rename(columns={"pc_key": "host"})[["host", "date"] + C.EXTRA_METRICS]
            .sort_values(["host", "date"]).reset_index(drop=True))
