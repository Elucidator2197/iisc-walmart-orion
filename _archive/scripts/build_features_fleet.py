#!/usr/bin/env python3
"""Input groups for the uniform fleet (Prompt 11 step 5; ORION_VARIANT=v6): every group of Prompt 6 the fleet data
supports, computed straight from the raw fleet files (data/raw/orion/<table>/<week>/fleet_uniform|fleet_agg.jsonl.gz,
W31-W39 only) for the v6 training examples, with has-data flags and coverage per week. Writes data/features_v6/<group>/
and runs/<date>_v6_features/<group>.json. Raw files are only read; no extra-table store layer is built (disk).

Groups (same metrics and summaries as scripts/build_features.py where the fleet has the columns):
  health_smart, health_battery, health_driver_errors, health_top_process, health_wifi   (fleet_uniform, all PCs)
  health_app_perf, health_event_details     (application performance / event details: the 15% hash sample only)
  network_adapter, network_dhcp             (fleet DHCP rows have no IP address: interfaces only)
  health_system_events, eventlog, versions  (fleet_agg: daily counts per PC aggregated in BigQuery)
  static                                    (OS release / build, disk size; BIOS and driver dates not in the fleet pull)
  profile                                   (profile codes and the PC model's past device-health rate)
Not built: personal (identifiers; its gain was pull identification in v5.1 and caller history is leaky).

  python3 scripts/build_features_fleet.py [--groups ...] [--run DIR]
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
from orion_ew.common import anonymise as A  # noqa: E402
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402
from orion_ew.features import features as F  # noqa: E402
from orion_ew.features import groups as G  # noqa: E402
from orion_ew.features import v5_dataset as V5  # noqa: E402
from orion_ew.selection import splits as SP  # noqa: E402

WEEKS = [f"2026-W{w:02d}" for w in range(31, 40)]
RAW = C.RAW / "orion"
CON = duckdb.connect(config={"threads": 6, "memory_limit": "6GB", "max_temp_directory_size": "2GB"})   # bounded (swap / disk)
CON.execute(f"SET temp_directory='{ST.FLEET / '_tmp'}'")
n = lambda c: ST._NUM.format(c=c)                                        # noqa: E731


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def files(table, pull, weeks=WEEKS):
    return [str(RAW / table / w / f"{pull}.jsonl.gz") for w in weeks if (RAW / table / w / f"{pull}.jsonl.gz").exists()]


def src(table, cols, pull="fleet_uniform"):
    """Placeholder for the raw fleet rows of one table; run() replaces it with one weekly file at a time."""
    return "{{SRC|" + table + "|" + ",".join(cols) + "|" + pull + "}}"


def _src_week(table, cols, pull, week):
    """Raw fleet rows of the example PCs in one weekly file: every column as text + pc_key + day."""
    spec = ", ".join(f"'{c}': 'VARCHAR'" for c in cols)
    fl = "[" + ", ".join(f"'{f}'" for f in files(table, pull, [week])) + "]"
    if fl == "[]":
        return None
    if pull == "fleet_agg":            # fleet_agg is keyed by the short host name
        return (f"(SELECT r.*, HK.pc_key, substr(r.day, 1, 10) AS dday FROM read_json({fl}, format='newline_delimited', "
                f"columns={{{spec}}}, ignore_errors=true) r JOIN HK ON lower(trim(r.host)) = HK.host)")
    return (f"(SELECT r.*, NK.pc_key, substr(r.load_date, 1, 10) AS dday FROM read_json({fl}, format='newline_delimited', "
            f"columns={{{spec}}}, ignore_errors=true) r JOIN NK ON lower(trim(r.computer_name)) = NK.n)")


def run(sql):
    """Execute a query once per weekly file and concatenate (bounded memory: a weekly file holds whole days, and every
    query here groups by PC and day, so the result equals one query over all weeks)."""
    pat = re.compile(r"\{\{SRC\|([^|]+)\|([^|]+)\|([^}]+)\}\}")
    parts = []
    for w in WEEKS:
        q, ok = sql, True
        for m in pat.finditer(sql):
            s_ = _src_week(m.group(1), m.group(2).split(","), m.group(3), w)
            if s_ is None:
                ok = False
                break
            q = q.replace(m.group(0), s_)
        if ok:
            parts.append(CON.execute(q).df())
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def daily(sql):
    d = run(sql)
    d["date"] = pd.to_datetime(d.pop("dday"), errors="coerce")
    d = d.dropna(subset=["date"]).rename(columns={"pc_key": "host"})
    ms = [c for c in d.columns if c not in ("host", "date")]
    for m in ms:
        d[m] = pd.to_numeric(d[m], errors="coerce").replace([np.inf, -np.inf], np.nan).astype("float32")
    return d.sort_values(["host", "date"]).reset_index(drop=True), ms


def health(ctx):
    js = lambda k: (f"CASE WHEN starts_with(trim(additional_data), '{{') THEN "                      # noqa: E731
                    f"{n(f'json_extract_string(trim(additional_data), {chr(39)}$.{k}{chr(39)})')} END")
    q = {
        "health_smart": ("hygiene_checks_daily_summary", ["computer_name", "load_date", "status", "additional_data"],
                         f"max({js('totalDiskErrors')}) AS hyg_disk_errors, max({js('smartErrors')}) AS hyg_smart_errors, "
                         f"max({js('badBlockPercent')}) AS hyg_bad_block_pct, count(*) FILTER (WHERE trim(status) = "
                         f"'Non-Compliant') AS hyg_noncompliant", ["hyg_noncompliant"], "covered"),
        "health_battery": ("battery_daily_detail", ["computer_name", "load_date", "current_full_charge_capacity_mwh",
                                                    "designed_capacity_mwh", "battery_cycle_count"],
                           f"min(100 * {n('current_full_charge_capacity_mwh')} / nullif({n('designed_capacity_mwh')}, 0)) "
                           f"AS bat_health_pct, max({n('battery_cycle_count')}) AS bat_cycles", [], None),
        "health_driver_errors": ("device_driver_errors_daily_detail", ["computer_name", "load_date", "driver_id"],
                                 "count(DISTINCT CASE WHEN coalesce(driver_id, '') NOT IN ('', '[no results]') THEN "
                                 "driver_id END) AS drv_errors", None, "telemetry"),
        "health_top_process": ("top_process_metric_daily_detail", ["computer_name", "load_date", "metric_category", "metric"],
                               f"max(CASE WHEN metric_category = 'Avg CPU Kernel' THEN {n('metric')} END) AS proc_max_kernel",
                               [], None),
        "health_wifi": ("wireless_network_daily_detail", ["computer_name", "load_date", "ssid", "signal_strength"],
                        f"min(CASE WHEN ssid IS DISTINCT FROM ':Wired:' THEN {n('signal_strength')} END) AS wifi_signal", [], None),
        "health_app_perf": ("application_performance_daily_summary", ["computer_name", "load_date", "application_name",
                                                                      "metric_name", "metric_value"],
                            f"count(DISTINCT CASE WHEN metric_name = 'Daily Application Crashes' AND {n('metric_value')} > 0 "
                            f"THEN application_name END) AS app_crashing_apps, max(CASE WHEN metric_name = 'Average Daily "
                            f"Memory' THEN {n('metric_value')} END) AS app_max_mem", ["app_crashing_apps"], "covered"),
    }
    for group, (table, cols, sel, counts, fill) in q.items():
        d, ms = daily(f"SELECT pc_key, dday, {sel} FROM {src(table, cols)} GROUP BY pc_key, dday")
        counts = ms if counts is None else counts
        if counts:
            if fill == "telemetry":            # logs only on days with events: 0 on every core-telemetry day
                d = G.fill_counts(d, counts, ctx["tel"])
            else:                              # 0 on telemetry days of weeks the table covers the PC
                d = G.covered_grid(d, ctx["tel"]).merge(d, on=["host", "date"], how="outer")
                d[counts] = d[counts].fillna(0.0)
                d = d.sort_values(["host", "date"]).reset_index(drop=True)
        feats = G.level_summaries(d, ms, ctx["keys"], group, C.EXTRA_BAD_LOW & set(ms))
        yield group, feats, {"source": f"raw {table} (fleet_uniform)", "metrics": ms}


def network(ctx):
    d, ms = daily(f"""SELECT pc_key, dday, count(DISTINCT adapter_name) AS net_adapters,
          max(TRY_CAST(regexp_extract(adapter_speed, '([0-9.]+)', 1) AS DOUBLE)) AS net_max_speed,
          min(TRY_CAST(regexp_extract(adapter_speed, '([0-9.]+)', 1) AS DOUBLE)) AS net_min_speed,
          max(CASE WHEN lower(adapter_type) LIKE '%802.3%' OR lower(adapter_name) LIKE '%ethernet%' THEN 1 ELSE 0 END) AS net_wired_present
        FROM {src('network_adapter_daily_detail', ['computer_name', 'load_date', 'adapter_name', 'adapter_type', 'adapter_speed'])}
        GROUP BY pc_key, dday""")
    prev = d.groupby("host")[["net_adapters", "net_max_speed"]].shift()
    d["net_adapter_change"] = ((d["net_adapters"] != prev["net_adapters"]) & prev["net_adapters"].notna()).astype("float32")
    d["net_speed_change"] = ((d["net_max_speed"] != prev["net_max_speed"]) & prev["net_max_speed"].notna()).astype("float32")
    yield "network_adapter", G.level_summaries(d, ms + ["net_adapter_change", "net_speed_change"], ctx["keys"], "network_adapter"), \
        {"source": "raw network_adapter_daily_detail (fleet_uniform)"}
    d, ms = daily(f"""SELECT pc_key, dday, count(DISTINCT interface_alias) AS dhcp_interfaces
        FROM {src('dhcp_interface_daily_detail', ['computer_name', 'load_date', 'interface_alias'])} GROUP BY pc_key, dday""")
    d["dhcp_interface_change"] = (d.groupby("host")["dhcp_interfaces"].diff().fillna(0) != 0).astype("float32")
    yield "network_dhcp", G.level_summaries(d, ms + ["dhcp_interface_change"], ctx["keys"], "network_dhcp"), \
        {"source": "raw dhcp_interface_daily_detail (fleet_uniform; no IP address in the fleet pull: interfaces only)"}


def events(ctx):
    cols = ["host", "day", "log_name", "level", "event_id", "n"]
    s = src("system_events_daily_log", cols, "fleet_agg")
    d, ms = daily(f"""SELECT pc_key, dday,
          sum(TRY_CAST(n AS DOUBLE)) FILTER (WHERE level IN ('Error', 'Critical')) AS sys_errors_total,
          sum(TRY_CAST(n AS DOUBLE)) FILTER (WHERE level = 'Critical') AS sys_critical,
          sum(TRY_CAST(n AS DOUBLE)) FILTER (WHERE log_name = 'System' AND event_id = '41') AS sys_unexpected_shutdown,
          sum(TRY_CAST(n AS DOUBLE)) FILTER (WHERE log_name LIKE '%Storage-ClassPnP%' AND level = 'Error') AS sys_classpnp_err,
          sum(TRY_CAST(n AS DOUBLE)) FILTER (WHERE level = 'Warning') AS sys_warnings
        FROM {s} GROUP BY pc_key, dday""")
    d = G.fill_counts(d, ms, ctx["tel"])
    yield "health_system_events", G.level_summaries(d, ms, ctx["keys"], "health_system_events"), \
        {"source": "raw system_events_daily_log (fleet_agg daily counts; no event source column, so metrics by log, "
                   "level and event ID)"}
    ev = run(f"""SELECT pc_key AS host, dday, 'sys_' || coalesce(log_name, '') || '_' || coalesce(level, '') || '_'
          || coalesce(event_id, '') AS etype, sum(TRY_CAST(n AS DOUBLE)) AS n FROM {s} GROUP BY ALL""")
    ev["date"] = pd.to_datetime(ev.pop("dday"), errors="coerce")
    ev = ev.dropna(subset=["date"])
    iso = ev["date"].dt.isocalendar()
    ev["w"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    pw = ev.groupby(["etype", "w"])["host"].nunique().unstack(fill_value=0)
    med = ev.groupby("w")["host"].nunique().median()
    keep = pw.index[(pw >= 0.01 * med).all(axis=1)].tolist()
    names = {t: "tpl_" + re.sub(r"[^a-z0-9]+", "_", t.lower()).strip("_")[:60] for t in keep}
    wide = ev[ev["etype"].isin(keep)].pivot_table(index=["host", "date"], columns="etype", values="n",
                                                  aggfunc="sum").rename(columns=names).reset_index()
    mm = [names[t] for t in keep]
    d = G.fill_counts(wide, mm, ctx["tel"][["host", "date"]])
    yield "eventlog", G.count_summaries(d, mm, ctx["keys"], "eventlog"), \
        {"source": "raw system_events_daily_log (fleet_agg)", "types_total": int(pw.shape[0]), "templates_kept": len(keep)}
    d, ms = daily(f"""SELECT pc_key, dday, count(*) FILTER (WHERE event_category NOT LIKE '[%') AS ed_events,
          count(DISTINCT event_category) FILTER (WHERE event_category NOT LIKE '[%') AS ed_categories
        FROM {src('event_details_daily_log', ['computer_name', 'load_date', 'event_category'])} GROUP BY pc_key, dday""")
    d = G.covered_grid(d, ctx["tel"]).merge(d, on=["host", "date"], how="outer").fillna({m: 0.0 for m in ms})
    yield "health_event_details", G.level_summaries(d, ms, ctx["keys"], "health_event_details"), \
        {"source": "raw event_details_daily_log (fleet_uniform, 15% hash sample of PCs)"}


def versions(ctx):
    raw = run(f"""SELECT pc_key AS host, dday, max(TRY_CAST(drv_new AS DOUBLE)) AS drv_new,
          max(TRY_CAST(drv_changed AS DOUBLE)) AS drv_changed, max(os_build) AS os_build
        FROM {src('device_drivers_daily_detail', ['host', 'day', 'n_drivers', 'drv_new', 'drv_changed', 'os_build'], 'fleet_agg')}
        GROUP BY ALL""")
    raw["date"] = pd.to_datetime(raw.pop("dday"), errors="coerce")
    raw = raw.dropna(subset=["date"]).sort_values(["host", "date"])
    prev = raw.groupby("host")["os_build"].shift()
    raw["os_build_change"] = ((raw["os_build"] != prev) & prev.notna()).astype("float32")
    raw = raw.drop(columns="os_build")
    ap, _ = daily(f"""SELECT pc_key, dday, max(TRY_CAST(app_new AS DOUBLE)) AS app_new, max(TRY_CAST(app_removed AS DOUBLE))
          AS app_removed, max(TRY_CAST(app_changed AS DOUBLE)) AS app_changed
        FROM {src('installed_application_daily_detail', ['host', 'day', 'n_apps', 'app_new', 'app_removed', 'app_changed'], 'fleet_agg')}
        GROUP BY pc_key, dday""")
    d = raw.merge(ap, on=["host", "date"], how="outer").sort_values(["host", "date"]).reset_index(drop=True)
    ms = ["drv_new", "drv_changed", "os_build_change", "app_new", "app_removed", "app_changed"]
    for m in ms:
        d[m] = pd.to_numeric(d[m], errors="coerce").fillna(0.0).astype("float32")
    yield "versions", G.count_summaries(d, ms, ctx["keys"], "versions"), \
        {"source": "raw device_drivers / installed_application daily counts (fleet_agg)",
         "note": "a PC's first day in the table counts its whole driver / app list as new in fleet_agg only if BigQuery "
                 "saw no earlier day; first days are inside W31 for almost every PC"}


def static(ctx):
    k = ctx["keys"][["host", "end_day"]].copy()
    k["id"] = np.arange(len(k))
    k["end_date"] = [F.from_day(x) for x in k["end_day"]]
    CON.register("K", k[["id", "host", "end_date"]])
    rows = run(f"""SELECT pc_key, TRY_CAST(dday AS DATE) AS day, os_release_id, operating_system_build_number, disk_total_space_gb
        FROM {src('device_daily_detail', ['computer_name', 'load_date', 'os_release_id', 'operating_system_build_number', 'disk_total_space_gb'])}""")
    CON.register("D", rows)
    dev = CON.execute("""SELECT K.id, arg_max(d.os_release_id, d.day) AS os_rel, arg_max(d.operating_system_build_number, d.day)
          AS build, arg_max(d.disk_total_space_gb, d.day) AS disk, count(DISTINCT d.day) AS days
        FROM K JOIN D d ON d.pc_key = K.host WHERE d.day <= K.end_date AND d.day > K.end_date - INTERVAL 30 DAY GROUP BY 1""").df()
    dev = dev.set_index("id").reindex(k["id"])
    out = pd.DataFrame(index=ctx["keys"].index)
    rel = lambda v: (float(m.group(1)) + (0.5 if m.group(2) == "2" else 0.0)) if (m := re.match(r"^\s*(\d{2})[hH]([12])\s*$", str(v or ""))) else np.nan  # noqa: E731
    out["static__os_release"] = [rel(v) for v in dev["os_rel"]]
    out["static__os_build"] = pd.to_numeric(dev["build"].astype(str).str.extract(r"(\d+)")[0], errors="coerce").to_numpy()
    out["static__disk_total_gb"] = pd.to_numeric(dev["disk"].astype(str).str.extract(r"([\d.]+)")[0], errors="coerce").to_numpy()
    out["static__days"] = dev["days"].fillna(0).astype(int).to_numpy()
    out["static__has_data"] = (out["static__days"] > 0).astype(np.int8)
    yield "static", out, {"source": "raw device_daily_detail (fleet_uniform)",
                          "note": "BIOS release dates and driver dates are not in the fleet pull: bios / driver ages left out"}


def profile(ctx):
    keys = ctx["keys"]
    reg = ST.pcs_v5().set_index("pc_key")
    out = pd.DataFrame(index=keys.index)
    codes = V5._profile_codes(keys["host"], keys["end_day"].to_numpy(), ST.profile_history_v5(SP.label_cutoff()), reg)
    for j, c in enumerate(("model", "manufacturer", "chassis", "os")):
        out[f"profile__{c}"] = codes[:, j]
    model = keys["host"].map(reg["model"]).fillna("").astype(str).str.lower()
    y = keys["label_hw"].to_numpy()
    rate = np.full(len(keys), np.nan)
    tr = (keys["role"] == "train").to_numpy()
    for w in sorted(keys["week"].unique()):
        past = tr & (keys["week"] < w).to_numpy()
        p0 = y[past].mean() if past.any() else np.nan
        g = pd.DataFrame({"m": model[past], "y": y[past]}).groupby("m")["y"].agg(["sum", "count"])
        sm = (g["sum"] + 20 * p0) / (g["count"] + 20)
        cur = (keys["week"] == w).to_numpy()
        rate[cur] = model[cur].map(sm).fillna(p0).to_numpy()
    out["profile__model_dh_rate"] = rate
    out["profile__days"] = 1
    out["profile__has_data"] = np.int8(1)
    yield "profile", out, {"source": "data/fleet/pcs.parquet, profile_history.parquet, examples",
                           "model_rate": "smoothed (m = 20) device-health share of the PC model in the earlier weeks "
                                         "(note: training examples are sampled - the rate is on the sample)"}


GROUPS = {"health": health, "network": network, "events": events, "versions": versions, "static": static, "profile": profile}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--groups", default=",".join(GROUPS))
    ap.add_argument("--run", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_v6_features"))
    a = ap.parse_args()
    run = Path(a.run)
    run.mkdir(parents=True, exist_ok=True)
    if not ST.fleet():
        sys.exit("run with ORION_VARIANT=v6")
    ex = pd.concat([pd.read_parquet(f) for f in sorted(SP.outputs()["examples"].glob("*.parquet"))], ignore_index=True)
    ex = ex[ex["role"] == "train"].reset_index(drop=True)      # groups are used only in the add-on contests (training)
    keys = ex[["host", "ref_date", "week", "role", "label_hw", "label_any"]].copy()
    keys["ref_date"] = pd.to_datetime(keys["ref_date"])
    keys["end_day"] = [F.to_day(r) - C.GAP for r in keys["ref_date"]]
    keys["label_hw_v5"] = keys["label_hw"]
    keys["label_hw_v4"] = keys["label_hw"]
    hosts = set(keys["host"])
    # name -> pc_key for the example PCs (computed here, never written with the salt); short host -> pc_key (unique)
    names = pd.concat([CON.execute(f"SELECT DISTINCT lower(trim(computer_name)) AS n FROM read_json(['{f}'], "
                                   "format='newline_delimited', columns={'computer_name': 'VARCHAR'}, ignore_errors=true) "
                                   "WHERE computer_name IS NOT NULL").df()
                       for f in files("device_daily_detail", "fleet_uniform")]).drop_duplicates("n")
    names["pc_key"] = [A.key(x, "pc") for x in names["n"]]
    CON.register("NK", names[names["pc_key"].isin(hosts)].reset_index(drop=True))
    reg = ST.pcs_v5()
    uniq = reg[reg["names_for_short_host"] == 1]
    CON.register("HK", uniq.loc[uniq["pc_key"].isin(hosts), ["host", "pc_key"]].reset_index(drop=True))
    CON.register("EH", pd.DataFrame({"pc_key": sorted(hosts)}))
    tel = CON.execute(f"""SELECT pc_key AS host, date FROM '{ST.FLEET / "telemetry"}/*.parquet'
        WHERE pc_key IN (SELECT pc_key FROM EH) AND date < DATE '{(SP.label_cutoff() + pd.Timedelta(days=1)).date()}'""").df()
    tel["date"] = pd.to_datetime(tel["date"])                 # PC-days only, example PCs only (memory)
    ctx = {"keys": keys, "tel": tel}
    log(f"examples {len(keys):,}; example PCs {len(hosts):,}; telemetry PC-days {len(tel):,}")
    summary = {}
    for name in a.groups.split(","):
        for group, feats, extra in GROUPS[name](ctx):
            G.write(group, keys, feats)
            hd = feats[f"{group}__has_data"].to_numpy() == 1
            cov = pd.Series(hd).groupby(keys["week"].to_numpy()).mean().round(4).to_dict()
            by_class = pd.Series(hd).groupby(keys["label_hw"].to_numpy()).mean().round(4).to_dict()
            r = {"group": group, "inputs": int(feats.shape[1]), "coverage_per_week": cov, "coverage_by_class": by_class,
                 "share_examples_without_data": float(1 - hd.mean()), **extra}
            (run / f"{group}.json").write_text(json.dumps(r, indent=1, default=str))
            summary[group] = {k: r[k] for k in ("inputs", "coverage_per_week", "coverage_by_class")}
            log(f"{group}: {r['inputs']} inputs, has data {hd.mean():.1%}, by class {by_class}")
    (run / "summary.json").write_text(json.dumps(summary, indent=1, default=str))


if __name__ == "__main__":
    main()
