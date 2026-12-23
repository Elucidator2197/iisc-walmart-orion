#!/usr/bin/env python3
"""Prompt 11e steps 2-4 (fleet folds only).

2. Two windows together: the 9 summaries of the 15 readings over the last 3, 7 or 14 days (window ending at the same
   day) beside the full 42-day window; one contest per length.
3. Compared with similar PCs: each reading's latest value (`last`) and trend (`slope`) as a z-score against the PCs of
   the same hardware model (profile_model), mean and standard deviation from the fold's training rows only; models
   with fewer training rows than a minimum fall back to the whole training fleet. Minimum tested: 5, 20, 50 rows.
4. Ratios, daily, then the 9 summaries over the window: crashes per day of uptime, performance events per day of
   uptime, system error events (fleet_agg, level Error / Critical) per day of uptime, disk free / disk size
   (device_daily_detail disk_total_space_gb), memory pressure / memory use. Uptime below 1 day counts as 1 day. Each
   ratio alone and all five together.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11e_common as P  # noqa: E402
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402
from orion_ew.features import features as F  # noqa: E402

SPAN = P.WINDOW["lookback"] - C.GAP


def step2(f):
    t = P.Timer("11e step 2 two windows")
    res = {}
    for k in (3, 7, 14):
        x, cov = F.feature_matrix(P.store(), f["host"].tolist(), f["end_day"].tolist(), k)
        res[f"last {k} days"] = P.contest(f, x, f"recent_{k}d", "11e step 2 two windows",
                                          f"9 summaries over the last {k} days beside the full window")
        res[f"last {k} days"]["rows_with_data"] = int((cov > 0).sum())
    P.save("11e_step2_two_windows", res)
    t.done()
    return res


def step3(f):
    t = P.Timer("11e step 3 similar PCs")
    cols = [f"{m}_{s}" for m in C.METRICS for s in ("last", "slope")]
    x = f[cols].to_numpy(float)
    mdl = f["profile_model"].to_numpy()
    res = {}
    for nmin in (5, 20, 50):
        res[f"min {nmin} rows"] = P.contest_folds(f, z_extra(f, nmin), f"model_z_min{nmin}", "11e step 3 similar PCs",
                                                  f"z of latest value and trend vs the same hardware model (min {nmin} training rows, else fleet)")
    P.save("11e_step3_similar_pcs", res)
    t.done()
    return res


def z_extra(f, nmin):
    """extra_fn(train_mask) -> z-scores of last / slope of the 15 readings vs the PC's hardware model (training rows)."""
    cols = [f"{m}_{s}" for m in C.METRICS for s in ("last", "slope")]
    x = f[cols].to_numpy(float)
    mdl = f["profile_model"].to_numpy()
    if True:
        def extra(tr, nmin=nmin):
            d = pd.DataFrame(x[tr], columns=cols)
            d["m"] = mdl[tr]
            g = d.groupby("m")
            mu, sd, n = g[cols].mean(), g[cols].std(), g.size()
            gm, gs = np.nanmean(x[tr], axis=0), np.nanstd(x[tr], axis=0)
            big = n[n >= nmin].index
            M = pd.DataFrame(np.tile(gm, (len(f), 1)), columns=cols)
            S = pd.DataFrame(np.tile(gs, (len(f), 1)), columns=cols)
            hit = pd.Series(mdl).isin(big).to_numpy()
            M.loc[hit, cols] = mu.reindex(mdl[hit]).to_numpy()
            S.loc[hit, cols] = sd.reindex(mdl[hit]).to_numpy()
            s = S.to_numpy()
            z = (x - M.to_numpy()) / np.where(s > 0, s, np.nan)
            return np.clip(z, -10, 10)
    return extra


def ratio_matrix(f):
    """The five daily ratios -> 9 summaries each over the window (45 inputs) and their names."""
    hosts = set(f["host"])
    tel = ST.telemetry_v5(until=P.SP.label_cutoff())
    tel = tel[tel["host"].isin(hosts)][["host", "date", "crash_count", "event_total", "uptime", "disk_free",
                                        "mem_pressure", "mem_util"]].copy()
    tel["date"] = pd.to_datetime(tel["date"])
    n = lambda c: ST._NUM.format(c=c)                                              # noqa: E731
    disk = P.raw_daily("device_daily_detail", ["computer_name", "load_date", "disk_total_space_gb"],
                       f"max({n('disk_total_space_gb')}) AS disk_total", hosts)
    sysev = P.raw_daily("system_events_daily_log", ["host", "day", "level", "n"],
                        "sum(TRY_CAST(r.n AS DOUBLE)) FILTER (WHERE r.level IN ('Error', 'Critical')) AS sys_errors", hosts,
                        pull="fleet_agg", keyed_by="host", weeks=[f"2026-W{w:02d}" for w in range(31, 40)])
    d = tel.merge(disk, on=["host", "date"], how="left").merge(sysev, on=["host", "date"], how="left")
    sys_cov = d["host"].isin(set(sysev["host"]))                     # fleet_agg covers the PC: no row = 0 errors
    d.loc[sys_cov & d["sys_errors"].isna() & (d["date"] >= "2026-07-27"), "sys_errors"] = 0.0
    up = np.maximum(d["uptime"].to_numpy(float), 1.0)
    R = pd.DataFrame({"host": d["host"], "date": d["date"],
                      "crash_per_uptime_day": d["crash_count"] / up, "events_per_uptime_day": d["event_total"] / up,
                      "sys_errors_per_uptime_day": d["sys_errors"] / up,
                      "disk_free_share": d["disk_free"] / d["disk_total"].where(d["disk_total"] > 0),
                      "mem_pressure_per_use": d["mem_pressure"] / d["mem_util"].where(d["mem_util"] > 0)})
    ms = [c for c in R.columns if c not in ("host", "date")]
    R[ms] = R[ms].replace([np.inf, -np.inf], np.nan).astype("float32")
    st = F.TelemetryStore(R, ms, set())
    x, cov = F.feature_matrix(st, f["host"].tolist(), f["end_day"].tolist(), SPAN)
    return x, ms


def step4(f):
    t = P.Timer("11e step 4 ratios")
    x, ms = ratio_matrix(f)
    cov_info = {m: float(np.isfinite(x[:, i * 9]).mean()) for i, m in enumerate(ms)}
    res = {"coverage_share_of_examples": cov_info}
    for i, m in enumerate(ms):
        res[m] = P.contest(f, x[:, i * 9:(i + 1) * 9], f"ratio_{m}", "11e step 4 ratios", f"ratio {m}: 9 summaries")
    res["all five"] = P.contest(f, x, "ratio_all", "11e step 4 ratios", "all five ratios: 45 inputs")
    P.save("11e_step4_ratios", res)
    t.done()
    return res


def main():
    f = P.base_frame()
    P.baseline(f)
    which = sys.argv[1:] or ["2", "3", "4"]
    if "2" in which:
        step2(f)
    if "3" in which:
        step3(f)
    if "4" in which:
        step4(f)


if __name__ == "__main__":
    main()
