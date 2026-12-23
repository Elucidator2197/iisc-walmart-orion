#!/usr/bin/env python3
"""Prompt 11c Step 1: Build extended training examples for W23-W34.

Uses the fleet telemetry (data/fleet/telemetry/<week>.parquet) with a 45-day feature
window ending 3 days before the Saturday reference. Labels come from DH tickets with
name links (data/fleet/ticket_links.parquet) in a 14-day window starting from Saturday.
Samples: every DH case + 50 healthy PCs per case (salted hash for reproducibility).

Outputs:
  data/examples_11c/<week>.parquet  (12 weekly parquet files)
  runs/2026-10-24_11c/step1_extended_examples.json
"""

import hashlib
import json
import sys
import time
import warnings
import zlib
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

# ── Configuration ──────────────────────────────────────────────────────────────
WEEKS = list(range(23, 35))  # W23 through W34
GAP = 3
LOOKBACK_SPAN = 45
MIN_COVERAGE = 7
PER_CASE = 50

METRICS = [
    "perf_score", "cpu_util", "cpu_kernel", "cpu_queue", "mem_util",
    "mem_pressure", "disk_pct", "disk_free", "uptime", "event_total",
    "event_netlat", "event_appcrash", "event_mem", "event_netoutage", "crash_count",
]
STATS = ("mean", "min", "max", "std", "first", "last", "delta", "slope", "cusum")
FEATURE_COLS = [f"{m}_{s}" for m in METRICS for s in STATS]
PROFILE_COLS = ["profile_model", "profile_manufacturer", "profile_chassis", "profile_os"]
PROFILE_ATTRS = {
    "profile_model": "model",
    "profile_manufacturer": "manufacturer",
    "profile_chassis": "chassis_type",
    "profile_os": "operating_system",
}
BAD_LOW = {"perf_score", "disk_free"}
SIGN = np.array([-1.0 if m in BAD_LOW else 1.0 for m in METRICS])
N_METRICS = len(METRICS)
N_STATS = len(STATS)

DATA = ROOT / "data"
FLEET = DATA / "fleet"
TELEMETRY_DIR = FLEET / "telemetry"
OUT_DIR = DATA / "examples_11c"
RUN_DIR = ROOT / "runs" / "2026-10-24_11c"
EPOCH = np.datetime64("1970-01-01", "D")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def to_day(ts):
    return int((np.datetime64(pd.Timestamp(ts).date(), "D") - EPOCH).astype(int))


def _u(key, salt):
    return int(hashlib.sha256(f"{key}|{salt}".encode()).hexdigest()[:15], 16) / 16 ** 15


# ── Feature computation ──────────────────────────────────────────────────────
def window_stats(days, vals, sign=SIGN):
    nm = vals.shape[1]
    out = np.full((nm, N_STATS), np.nan)
    n = len(days)
    if n == 0:
        return out.ravel()
    valid = ~np.isnan(vals)
    cnt = valid.sum(0)
    has = cnt > 0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        mean = np.nanmean(vals, 0)
        out[:, 0] = mean
        out[:, 1] = np.nanmin(vals, 0)
        out[:, 2] = np.nanmax(vals, 0)
        out[:, 3] = np.nanstd(vals, 0)
        med = np.nanmedian(vals, 0)
    first = vals[np.argmax(valid, 0), np.arange(nm)]
    last = vals[n - 1 - np.argmax(valid[::-1], 0), np.arange(nm)]
    out[:, 4] = np.where(has, first, np.nan)
    out[:, 5] = np.where(has, last, np.nan)
    out[:, 6] = out[:, 5] - out[:, 4]
    x = (days - days[0]).astype(float)[:, None] * valid
    xm = np.where(has, x.sum(0) / np.maximum(cnt, 1), 0.0)
    vz = np.where(valid, vals, 0.0)
    vm = np.where(has, mean, 0.0)
    dx = np.where(valid, x - xm, 0.0)
    sxx = (dx ** 2).sum(0)
    slope = np.where(sxx > 0, (dx * (vz - vm)).sum(0) / np.where(sxx > 0, sxx, 1), 0.0)
    out[:, 7] = np.where(has, slope, np.nan)
    dev = np.where(valid, sign * (vals - med), 0.0)
    running = np.zeros(nm)
    peak = np.zeros(nm)
    for row in dev:
        running = np.maximum(0.0, running + row)
        peak = np.maximum(peak, running)
    out[:, 8] = np.where(has, peak, np.nan)
    return out.ravel()


# ── Label tables (built once) ────────────────────────────────────────────────
def build_dh_label_table():
    links = pd.read_parquet(FLEET / "ticket_links.parquet")
    name_links = links[links["link_fleet"].isin(["full name", "text name", "short name"])][
        ["number", "pc_key_fleet"]
    ].dropna(subset=["pc_key_fleet"])
    dh_parts = []
    for w in range(23, 44):
        fp = DATA / "tickets" / f"2026-W{w:02d}.parquet"
        if not fp.exists():
            continue
        t = pd.read_parquet(fp, columns=["number", "opened_at_ts", "is_device_health", "issue_type", "resolution"])
        dh_parts.append(t[t["is_device_health"] == True][["number", "opened_at_ts", "issue_type", "resolution"]])
    dh_all = pd.concat(dh_parts, ignore_index=True)
    dh_linked = dh_all.merge(name_links, on="number", how="inner")
    dh_linked["opened_at"] = pd.to_datetime(dh_linked["opened_at_ts"]).dt.normalize()
    return dh_linked


def build_any_ticket_table():
    links = pd.read_parquet(FLEET / "ticket_links.parquet")
    name_links = links[links["link_fleet"].isin(["full name", "text name", "short name"])][
        ["number", "pc_key_fleet"]
    ].dropna(subset=["pc_key_fleet"])
    parts = []
    for w in range(23, 44):
        fp = DATA / "tickets" / f"2026-W{w:02d}.parquet"
        if not fp.exists():
            continue
        parts.append(pd.read_parquet(fp, columns=["number", "opened_at_ts"]))
    all_t = pd.concat(parts, ignore_index=True)
    linked = all_t.merge(name_links, on="number", how="inner")
    linked["opened_at"] = pd.to_datetime(linked["opened_at_ts"]).dt.normalize()
    return linked


# ── Profile codes ─────────────────────────────────────────────────────────────
_pcs_df_cache = None
_hist_cache = None


def compute_profile_codes(hosts, ref_sat):
    global _pcs_df_cache, _hist_cache
    if _pcs_df_cache is None:
        _pcs_df_cache = pd.read_parquet(FLEET / "pcs.parquet").set_index("pc_key")
    if _hist_cache is None:
        hist_path = FLEET / "profile_history.parquet"
        if hist_path.exists():
            hist = pd.read_parquet(hist_path)
            _hist_cache = hist.assign(
                host=hist["host"].astype(str), day=hist["day"].astype("int64")
            ).sort_values(["host", "day"])
        else:
            _hist_cache = pd.DataFrame()

    end_day = to_day(ref_sat) - GAP
    m_df = None
    first = pd.DataFrame()
    if len(_hist_cache) > 0:
        h = _hist_cache
        first = h.drop_duplicates("host").set_index("host")
        q = pd.DataFrame({
            "host": pd.Series(list(hosts), dtype=str),
            "day": np.full(len(hosts), end_day, dtype="int64"),
            "i": np.arange(len(hosts)),
        })
        m_df = pd.merge_asof(
            q.sort_values("day"), h.sort_values("day"),
            on="day", by="host", direction="backward"
        ).sort_values("i").reset_index(drop=True)

    out = np.zeros((len(hosts), len(PROFILE_COLS)))
    host_list = list(hosts)
    for j, (pcol, attr) in enumerate(PROFILE_ATTRS.items()):
        vals = np.full(len(hosts), None, dtype=object)
        if m_df is not None and attr in m_df.columns:
            vals = m_df[attr].to_numpy(dtype=object)
            miss = pd.isna(vals)
            if len(first) > 0 and attr in first.columns:
                fallback1 = pd.Series(np.array(host_list)).map(first[attr])
                vals[miss] = fallback1[miss].to_numpy(dtype=object)
                miss = pd.isna(vals)
        if attr in _pcs_df_cache.columns:
            fallback2 = pd.Series(host_list).map(_pcs_df_cache[attr])
            still_miss = pd.isna(vals)
            vals[still_miss] = fallback2[still_miss].to_numpy(dtype=object)
        strs = pd.Series(vals).where(pd.notna(vals), "unknown").astype(str).str.strip().str.lower()
        out[:, j] = [zlib.crc32(x.encode()) for x in strs]
    return out


# ── Telemetry loading ─────────────────────────────────────────────────────────
def tel_weeks_for_window(ref_sat, span=LOOKBACK_SPAN, gap=GAP):
    end_date = ref_sat - timedelta(days=gap)
    start_date = end_date - timedelta(days=span)
    weeks = set()
    d = start_date
    while d <= end_date:
        iso = d.isocalendar()
        weeks.add(f"{iso[0]}-W{iso[1]:02d}")
        d += timedelta(days=7)
    iso_end = end_date.isocalendar()
    weeks.add(f"{iso_end[0]}-W{iso_end[1]:02d}")
    return sorted(weeks)


def load_telemetry_indexed(tel_week_strs, keep_pcs, end_day, span):
    """Load telemetry, filter to keep_pcs and window, return indexed by PC."""
    start_day = end_day - span
    parts = []
    for wk in tel_week_strs:
        fp = TELEMETRY_DIR / f"{wk}.parquet"
        if not fp.exists():
            continue
        df = pd.read_parquet(fp, columns=["pc_key", "date"] + METRICS)
        df = df[df["pc_key"].isin(keep_pcs)]
        parts.append(df)
    if not parts:
        return {}, {}
    tel = pd.concat(parts, ignore_index=True).sort_values(["pc_key", "date"]).reset_index(drop=True)
    days_arr = ((tel["date"].values.astype("datetime64[D]") - EPOCH).astype(int))
    in_window = (days_arr >= start_day) & (days_arr <= end_day)
    tel = tel[in_window].sort_values(["pc_key", "date"]).reset_index(drop=True)
    days_arr = ((tel["date"].values.astype("datetime64[D]") - EPOCH).astype(int))
    vals_arr = tel[METRICS].to_numpy(dtype=np.float64)
    hosts = tel["pc_key"].to_numpy()
    changes = np.flatnonzero(np.r_[True, hosts[1:] != hosts[:-1], True])
    # Index: pc -> (days, vals)
    index = {}
    for idx in range(len(changes) - 1):
        a, b = changes[idx], changes[idx + 1]
        index[hosts[a]] = (days_arr[a:b], vals_arr[a:b])
    # Coverage
    coverage = {pc: len(d) for pc, (d, v) in index.items()}
    return index, coverage


# ── Sampling ──────────────────────────────────────────────────────────────────
def sample_controls(dh_count, healthy_candidates, per_case=PER_CASE):
    if dh_count == 0 or not healthy_candidates:
        return healthy_candidates, 1.0
    n_target = per_case * dh_count
    rate = min(1.0, n_target / len(healthy_candidates))
    selected = [h for h in healthy_candidates if _u(h, "v6-sample") < rate]
    return selected, 1.0 / rate if rate > 0 else 1.0


# ── Build one week ────────────────────────────────────────────────────────────
def build_week(week_num, dh_table, any_table, population_pcs):
    wk_str = f"2026-W{week_num:02d}"
    ref_sat = date.fromisocalendar(2026, week_num, 6)
    ref_ts = pd.Timestamp(ref_sat)
    end_day = to_day(ref_sat) - GAP

    tel_weeks = tel_weeks_for_window(ref_sat)
    log(f"  {wk_str}: Sat={ref_sat}, loading telemetry {tel_weeks[0]}..{tel_weeks[-1]}")

    # ── Step 1: Get DH PCs for this week's label window ──
    label_start = ref_ts
    label_end = ref_ts + pd.Timedelta(days=13)
    dh_mask = (
        (dh_table["opened_at"] >= label_start)
        & (dh_table["opened_at"] <= label_end)
        & dh_table["pc_key_fleet"].isin(population_pcs)
    )
    dh_hits = dh_table[dh_mask].sort_values("opened_at").drop_duplicates("pc_key_fleet", keep="first")
    dh_pcs = set(dh_hits["pc_key_fleet"])

    # Any-ticket PCs
    any_mask = (
        (any_table["opened_at"] >= label_start)
        & (any_table["opened_at"] <= label_end)
        & any_table["pc_key_fleet"].isin(population_pcs)
    )
    any_ticket_pcs = set(any_table.loc[any_mask, "pc_key_fleet"])

    # ── Step 2: Quick coverage scan - load ALL population telemetry just to count days ──
    t0 = time.time()
    coverage_all = {}
    start_day = end_day - LOOKBACK_SPAN
    for wk in tel_weeks:
        fp = TELEMETRY_DIR / f"{wk}.parquet"
        if not fp.exists():
            continue
        df = pd.read_parquet(fp, columns=["pc_key", "date"])
        df = df[df["pc_key"].isin(population_pcs)]
        days = ((df["date"].values.astype("datetime64[D]") - EPOCH).astype(int))
        in_win = (days >= start_day) & (days <= end_day)
        for pc in df.loc[in_win, "pc_key"].values:
            coverage_all[pc] = coverage_all.get(pc, 0) + 1
    eligible_pcs = {pc for pc, c in coverage_all.items() if c >= MIN_COVERAGE}
    log(f"  {wk_str}: coverage scan: {len(eligible_pcs):,} eligible PCs ({time.time()-t0:.1f}s)")

    dh_with_features = sorted(dh_pcs & eligible_pcs)
    log(f"  {wk_str}: {len(dh_pcs)} DH in label window, {len(dh_with_features)} with features")

    # ── Step 3: Sample healthy ──
    healthy_candidates = sorted(eligible_pcs - set(dh_with_features))
    sampled_healthy, sample_wt = sample_controls(len(dh_with_features), healthy_candidates)
    log(f"  {wk_str}: {len(sampled_healthy)} healthy sampled (wt={sample_wt:.3f})")

    if not dh_with_features and not sampled_healthy:
        return None, {"week": wk_str, "dh_cases": 0, "healthy": 0, "total": 0}

    # ── Step 4: Load full telemetry ONLY for selected PCs ──
    selected_pcs = set(dh_with_features) | set(sampled_healthy)
    t0 = time.time()
    tel_index, tel_cov = load_telemetry_indexed(tel_weeks, selected_pcs, end_day, LOOKBACK_SPAN)
    log(f"  {wk_str}: loaded telemetry for {len(tel_index):,} selected PCs ({time.time()-t0:.1f}s)")

    # ── Step 5: Compute features only for selected PCs ──
    t0 = time.time()
    dh_lookup = dh_hits.set_index("pc_key_fleet")
    all_pcs = dh_with_features + sampled_healthy
    feat_matrix = np.full((len(all_pcs), len(FEATURE_COLS)), np.nan)
    meta_rows = []
    valid_idx = []

    for i, pc in enumerate(all_pcs):
        if pc not in tel_index:
            continue
        d, v = tel_index[pc]
        if len(d) < MIN_COVERAGE:
            continue
        feat_matrix[i] = window_stats(d, v)
        is_dh = pc in dh_pcs
        if is_dh and pc in dh_lookup.index:
            row = dh_lookup.loc[pc]
            if isinstance(row, pd.DataFrame):
                row = row.iloc[0]
            itype = row.get("issue_type", "Hardware Fault")
            resol = row.get("resolution", "None")
            inc = row.get("number", "")
        else:
            itype = "None"
            resol = "None"
            inc = ""
        meta_rows.append({
            "host": pc,
            "ref_date": ref_ts,
            "label_any": 1 if (is_dh or pc in any_ticket_pcs) else 0,
            "label_hw": 1 if is_dh else 0,
            "issue_type": itype if pd.notna(itype) else "None",
            "resolution": resol if pd.notna(resol) else "None",
            "incident_number": inc if pd.notna(inc) else "",
            "source": "incident" if is_dh else "control",
            "role": "train",
            "pull": "fleet_uniform",
            "week": wk_str,
            "sample_weight": 1.0 if is_dh else sample_wt,
            "coverage_days": int(len(d)),
        })
        valid_idx.append(i)
    log(f"  {wk_str}: {len(valid_idx)} features computed ({time.time()-t0:.1f}s)")

    if not valid_idx:
        return None, {"week": wk_str, "dh_cases": 0, "healthy": 0, "total": 0}

    meta = pd.DataFrame(meta_rows)
    feat_df = pd.DataFrame(feat_matrix[valid_idx], columns=FEATURE_COLS)

    # ── Step 6: Profile codes ──
    t0 = time.time()
    profile_codes = compute_profile_codes(meta["host"].tolist(), ref_sat)
    profile_df = pd.DataFrame(profile_codes, columns=PROFILE_COLS)
    log(f"  {wk_str}: profile codes ({time.time()-t0:.1f}s)")

    out = pd.concat([meta, feat_df, profile_df], axis=1)
    out["ref_date"] = pd.to_datetime(out["ref_date"])
    out["label_any"] = out["label_any"].astype("int64")
    out["label_hw"] = out["label_hw"].astype("int64")
    out["coverage_days"] = out["coverage_days"].astype("int64")

    stats = {
        "week": wk_str,
        "saturday": str(ref_sat),
        "label_window": f"{label_start.date()} to {label_end.date()}",
        "dh_cases": int(out["label_hw"].sum()),
        "label_any_cases": int(out["label_any"].sum()),
        "healthy": int((out["label_hw"] == 0).sum()),
        "total": len(out),
        "sample_weight": round(float(sample_wt), 4),
        "pcs_with_features": len(eligible_pcs),
        "columns": out.shape[1],
    }
    return out, stats


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    log("Prompt 11c Step 1: Build extended training examples (W23-W34)")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RUN_DIR.mkdir(parents=True, exist_ok=True)

    pcs = pd.read_parquet(FLEET / "pcs.parquet", columns=["pc_key", "in_population"])
    population = set(pcs[pcs["in_population"] == True]["pc_key"])
    log(f"Population: {len(population):,} PCs")

    log("Building DH label table (name links only)...")
    t0 = time.time()
    dh_table = build_dh_label_table()
    log(f"  {len(dh_table):,} DH name-linked tickets ({time.time()-t0:.1f}s)")

    log("Building any-ticket table...")
    t0 = time.time()
    any_table = build_any_ticket_table()
    log(f"  {len(any_table):,} any name-linked tickets ({time.time()-t0:.1f}s)")

    all_stats = []
    for w in WEEKS:
        wk_str = f"2026-W{w:02d}"
        log(f"\n{'='*60}")
        log(f"Building {wk_str}...")
        t0 = time.time()
        out, stats = build_week(w, dh_table, any_table, population)
        elapsed = time.time() - t0
        stats["elapsed_seconds"] = round(elapsed, 1)
        all_stats.append(stats)

        if out is not None:
            out_path = OUT_DIR / f"{wk_str}.parquet"
            out.to_parquet(out_path, index=False, compression="zstd")
            log(f"  => {out_path.name}: {len(out)} rows, {out.shape[1]} cols ({elapsed:.1f}s)")

    summary = {
        "prompt": "Prompt 11c",
        "step": "Step 1: Extended training examples",
        "weeks_built": [f"2026-W{w:02d}" for w in WEEKS],
        "settings": {
            "feature_window_days": LOOKBACK_SPAN,
            "gap_days": GAP,
            "min_coverage_days": MIN_COVERAGE,
            "label_window_days": 14,
            "healthy_per_dh_case": PER_CASE,
            "link_type": "name links only (full name, text name, short name)",
        },
        "per_week": all_stats,
    }
    out_json = RUN_DIR / "step1_extended_examples.json"
    out_json.write_text(json.dumps(summary, indent=1, default=str))
    log(f"\nSummary -> {out_json}")

    log(f"\n{'Week':9s} | {'DH':>5s} | {'Healthy':>7s} | {'Total':>6s} | {'Time':>6s}")
    log("-" * 50)
    for s in all_stats:
        log(f"{s['week']:9s} | {s['dh_cases']:5d} | {s['healthy']:7d} | {s['total']:6d} | {s['elapsed_seconds']:5.1f}s")


if __name__ == "__main__":
    main()
