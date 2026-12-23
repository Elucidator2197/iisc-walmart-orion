#!/usr/bin/env python3
"""Build the model input groups beyond the 135 core inputs (docs/FEATURES.md). No tuning, no training.

  python3 scripts/build_features.py [--groups health,network,eventlog,versions,static,profile,personal] [--run DIR]

Reads only the data store (data/daily/, data/tickets/, data/daily/pcs.parquet) and artifacts/log_events.parquet (the
S1 log templates); never data/incoming/. Writes data/features/<group>/<week>.parquet for every example of
configs/splits.yaml (both label versions; src/orion_ew/features/groups.py) and one report per group to --run.
Groups are built in the order given (most useful first).
"""

import argparse
import json
import re
import sys
import time
from datetime import date
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402
from orion_ew.features import features as F  # noqa: E402
from orion_ew.features import groups as G  # noqa: E402

POOLS = ("main", "fresh")
X = lambda t: f"'{C.DAILY / 'extra' / t}/*.parquet'"          # noqa: E731
CON = duckdb.connect(config={"threads": 8, "memory_limit": "12GB"})


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# --------------------------------------------------------------------------------- 1. the 8 extra health tables
HEALTH = {  # table -> (group, count metrics filled with 0 on covered days)
    # performance categories are left out of the model (22 Oct): the source reaches full coverage only from W39
    "system_events_daily_log": ("health_system_events", None),            # None = every metric is a count
    "hygiene_checks_daily_summary": ("health_smart", ["hyg_noncompliant"]),
    "battery_daily_detail": ("health_battery", []),
    "device_driver_errors_daily_detail": ("health_driver_errors", None),
    "application_performance_daily_summary": ("health_app_perf", ["app_crashing_apps"]),
    "top_process_metric_daily_detail": ("health_top_process", []),
    "wireless_network_daily_detail": ("health_wifi", []),
}


ZERO_ON_TELEMETRY = {"system_events_daily_log", "device_driver_errors_daily_detail"}


def build_health(ctx):
    tabs = ST.extra_metrics_v5(None, POOLS, per_table=True)
    for t, (group, counts) in HEALTH.items():
        d = tabs[t]
        ms = [c for c in d.columns if c not in ("host", "date")]
        d[ms] = d[ms].replace([np.inf, -np.inf], np.nan)          # garbage values beyond float32 -> missing
        counts = ms if counts is None else counts
        if counts:          # 0 on telemetry days of weeks the table covers the PC; level metrics stay NaN there
            # tables that log only on days with events (system events, driver errors): every core-telemetry day
            # without an event row counts as 0 (22 Oct), not only days in weeks the table covered the PC
            grid = ctx["tel"] if t in ZERO_ON_TELEMETRY else G.covered_grid(d, ctx["tel"])
            d = grid.merge(d, on=["host", "date"], how="outer")
            d[counts] = d[counts].fillna(0.0)
            d = d.sort_values(["host", "date"]).reset_index(drop=True)
        bad_low = C.EXTRA_BAD_LOW & set(ms)
        feats = G.level_summaries(d, ms, ctx["keys"], group, bad_low)
        yield group, feats, d, {"source": f"data/daily/extra/{t}", "metrics": ms, "summaries": "9 core",
                                "counts_filled_on_covered_days": counts}


# ---------------------------------------------------------------------------------- 2. network adapter and DHCP
# The System event feed is curated (~21 event types: storage, PnP, WHEA, power, update, ACPI); it holds no network-
# adapter or DHCP-client events, so this group uses the adapter and DHCP tables only.


def build_network(ctx):
    ad = CON.execute(f"""SELECT pc_key AS host, TRY_CAST(day AS DATE) AS date,
          count(DISTINCT adapter_name) AS net_adapters,
          max(TRY_CAST(regexp_extract(adapter_speed, '([0-9.]+)', 1) AS DOUBLE)) AS net_max_speed,
          min(TRY_CAST(regexp_extract(adapter_speed, '([0-9.]+)', 1) AS DOUBLE)) AS net_min_speed,
          max(CASE WHEN lower(adapter_type) LIKE '%802.3%' OR lower(adapter_name) LIKE '%ethernet%' THEN 1 ELSE 0 END)
            AS net_wired_present
        FROM {X('network_adapter_daily_detail')} WHERE TRY_CAST(day AS DATE) IS NOT NULL GROUP BY ALL""").df()
    dh = CON.execute(f"""SELECT pc_key AS host, TRY_CAST(day AS DATE) AS date,
          count(DISTINCT ip_address) AS dhcp_ips,
          max(CASE WHEN ip_address LIKE '169.254.%' THEN 1 ELSE 0 END) AS dhcp_failed_address,
          count(DISTINCT interface_alias) AS dhcp_interfaces
        FROM {X('dhcp_interface_daily_detail')} WHERE TRY_CAST(day AS DATE) IS NOT NULL GROUP BY ALL""").df()
    usable = ST.usable_pcs_v5(POOLS)
    for name, d, counts in (("network_adapter", ad, []), ("network_dhcp", dh, [])):
        d = d[d["host"].isin(usable)].copy()
        d["date"] = pd.to_datetime(d["date"])
        ms = [c for c in d.columns if c not in ("host", "date")]
        for m in ms:
            d[m] = pd.to_numeric(d[m], errors="coerce").astype("float32")
        if name == "network_adapter":          # day-to-day changes: adapter set or speed changed (reset / disconnect)
            d = d.sort_values(["host", "date"])
            prev = d.groupby("host")[["net_adapters", "net_max_speed"]].shift()
            d["net_adapter_change"] = ((d["net_adapters"] != prev["net_adapters"]) & prev["net_adapters"].notna()).astype("float32")
            d["net_speed_change"] = ((d["net_max_speed"] != prev["net_max_speed"]) & prev["net_max_speed"].notna()).astype("float32")
            ms += ["net_adapter_change", "net_speed_change"]
        if name == "network_dhcp":
            d = d.sort_values(["host", "date"])
            d["dhcp_ip_change"] = (d.groupby("host")["dhcp_ips"].diff().fillna(0) != 0).astype("float32")
            ms += ["dhcp_ip_change"]
        if counts:
            d = G.fill_counts(d, counts, G.covered_grid(d, ctx["tel"]))
            feats = G.count_summaries(d, ms, ctx["keys"], name)
        else:
            feats = G.level_summaries(d, ms, ctx["keys"], name)
        src = {"network_adapter": "network_adapter_daily_detail", "network_dhcp": "dhcp_interface_daily_detail"}[name]
        yield name, feats, d, {"source": f"data/daily/extra/{src}", "metrics": ms,
                               "summaries": "event counts" if counts else "9 core"}


# ------------------------------------------------------------------------------ 3. Windows event logs (templates)
def build_eventlog(ctx):
    """Daily counts per Windows event type from the store (22 Oct: rebuilt from data/daily/extra so it covers every
    week to 21 Oct; the S1 templates of artifacts/log_events.parquet end on 9 Oct). Event type = source and event ID
    (the S1 template families) for system events in the levels and channels present in every week (System Critical /
    Error / Warning, Storage-ClassPnP Error), plus one type per event_details category. Only types seen in every week
    W31-W43 on at least 1% of the week's median PCs are kept, so a count means the same in every week. A
    core-telemetry day without an event row counts as 0."""
    usable = ST.usable_pcs_v5(POOLS)
    sysd = CON.execute(f"""SELECT pc_key AS host, TRY_CAST(day AS DATE) AS date,
          'sys_' || coalesce(source, '') || '_' || coalesce(event_id, '') AS etype,
          count(DISTINCT coalesce(time_created, '') || coalesce(event_id, '')) AS n
        FROM {X('system_events_daily_log')} WHERE TRY_CAST(day AS DATE) BETWEEN DATE '2026-07-27' AND DATE '2026-10-21'
          AND ((log_name = 'System' AND level IN ('Critical', 'Error', 'Warning'))
               OR (log_name = 'Microsoft-Windows-Storage-ClassPnP/Operational' AND level = 'Error'))
        GROUP BY ALL""").df()
    det = CON.execute(f"""SELECT pc_key AS host, TRY_CAST(day AS DATE) AS date, 'ed_' || coalesce(event_category, '') AS etype,
          count(*) AS n FROM {X('event_details_daily_log')}
        WHERE TRY_CAST(day AS DATE) BETWEEN DATE '2026-07-27' AND DATE '2026-10-21' GROUP BY ALL""").df()
    ev = pd.concat([sysd, det], ignore_index=True)
    ev = ev[ev["host"].isin(usable)].copy()
    ev["date"] = pd.to_datetime(ev["date"])
    iso = ev["date"].dt.isocalendar()
    ev["w"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    pw = ev.groupby(["etype", "w"])["host"].nunique().unstack(fill_value=0)
    weeks = sorted(ev["w"].unique())
    med = ev.groupby("w")["host"].nunique().median()
    keep = pw.index[(pw[weeks] >= 0.01 * med).all(axis=1)].tolist()
    names = {t: "tpl_" + re.sub(r"[^a-z0-9]+", "_", t.lower()).strip("_")[:60] for t in keep}
    wide = (ev[ev["etype"].isin(keep)].pivot_table(index=["host", "date"], columns="etype", values="n",
                                                   aggfunc="sum").rename(columns=names).reset_index())
    ms = [names[t] for t in keep]
    d = G.fill_counts(wide, ms, ctx["tel"][["host", "date"]])            # 0 on every core-telemetry day
    feats = G.count_summaries(d, ms, ctx["keys"], "eventlog")
    yield "eventlog", feats, d, {"source": "data/daily/extra/system_events_daily_log + event_details_daily_log "
                                           "(event type = source:event ID / event category)",
                                 "types_total": int(pw.shape[0]), "templates_kept": len(keep),
                                 "templates_dropped_not_every_week": int(pw.shape[0] - len(keep)),
                                 "kept": {names[t]: t for t in keep}, "summaries": "event counts"}

# ------------------------------------------------------------------------------- 4. driver, app and OS versions
def _keys_sql(ctx):
    k = ctx["keys"][["host", "end_day"]].copy()
    k["id"] = np.arange(len(k))
    k["end_date"] = [F.from_day(d) for d in k["end_day"]]
    CON.register("K", k[["id", "host", "end_date"]])
    return k


def build_versions(ctx):
    """New driver / application versions and OS build / BIOS changes in the last 7, 14 and 30 days before the window
    end. A version first seen on the PC's first day in the table is not a change (it was already there). The
    September installed-app files hold unique rows and are merged into data/daily/extra by build_data_store."""
    k = _keys_sql(ctx)
    out = pd.DataFrame(index=k.index)
    for tab, pre in (("device_drivers_daily_detail", "drv"), ("installed_application_daily_detail", "app")):
        df = CON.execute(f"""WITH t AS (SELECT pc_key, TRY_CAST(first_seen AS DATE) fs, TRY_CAST(last_seen AS DATE) ls
                 FROM {X(tab)}), f AS (SELECT pc_key, min(fs) f0, max(ls) l1 FROM t GROUP BY 1)
            SELECT K.id,
              count(*) FILTER (WHERE t.fs > K.end_date - INTERVAL 7 DAY) AS new7,
              count(*) FILTER (WHERE t.fs > K.end_date - INTERVAL 14 DAY) AS new14,
              count(*) AS new30
            FROM K JOIN f ON f.pc_key = K.host JOIN t ON t.pc_key = K.host
            WHERE t.fs <= K.end_date AND t.fs > K.end_date - INTERVAL 30 DAY AND t.fs > f.f0 GROUP BY 1""").df()
        cov = CON.execute(f"""SELECT K.id FROM K JOIN (SELECT pc_key, min(TRY_CAST(first_seen AS DATE)) f0,
                 max(TRY_CAST(last_seen AS DATE)) l1 FROM {X(tab)} GROUP BY 1) f ON f.pc_key = K.host
            WHERE f.f0 <= K.end_date AND f.l1 >= K.end_date - INTERVAL 30 DAY""").df()
        df = df.set_index("id").reindex(k["id"])
        has = k["id"].isin(cov["id"]).to_numpy()
        for c in ("new7", "new14", "new30"):
            out[f"versions__{pre}_{c}"] = np.where(has, df[c].fillna(0).to_numpy(), np.nan)
        out[f"versions__{pre}_has_data"] = has.astype(np.int8)
    dev = CON.execute(f"""SELECT K.id,
          count(DISTINCT operating_system_build_number) FILTER (WHERE d.day > K.end_date - INTERVAL 7 DAY) - 1 AS os7,
          count(DISTINCT operating_system_build_number) FILTER (WHERE d.day > K.end_date - INTERVAL 14 DAY) - 1 AS os14,
          count(DISTINCT operating_system_build_number) - 1 AS os30,
          count(DISTINCT bios_version) FILTER (WHERE d.day > K.end_date - INTERVAL 7 DAY) - 1 AS bios7,
          count(DISTINCT bios_version) FILTER (WHERE d.day > K.end_date - INTERVAL 14 DAY) - 1 AS bios14,
          count(DISTINCT bios_version) - 1 AS bios30, count(DISTINCT d.day) AS days
        FROM K JOIN (SELECT pc_key, TRY_CAST(day AS DATE) AS day, operating_system_build_number, bios_version
                     FROM {X('device_daily_detail')}) d ON d.pc_key = K.host
        WHERE d.day <= K.end_date AND d.day > K.end_date - INTERVAL 30 DAY GROUP BY 1""").df().set_index("id").reindex(k["id"])
    for c in ("os7", "os14", "os30", "bios7", "bios14", "bios30"):
        out[f"versions__{c}_change"] = dev[c].clip(lower=0).to_numpy()
    out["versions__days"] = dev["days"].fillna(0).astype(int).to_numpy()
    out["versions__has_data"] = (out["versions__days"] > 0).astype(np.int8)
    yield "versions", out, None, {"source": "data/daily/extra/device_drivers_daily_detail, "
                                            "installed_application_daily_detail, device_daily_detail",
                                  "summaries": "counts of new versions / distinct builds in the last 7, 14, 30 days"}


# -------------------------------------------------------------------------------------- 5. unused static columns
def _release_num(v):
    m = re.match(r"^\s*(\d{2})[hH]([12])\s*$", str(v or ""))
    return float(m.group(1)) + (0.5 if m.group(2) == "2" else 0.0) if m else np.nan


def build_static(ctx):
    """As of the window end (latest device row in the window): BIOS age (BIOS version -> release date, learnt from the
    September rows that carry bios_release_date and applied to every week), OS release (e.g. 23H2 -> 23.5) and build,
    disk size; driver age over the drivers present at the window end."""
    k = _keys_sql(ctx)
    bios = CON.execute(f"""SELECT bios_version, mode(TRY_CAST(bios_release_date AS DATE)) AS bios_rel
        FROM {X('device_daily_detail')} WHERE bios_release_date IS NOT NULL AND TRY_CAST(bios_release_date AS DATE) IS NOT NULL
        GROUP BY 1""").df()
    CON.register("B", bios)
    dev = CON.execute(f"""SELECT K.id, arg_max(d.bios_version, d.day) AS bios_version, arg_max(d.os_release_id, d.day) AS os_rel,
          arg_max(d.operating_system_build_number, d.day) AS build, arg_max(d.disk_total_space_gb, d.day) AS disk,
          count(DISTINCT d.day) AS days, any_value(K.end_date) AS end_date
        FROM K JOIN (SELECT pc_key, TRY_CAST(day AS DATE) AS day, bios_version, os_release_id, operating_system_build_number,
                            disk_total_space_gb FROM {X('device_daily_detail')}) d ON d.pc_key = K.host
        WHERE d.day <= K.end_date AND d.day > K.end_date - INTERVAL 30 DAY GROUP BY 1""").df()
    dev = dev.merge(bios, on="bios_version", how="left").set_index("id").reindex(k["id"])
    out = pd.DataFrame(index=k.index)
    end = pd.to_datetime(dev["end_date"])
    out["static__bios_age_days"] = ((end - pd.to_datetime(dev["bios_rel"])).dt.days).to_numpy(dtype=float)
    out["static__os_release"] = [_release_num(v) for v in dev["os_rel"]]
    out["static__os_build"] = pd.to_numeric(dev["build"].astype(str).str.extract(r"(\d+)")[0], errors="coerce").to_numpy()
    out["static__disk_total_gb"] = pd.to_numeric(dev["disk"].astype(str).str.extract(r"([\d.]+)")[0], errors="coerce").to_numpy()
    drv = CON.execute(f"""SELECT K.id, median(date_diff('day', TRY_CAST(d.driver_date AS DATE), K.end_date)) AS med_age,
          max(date_diff('day', TRY_CAST(d.driver_date AS DATE), K.end_date)) AS max_age,
          avg(CASE WHEN date_diff('day', TRY_CAST(d.driver_date AS DATE), K.end_date) > 1095 THEN 1.0 ELSE 0.0 END) AS old_share
        FROM K JOIN {X('device_drivers_daily_detail')} d ON d.pc_key = K.host
        WHERE TRY_CAST(d.first_seen AS DATE) <= K.end_date AND TRY_CAST(d.last_seen AS DATE) >= K.end_date - INTERVAL 7 DAY
          AND TRY_CAST(d.driver_date AS DATE) IS NOT NULL GROUP BY 1""").df().set_index("id").reindex(k["id"])
    out["static__driver_median_age_days"] = drv["med_age"].to_numpy(dtype=float)
    out["static__driver_max_age_days"] = drv["max_age"].to_numpy(dtype=float)
    out["static__driver_old_share"] = drv["old_share"].to_numpy(dtype=float)
    out["static__days"] = dev["days"].fillna(0).astype(int).to_numpy()
    out["static__has_data"] = (out["static__days"] > 0).astype(np.int8)
    yield "static", out, None, {"source": "data/daily/extra/device_daily_detail, device_drivers_daily_detail",
                                "bios_versions_with_known_release_date": int(len(bios)),
                                "summaries": "value as of the window end"}


# ------------------------------------------------------------------- 6. device profile and the model's ticket rate
def build_profile(ctx):
    """Profile codes (model, manufacturer, chassis type, OS) as of the window end (v5_dataset._profile_codes), and the
    PC model's past device-health rate: for an example in week w, the smoothed share of device-health examples of the
    same model among the training examples of the weeks before w (= the training weeks of the fold that validates w;
    W35 has none -> missing; the locked and fresh tests use W35-W39). v4 and v5 labels."""
    from orion_ew.features import v5_dataset as V5
    keys = ctx["keys"]
    reg = ST.pcs_v5().set_index("pc_key")
    codes = V5._profile_codes(keys["host"], keys["end_day"].to_numpy(), ST.profile_history_v5(None), reg)
    out = pd.DataFrame(codes, columns=[f"profile__{c.replace('profile_', '')}" for c in C.PROFILE_COLS], index=keys.index)
    model = out["profile__model"]
    weeks = sorted(keys["week"].unique())
    train_weeks = list(C.cfg("splits")["v5"]["final_training_weeks"])
    m_prior = 20.0
    for v in ("v5", "v4"):
        y = keys[f"label_hw_{v}"]
        rate = np.full(len(keys), np.nan)
        for w in weeks:
            past = keys["week"].isin([t for t in train_weeks if t < w]) & (keys["role"] == "train") & y.notna()
            if not past.any():
                continue
            p0 = y[past].mean()
            g = pd.DataFrame({"m": model[past], "y": y[past]}).groupby("m")["y"].agg(["sum", "count"])
            sm = (g["sum"] + m_prior * p0) / (g["count"] + m_prior)
            cur = (keys["week"] == w).to_numpy()
            rate[cur] = model[cur].map(sm).fillna(p0).to_numpy()
        out[f"profile__model_dh_rate_{v}"] = rate
    out["profile__days"] = out[[c for c in out.columns if c.startswith("profile__") and "rate" not in c]].notna().any(axis=1).astype(int)
    out["profile__has_data"] = out["profile__days"].astype(np.int8)
    yield "profile", out, None, {"source": "data/daily/pcs.parquet, device_daily_detail (profile history), examples",
                                 "model_rate": "smoothed (m = 20) share of device-health training examples of the PC "
                                               "model in the weeks before the example's week"}


# ------------------------------------------------------------------------- 7. personal columns, derived values only
def build_personal(ctx):
    """Derived values only: distinct logged-in users in the window (September pull only), hostname pattern codes,
    network site from the DHCP address (/16 and /24 codes, PCs sharing the /24), earlier tickets from the callers of
    the PC's earlier tickets."""
    k = _keys_sql(ctx)
    keys = ctx["keys"]
    out = pd.DataFrame(index=k.index)
    users = CON.execute(f"""SELECT K.id, count(DISTINCT d.last_logged_in_user) AS users,
          count(DISTINCT d.ad_primary_user) AS primary_users
        FROM K JOIN (SELECT pc_key, TRY_CAST(day AS DATE) AS day, last_logged_in_user, ad_primary_user
                     FROM {X('device_daily_detail')} WHERE last_logged_in_user IS NOT NULL) d ON d.pc_key = K.host
        WHERE d.day <= K.end_date AND d.day > K.end_date - INTERVAL 30 DAY GROUP BY 1""").df().set_index("id").reindex(k["id"])
    out["personal__users_30d"] = users["users"].to_numpy(dtype=float)
    out["personal__shared_pc"] = np.where(users["users"].notna(), (users["users"] >= 2).astype(float), np.nan)
    out["personal__users_has_data"] = users["users"].notna().astype(np.int8).to_numpy()
    reg = ST.pcs_v5().set_index("pc_key")["host"].str.lower()
    h = keys["host"].map(reg).fillna("")
    out["personal__host_prefix"] = G.code(h.str.extract(r"^([a-z]+)")[0]).to_numpy()
    out["personal__host_pattern"] = G.code(h.str.replace(r"\d", "9", regex=True).str.replace(r"[a-z]", "a", regex=True)).to_numpy()
    ip = CON.execute(f"""SELECT K.id, arg_max(d.ip_address, d.day) AS ip
        FROM K JOIN (SELECT pc_key, TRY_CAST(day AS DATE) AS day, ip_address FROM {X('dhcp_interface_daily_detail')}
                     WHERE ip_address IS NOT NULL AND ip_address NOT LIKE '169.254.%') d ON d.pc_key = K.host
        WHERE d.day <= K.end_date AND d.day > K.end_date - INTERVAL 30 DAY GROUP BY 1""").df().set_index("id").reindex(k["id"])
    oct_ = ip["ip"].astype(str).str.extract(r"^(\d+)\.(\d+)\.(\d+)\.")
    s16 = (oct_[0] + "." + oct_[1]).where(oct_[0].notna())
    s24 = (s16 + "." + oct_[2]).where(oct_[0].notna())
    out["personal__ip16_site"] = G.code(s16).to_numpy()
    out["personal__ip24_site"] = G.code(s24).to_numpy()
    last_ip = CON.execute(f"""SELECT pc_key, arg_max(ip_address, TRY_CAST(day AS DATE)) ip FROM {X('dhcp_interface_daily_detail')}
        WHERE ip_address IS NOT NULL AND ip_address NOT LIKE '169.254.%' GROUP BY 1""").df()
    lo = last_ip["ip"].str.extract(r"^(\d+\.\d+\.\d+)\.")[0]
    size = lo.value_counts()
    out["personal__pcs_same_ip24"] = s24.map(size).to_numpy(dtype=float)
    out["personal__ip_has_data"] = s24.notna().astype(np.int8).to_numpy()
    t = ST.tickets_v5()
    raw = pd.concat([pd.read_parquet(f, columns=["number", "caller_id"]) for f in sorted(C.TICKETS_STORE.glob("*.parquet"))])
    t = t.merge(raw, on="number", how="left")
    t["caller_id"] = t["caller_id"].fillna("").astype(str)
    t = t[t["caller_id"] != ""]
    t["d"] = t["opened_at"].dt.normalize()
    lk = t[t["host"] != ""][["host", "caller_id", "d"]]
    CON.register("LK", lk)
    CON.register("TT", t[["caller_id", "d"]])
    cal = CON.execute("""WITH c AS (SELECT DISTINCT K.id, LK.caller_id, K.end_date FROM K JOIN LK ON LK.host = K.host
                                    WHERE LK.d <= K.end_date)
        SELECT c.id, count(DISTINCT c.caller_id) AS callers, count(*) AS caller_tickets
        FROM c JOIN TT ON TT.caller_id = c.caller_id AND TT.d <= c.end_date GROUP BY 1""").df().set_index("id").reindex(k["id"])
    out["personal__earlier_callers"] = cal["callers"].fillna(0).to_numpy(dtype=float)
    out["personal__earlier_caller_tickets"] = cal["caller_tickets"].fillna(0).to_numpy(dtype=float)
    out["personal__days"] = (out["personal__users_has_data"] + out["personal__ip_has_data"]).astype(int)
    out["personal__has_data"] = (out["personal__days"] > 0).astype(np.int8)
    yield "personal", out, None, {"source": "device_daily_detail (users: September pull only), pcs.parquet (hostname), "
                                            "dhcp_interface_daily_detail (IP), data/tickets (callers)",
                                  "summaries": "derived counts and codes; no names, addresses or user IDs are stored"}


def _weekly(sql):
    df = CON.execute(sql).df()
    return {r.w: {"pcs": int(r.pcs), "pc_days": int(r.pcdays)} for r in df.itertuples()}


WK = "strftime(TRY_CAST(day AS DATE), '%G-W%V')"
SOURCE_COVERAGE = {   # per ISO week of the source: PCs and PC-days with data (groups without a daily frame)
    "versions": lambda: _weekly(f"""SELECT {WK} w, count(DISTINCT pc_key) pcs, count(DISTINCT (pc_key, day)) pcdays
        FROM {X('device_daily_detail')} WHERE TRY_CAST(day AS DATE) >= DATE '2026-07-27' GROUP BY 1 ORDER BY 1"""),
    "static": lambda: _weekly(f"""SELECT {WK} w, count(DISTINCT pc_key) pcs, count(DISTINCT (pc_key, day)) pcdays
        FROM {X('device_daily_detail')} WHERE TRY_CAST(day AS DATE) >= DATE '2026-07-27' GROUP BY 1 ORDER BY 1"""),
    "profile": lambda: _weekly(f"""SELECT {WK} w, count(DISTINCT pc_key) pcs, count(DISTINCT (pc_key, day)) pcdays
        FROM {X('device_daily_detail')} WHERE TRY_CAST(day AS DATE) >= DATE '2026-07-27' GROUP BY 1 ORDER BY 1"""),
    "personal": lambda: {"users (September pull only)": _weekly(f"""SELECT {WK} w, count(DISTINCT pc_key) pcs,
            count(DISTINCT (pc_key, day)) pcdays FROM {X('device_daily_detail')} WHERE last_logged_in_user IS NOT NULL
            AND TRY_CAST(day AS DATE) >= DATE '2026-07-27' GROUP BY 1 ORDER BY 1"""),
                         "dhcp ip": _weekly(f"""SELECT {WK} w, count(DISTINCT pc_key) pcs, count(DISTINCT (pc_key, day)) pcdays
            FROM {X('dhcp_interface_daily_detail')} WHERE ip_address IS NOT NULL AND TRY_CAST(day AS DATE) >= DATE
            '2026-07-27' GROUP BY 1 ORDER BY 1""")},
}


GROUPS = {"health": build_health, "network": build_network, "eventlog": build_eventlog,
          "versions": build_versions, "static": build_static, "profile": build_profile, "personal": build_personal}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--groups", default="health,network,eventlog,versions,static,profile,personal")
    ap.add_argument("--run", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_features"))
    ap.add_argument("--report-only", action="store_true", help="recompute the reports from data/features/")
    a = ap.parse_args()
    keys = G.examples()
    if a.report_only:
        for f in sorted(Path(a.run).glob("*.json")):
            r = json.loads(f.read_text())
            if "group" not in r:
                continue
            feats = G.read_group(r["group"], keys)
            new = G.report(r["group"], keys, feats)
            r.update({k: v for k, v in new.items() if k != "group"})
            r.setdefault("source_coverage_per_week", SOURCE_COVERAGE.get(r["group"], lambda: None)())
            G.save_report(r, a.run)
            log(f"{r['group']}: report updated")
        return
    tel = ST.telemetry_v5(None, POOLS)[["host", "date"]].copy()
    tel["date"] = pd.to_datetime(tel["date"])
    ctx = {"keys": keys, "tel": tel}
    log(f"examples {len(keys):,}; telemetry PC-days {len(tel):,}")
    for name in a.groups.split(","):
        if name not in GROUPS:
            log(f"skip {name}: not built yet")
            continue
        for group, feats, daily, extra in GROUPS[name](ctx):
            weeks = G.write(group, keys, feats)
            r = G.report(group, keys, feats, daily, extra)
            r["weeks_written"] = weeks
            G.save_report(r, a.run)
            log(f"{group}: {r['inputs']} inputs, examples without data {r['share_examples_without_data']:.0%}, "
                f"top v5 {[t['input'].split('__', 1)[1] for t in r['top_inputs_train']['v5'][:3]]}")


if __name__ == "__main__":
    main()
