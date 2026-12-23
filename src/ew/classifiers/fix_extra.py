"""The earlier study's feature sets (STEP 3C check 10f): the 135 telemetry inputs with and without the 28 extra Orion metrics, as inputs of the fix-classifier contest.

The earlier fix study (`_archive/old_src/orion_ew/selection/root_cause.py`, `feature_sets()`) asked whether extra Orion tables help name the fix of a predicted incident. It took the
9 methods of `FS_PANEL` (5 retrieval measures, 4 telemetry classifiers) with the 3 prior blends, on 11 sets of inputs: the base telemetry, base + all extra tables, the extra tables
alone, and base + each of 8 groups (performance categories, system event log, disk hygiene / SMART, battery, driver errors, application performance, top processes, Wi-Fi). Each of the
28 extra metrics is a per-PC daily value; a window of nine summaries (ew.cases.features.window_stats) turns it into 9 inputs, as for the 15 core readings. Only incident devices had
these tables, so the study kept the cases with at least one day of extra data in the window; every feature set was scored on those same cases (`feature_set_rows`: 11 x 33 = 363).

Here the same sets are the `feature_set` setting of the candidates whose name ends in `_device_extra` (the device-scope board, on the tickets whose case row has extra data). Their daily
values are built from the raw tables of data/raw/orion for the PCs of the case rows (`build`), with the rules of the earlier code (`_archive/old_src/orion_ew/data/store.py`
`extra_metrics_v5`): categories are the worst health status of the day (good 0, fair 1, poor 2, very poor 3), system events are counted by distinct event identity per day, hygiene and
battery values are parsed from the JSON and capacity fields. Differences from the earlier code: a count is 0 only on a day the table has a row (no fill from another table), and the
days read are those up to the frame cut-off (`extra.last_day`). The window of a case row ends `gap_days` before its reference day and is `feature_span` days long, like the 135 inputs.
No message text is read (the system events use source, level, event ID and time only). Settings: `tickets.old_study.extra` of configs/contests/fix_classifier.yaml.
"""

from __future__ import annotations

import glob
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

from ew.cases import features as F
from ew.core import paths

PREFIX = "x_"
HOW_MIN = ("bat_health_pct", "wifi_signal")                       # combined with min (a lower value is worse); every other metric with max
TABLES = ("device_performance_category_daily_detail", "system_events_daily_log", "hygiene_checks_daily_summary", "battery_daily_detail", "device_driver_errors_daily_detail",
          "application_performance_daily_summary", "top_process_metric_daily_detail", "wireless_network_daily_detail")
COLUMNS = {
    "device_performance_category_daily_detail": ("computer_name", "load_date", "performance_key", "health_status"),
    "system_events_daily_log": ("computer_name", "load_date", "time_created", "level", "source", "event_id"),
    "hygiene_checks_daily_summary": ("computer_name", "load_date", "status", "additional_data"),
    "battery_daily_detail": ("computer_name", "load_date", "battery_cycle_count", "designed_capacity_mwh", "current_full_charge_capacity_mwh"),
    "device_driver_errors_daily_detail": ("computer_name", "load_date", "driver_id"),
    "application_performance_daily_summary": ("computer_name", "load_date", "application_name", "metric_name", "metric_value"),
    "top_process_metric_daily_detail": ("computer_name", "load_date", "metric_category", "metric"),
    "wireless_network_daily_detail": ("computer_name", "load_date", "ssid", "signal_strength"),
}
SYSTEM = {"sys_storage_err": "source = 'Microsoft-Windows-StorDiag' AND level = 'Error'",
          "sys_whea": "source = 'Microsoft-Windows-WHEA-Logger'",
          "sys_unexpected_shutdown": "source = 'Microsoft-Windows-Kernel-Power' AND event_id = '41'",
          "sys_update_fail": "source = 'Microsoft-Windows-WindowsUpdateClient' AND event_id = '20'",
          "sys_pnp_warn": "source = 'Microsoft-Windows-Kernel-PnP' AND level = 'Warning'",
          "sys_cpu_throttle": "source = 'Microsoft-Windows-Kernel-Processor-Power' AND event_id = '37'",
          "sys_acpi_err": "source = 'ACPI'",
          "sys_driver_critical": "source = 'Microsoft-Windows-DriverFrameworks-UserMode' AND level = 'Critical'",
          "sys_errors_total": "level IN ('Error', 'Critical')"}
# an Orion value as a number (buckets, 'less than', units, sentinels, signs): the one rule of ew.data.addon_tables (step 14: signed, -99999 / 99999 are missing)
from ew.data.addon_tables import NUM  # noqa: E402


def settings(tickets_cfg: Mapping[str, Any]) -> Dict[str, Any]:
    return dict(tickets_cfg["old_study"]["extra"])


def metrics(es: Mapping[str, Any]) -> List[str]:
    return [m for g in es["groups"].values() for m in g]


def columns_of(metric_list: Sequence[str]) -> List[str]:
    return [f"{PREFIX}{m}_{s}" for m in metric_list for s in F.STATS]


def feature_sets(es: Mapping[str, Any]) -> Dict[str, Dict[str, Any]]:
    """{slug: {label, base, groups}} in the order of the earlier study: base, base + all extra tables, extra tables only, then base + each group."""
    groups = list(es["groups"])
    out = {"base": {"label": "Base (15 metrics, current)", "base": True, "groups": []},
           "base_all_extra": {"label": "Base + all extra tables", "base": True, "groups": groups},
           "extra_only": {"label": "Extra tables only", "base": False, "groups": groups}}
    for g in groups:
        out[f"base_{g}"] = {"label": f"Base + {es['labels'][g]}", "base": True, "groups": [g]}
    return out


def input_columns(feature_set: str, es: Mapping[str, Any]) -> List[str]:
    """The columns of the case table that form one feature set: the 135 core inputs, then the nine summaries of each metric of the groups."""
    fs = feature_sets(es)
    if feature_set not in fs:
        raise ValueError(f"unknown feature set '{feature_set}' (known: {sorted(fs)})")
    spec = fs[feature_set]
    cols = list(F.FEATURE_COLS) if spec["base"] else []
    return cols + columns_of([m for g in spec["groups"] for m in es["groups"][g]])


# ----------------------------------------------------------------------------------------------------------------------------- building the daily values
def _metric_sql(table: str, es: Mapping[str, Any]) -> str:
    n = lambda c: NUM.format(c=c)                                                                  # noqa: E731
    if table == "device_performance_category_daily_detail":
        health = " ".join(f"WHEN '{k}' THEN {v}" for k, v in es["health"].items())
        return ", ".join(f"max(CASE WHEN trim(performance_key) = '{k}' THEN CASE lower(trim(health_status)) {health} END END) AS {m}" for k, m in es["category_keys"].items())
    if table == "system_events_daily_log":
        ident = "coalesce(time_created, '') || '|' || coalesce(event_id, '') || '|' || coalesce(source, '')"
        return ", ".join(f"count(DISTINCT CASE WHEN {c} THEN {ident} END) AS {m}" for m, c in SYSTEM.items())
    if table == "hygiene_checks_daily_summary":
        js = lambda k: f"CASE WHEN starts_with(trim(additional_data), '{{') THEN {n(f'json_extract_string(trim(additional_data), {chr(39)}$.{k}{chr(39)})')} END"   # noqa: E731
        return (f"max({js('totalDiskErrors')}) AS hyg_disk_errors, max({js('smartErrors')}) AS hyg_smart_errors, max({js('badBlockPercent')}) AS hyg_bad_block_pct, "
                f"count(*) FILTER (WHERE trim(status) = 'Non-Compliant') AS hyg_noncompliant")
    if table == "battery_daily_detail":
        return (f"min(100 * {n('current_full_charge_capacity_mwh')} / nullif({n('designed_capacity_mwh')}, 0)) AS bat_health_pct, max({n('battery_cycle_count')}) AS bat_cycles")
    if table == "device_driver_errors_daily_detail":
        return "count(DISTINCT CASE WHEN coalesce(driver_id, '') NOT IN ('', '[no results]') THEN driver_id END) AS drv_errors"
    if table == "application_performance_daily_summary":
        return (f"count(DISTINCT CASE WHEN metric_name = 'Daily Application Crashes' AND {n('metric_value')} > 0 THEN application_name END) AS app_crashing_apps, "
                f"max(CASE WHEN metric_name = 'Average Daily Memory' THEN {n('metric_value')} END) AS app_max_mem")
    if table == "top_process_metric_daily_detail":
        return f"max(CASE WHEN metric_category = 'Avg CPU Kernel' THEN {n('metric')} END) AS proc_max_kernel"
    if table == "wireless_network_daily_detail":
        return f"min(CASE WHEN ssid IS DISTINCT FROM ':Wired:' THEN {n('signal_strength')} END) AS wifi_signal"
    raise ValueError(table)


def _read_table(table: str, files: List[str], hosts: Sequence[str], last_day: str, es: Mapping[str, Any], con) -> pd.DataFrame:
    spec = ", ".join(f"'{c}': 'VARCHAR'" for c in COLUMNS[table])
    con.register("HS", pd.DataFrame({"h": sorted({h.lower() for h in hosts})}))
    return con.execute(f"""
        SELECT lower(trim(computer_name)) AS name, substr(load_date, 1, 10) AS day, {_metric_sql(table, es)}
        FROM read_json({files}, format='newline_delimited', columns={{{spec}}}, ignore_errors=true)
        WHERE split_part(lower(trim(computer_name)), '.', 1) IN (SELECT h FROM HS) AND substr(load_date, 1, 10) <= '{last_day}' AND length(load_date) >= 10
        GROUP BY 1, 2""").df()


def _combine(frames: List[pd.DataFrame], metric_list: Sequence[str]) -> pd.DataFrame:
    """One row per (pc_key, day): the metrics of every table and pull, combined with max (min for the two lower-is-worse metrics)."""
    if not frames:
        return pd.DataFrame(columns=["pc_key", "date"] + list(metric_list))
    d = pd.concat(frames, ignore_index=True)
    agg = {m: ("min" if m in HOW_MIN else "max") for m in metric_list if m in d.columns}
    out = d.groupby(["pc_key", "date"], as_index=False).agg(agg)
    for m in metric_list:
        if m not in out:
            out[m] = np.nan
    return out[["pc_key", "date"] + list(metric_list)]


def store_dir() -> Path:
    return paths.get_features_dir() / "fix_extra"


def build(pc_keys: Sequence[str], es: Mapping[str, Any], raw_dir: Optional[Path] = None, out_dir: Optional[Path] = None, last_day: Optional[str] = None, con=None, log=print) -> Optional[Path]:
    """Daily extra metrics of the PCs `pc_keys` from the raw tables, written as one part file next to a list of the PCs it was asked for. Returns the part, or None when nothing is asked."""
    from ew.cases import folds as FO
    from ew.data.build_store import connect
    from ew.detectors.log import l0
    out_dir = out_dir or store_dir()
    last_day = last_day or es["last_day"]
    FO.assert_day_readable(pd.Timestamp(last_day))
    if not len(pc_keys):
        return None
    raw = raw_dir or paths.get_raw_dir() / "orion"
    reg = l0.registry_groups()
    want = set(pc_keys)
    hosts = reg[reg["pc_key"].isin(want)]["host"].dropna().astype(str).tolist()
    own = con is None
    con = con or connect(None, memory="6GB")
    metric_list = metrics(es)
    frames = []
    for table in TABLES:
        files = sorted(f for p in es["pulls"] for f in glob.glob(str(raw / table / "*" / f"{p}.jsonl.gz")))
        if not files:
            continue
        df = _read_table(table, files, hosts, last_day, es, con)
        log(f"  {table}: {len(df):,} PC-days")
        if df.empty:
            continue
        keys = l0.names_to_pc_keys(df["name"].unique().tolist(), reg)
        df["pc_key"] = df["name"].map(keys)
        df = df[df["pc_key"].isin(want)].drop(columns="name").rename(columns={"day": "date"})
        frames.append(df)
    if own:
        con.close()
    daily = _combine(frames, metric_list)
    daily["date"] = pd.to_datetime(daily["date"], errors="coerce")
    daily = daily.dropna(subset=["date"]).sort_values(["pc_key", "date"]).reset_index(drop=True)
    for m in metric_list:
        daily[m] = daily[m].astype("float32").replace([np.inf, -np.inf], np.nan)
    out_dir.mkdir(parents=True, exist_ok=True)
    n = len(list(out_dir.glob("part_*_pcs.parquet")))
    part = out_dir / f"part_{n:04d}.parquet"
    daily.to_parquet(part.with_name(part.name + ".tmp"), index=False)
    part.with_name(part.name + ".tmp").replace(part)
    pd.DataFrame({"pc_key": sorted(want)}).to_parquet(out_dir / f"part_{n:04d}_pcs.parquet", index=False)
    return part


def load_daily(pc_keys: Sequence[str], es: Mapping[str, Any], out_dir: Optional[Path] = None, **kw) -> pd.DataFrame:
    """The daily metrics of the PCs asked for; the PCs no part file has been asked for yet are built first (one part for all of them)."""
    out_dir = out_dir or store_dir()
    asked = set()
    for f in sorted(out_dir.glob("part_*_pcs.parquet")):
        asked |= set(pd.read_parquet(f)["pc_key"])
    todo = sorted(set(pc_keys) - asked)
    if todo:
        build(todo, es, out_dir=out_dir, **kw)
    parts = [pd.read_parquet(f) for f in sorted(out_dir.glob("part_*.parquet")) if not f.name.endswith("_pcs.parquet")]
    metric_list = metrics(es)
    if not parts:
        return pd.DataFrame(columns=["pc_key", "date"] + metric_list)
    d = pd.concat(parts, ignore_index=True)
    d = d[d["pc_key"].isin(set(pc_keys))]
    return _combine([d], metric_list)


# ----------------------------------------------------------------------------------------------------------------------------- the windows of the case rows
def window_matrix(daily: pd.DataFrame, pcs: Sequence[str], end_days: Sequence[int], span: int, es: Mapping[str, Any]) -> Tuple[np.ndarray, np.ndarray]:
    """([n x 28 * 9] summaries of the days [end - span, end], days with a row in the window [n]); NaN where a metric has no value in the window."""
    ml = metrics(es)
    sign = np.array([-1.0 if m in set(es["bad_low"]) else 1.0 for m in ml])
    days_all = (pd.to_datetime(daily["date"]).values.astype("datetime64[D]") - F.EPOCH).astype(int) if len(daily) else np.array([], dtype=int)
    vals_all = daily[ml].to_numpy(dtype=np.float64) if len(daily) else np.zeros((0, len(ml)))
    pcs_all = daily["pc_key"].to_numpy() if len(daily) else np.array([], dtype=object)
    index: Dict[str, Tuple[np.ndarray, np.ndarray]] = {}
    if len(pcs_all):
        order = np.lexsort((days_all, pcs_all))
        pcs_all, days_all, vals_all = pcs_all[order], days_all[order], vals_all[order]
        bounds = np.flatnonzero(np.r_[True, pcs_all[1:] != pcs_all[:-1], True])
        index = {pcs_all[a]: (days_all[a:b], vals_all[a:b]) for a, b in zip(bounds[:-1], bounds[1:])}
    X = np.full((len(pcs), len(ml) * F.N_STATS), np.nan)
    cov = np.zeros(len(pcs), dtype=int)
    for i, (pc, end) in enumerate(zip(pcs, end_days)):
        if pc not in index:
            continue
        d, v = index[pc]
        m = (d >= int(end) - span) & (d <= int(end))
        cov[i] = int(m.sum())
        if cov[i]:
            X[i] = F.window_stats(d[m], v[m], sign)
    return X, cov


def attach(train: pd.DataFrame, valid: pd.DataFrame, es: Mapping[str, Any], daily: Optional[pd.DataFrame] = None, gap: Optional[int] = None, span: Optional[int] = None
           ) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """The tables with the extra inputs (`x_<metric>_<summary>` columns) and `has_extra` (at least one day with extra data in the window). Training rows are those with a case row
    (`has_telemetry`, window of `case_pc_key` and `case_ref_day`); validation rows use their own `pc_key` and `ref_day`."""
    if gap is None or span is None:
        from ew.cases import frame as FR
        s = FR.FrameSettings()
        gap, span = s.gap_days, s.feature_span
    has_tr = train["has_telemetry"].to_numpy(dtype=bool)
    tr_pc = train["case_pc_key"].astype(str).to_numpy()[has_tr]
    tr_end = np.array([F.to_day(r) - gap for r in train["case_ref_day"].to_numpy()[has_tr]], dtype=int)
    va_pc = valid["pc_key"].astype(str).to_numpy()
    va_end = np.array([F.to_day(r) - gap for r in valid["ref_day"].to_numpy()], dtype=int)
    if daily is None:
        daily = load_daily(sorted(set(tr_pc) | set(va_pc)), es)
    cols = columns_of(metrics(es))
    x_tr, c_tr = window_matrix(daily, tr_pc, tr_end, span, es)
    x_va, c_va = window_matrix(daily, va_pc, va_end, span, es)
    full_tr = np.full((len(train), len(cols)), np.nan)
    full_tr[has_tr] = x_tr
    cov_tr = np.zeros(len(train), dtype=int)
    cov_tr[has_tr] = c_tr
    train = pd.concat([train.reset_index(drop=True), pd.DataFrame(full_tr, columns=cols)], axis=1)
    valid = pd.concat([valid.reset_index(drop=True), pd.DataFrame(x_va, columns=cols)], axis=1)
    train["has_extra"], valid["has_extra"] = cov_tr > 0, c_va > 0
    return train, valid
