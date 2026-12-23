#!/usr/bin/env python3
"""Prompt 11e step 6: names as inputs (fleet folds only).

(a) yes / no flags for the 20, 50 or 100 most common OS builds (operating_system_build_number of the PC's latest
    device_daily_detail row on or before the window end, fleet_uniform raw files); "most common" counted on the
    fold's training rows only. Drivers and apps: NOT POSSIBLE on the fleet - the fleet pull of their tables (fleet_agg,
    Prompt 10b) kept only daily counts per PC, no names (see the step 6 note: a names pull, its cost and the 403).
(b) flags for drivers / apps that changed version in the last 7 / 14 / 30 days: NOT POSSIBLE (no names, same reason).
(c) count of installed versions with a high ticket rate: NOT POSSIBLE (no names, same reason).
Training-week ticket rate of hardware model, make, chassis and OS (codes as of the window end), per fold from the
training rows (leave-one-out on training rows), values with fewer training rows than a cut-off grouped as 'other'
(their pooled rate); cut-off tested: 5, 10, 20, 50, 100 rows; smoothing towards the training rate tested: m = 0
(none) and m = 20 (the profile group's value).
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11e_common as P  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402
from orion_ew.features import features as F  # noqa: E402

ATTR = ["profile_model", "profile_manufacturer", "profile_chassis", "profile_os"]


def os_builds(f):
    d = P.raw_daily("device_daily_detail", ["computer_name", "load_date", "operating_system_build_number"],
                    "max(trim(operating_system_build_number)) AS build", set(f["host"]))
    d = d[d["build"].notna() & (d["build"] != "") & ~d["build"].str.lower().str.startswith(("[no results]", "not available"))]
    q = pd.DataFrame({"i": np.arange(len(f)), "host": f["host"].to_numpy(),
                      "day": pd.to_datetime([F.from_day(x) for x in f["end_day"]])}).sort_values("day")
    d = d.sort_values("date").rename(columns={"date": "day"})
    d["day"] = d["day"].astype("datetime64[ns]")
    q["day"] = q["day"].astype("datetime64[ns]")
    m = pd.merge_asof(q, d[["host", "day", "build"]], on="day", by="host", direction="backward",
                      tolerance=pd.Timedelta(days=30)).sort_values("i")
    return m["build"].to_numpy(dtype=object)


def _rate_table(v, y, idx, cut, m_, p0):
    g = pd.DataFrame({"v": v[idx], "y": y[idx]}).groupby("v")["y"].agg(["sum", "count"])
    rare = g["count"] < cut
    other = (g.loc[rare, "sum"].sum(), g.loc[rare, "count"].sum())
    return g[~rare], other


def _apply(v, tab, other, m_, p0):
    common, (os_, on_) = tab, other
    s = pd.Series(v).map(common["sum"]).to_numpy(float)
    n = pd.Series(v).map(common["count"]).to_numpy(float)
    isr = np.isnan(n)                                        # rare or unseen in the rate rows -> 'other'
    s[isr], n[isr] = os_, on_
    return (s + m_ * p0) / np.maximum(n + m_, 1e-9) if m_ else np.where(n > 0, s / np.maximum(n, 1e-9), p0)


def rates(f, tr, cut, m_, k=5):
    """Validation rows: rates from all training rows. Training rows: cross-fitted (k-fold within the training rows),
    so no row's own label is in its rate (leave-one-out was tried first and inverts the signal: see DECISIONS)."""
    y = f["label_hw"].to_numpy(float)
    tri = np.flatnonzero(tr)
    p0 = y[tri].mean()
    out = np.zeros((len(f), len(ATTR)))
    rng = np.random.default_rng(P.SEED)
    part = rng.integers(0, k, len(tri))
    for j, a in enumerate(ATTR):
        v = f[a].to_numpy()
        tab, other = _rate_table(v, y, tri, cut, m_, p0)
        out[:, j] = _apply(v, tab, other, m_, p0)            # validation (and every non-training) row
        for q in range(k):
            fit_i, app_i = tri[part != q], tri[part == q]
            tq, oq = _rate_table(v, y, fit_i, cut, m_, y[fit_i].mean())
            out[app_i, j] = _apply(v[app_i], tq, oq, m_, y[fit_i].mean())
    return out


def main():
    t = P.Timer("11e step 6 names")
    f = P.base_frame()
    P.baseline(f)
    res = {"not_possible": {
        "drivers_and_apps_flags_(a)": "no names on the fleet: fleet_agg (Prompt 10b) aggregated driver and app tables "
                                      "to daily counts per PC in BigQuery",
        "changed_version_flags_(b)": "same: no names or versions per PC on the fleet",
        "high_ticket_rate_versions_(c)": "same",
        "what_would_make_it_possible": "a pull of (PC, name, version, first day, last day) for drivers and apps "
                                       "(scripts/pull/fleet_names_dryrun.py); its dry run on 24 Oct was refused "
                                       "(403 VPC Service Controls: this machine is not on the network BigQuery accepts); "
                                       "upper bound from Prompt 10b's scans of the same tables: 420 GB ($2.62) drivers + "
                                       "1,567 GB ($9.80) apps; needs your approval"}}
    marker = P.RUN / "step6_not_possible_logged"
    if not marker.exists():                                  # logged once (a rerun after a crash does not repeat them)
        P.add_rows([P.row("11e step 6 names", k, "", "", "could not run", "", v, "runs/2026-10-24_11e/11e_step6_names.json",
                          seed="") for k, v in res["not_possible"].items()])
        marker.write_text("1")
    only_rates = "--rates-only" in sys.argv
    tb = P.Timer("11e step 6a OS build flags")
    b = os_builds(f) if not only_rates else None
    res["os_build_coverage"] = float(pd.notna(b).mean()) if b is not None else None
    for n in (() if only_rates else (20, 50, 100)):
        def extra(tr, n=n):
            top = pd.Series(b[tr]).dropna().value_counts().head(n).index
            return np.column_stack([(b == v).astype(float) for v in top])
        res[f"os builds top {n}"] = P.contest_folds(f, extra, f"os_build_top{n}", "11e step 6 names",
                                                    f"yes/no flags for the {n} most common OS builds (training rows)")
    if not only_rates:
        tb.done()
    tr_ = P.Timer("11e step 6 training-week ticket rates")
    for m_ in (0, 20):
        for cut in (5, 10, 20, 50, 100):
            res[f"rates cut {cut} m {m_}"] = P.contest_folds(
                f, lambda tr, cut=cut, m_=m_: rates(f, tr, cut, m_), f"rates_cut{cut}_m{m_}_crossfit", "11e step 6 names",
                f"training-week device-health rate of model, make, chassis, OS (5-fold cross-fitted on training rows); rare (< {cut} rows) = other; smoothing m {m_}")
    tr_.done()
    P.save("11e_step6_names" + ("_rates_crossfit" if only_rates else ""), res)
    t.done()


if __name__ == "__main__":
    main()
