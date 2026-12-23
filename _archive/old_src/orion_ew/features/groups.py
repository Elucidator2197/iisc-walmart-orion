"""Model input groups beyond the 135 core inputs (docs/FEATURES.md). Built by scripts/build_features.py; nothing here
tunes or trains.

Every group is written to data/features/<group>/<week>.parquet, one row per example (host = pc_key, ref_date, week,
role), for the examples of configs/splits.yaml v5 under BOTH label versions (v4 and the decided v5 of
runs/2026-10-15_label_check/DECISION.md), so Prompt 8 can join either. Windows are the core ones: the 30-day lookback
ending GAP (3) days before the reference day (days end-27 .. end, as features.feature_matrix).

Summaries:
  * level readings (status, sizes, signal, percentages): the 9 core summaries (features.window_stats: mean, min, max,
    std, first, last, delta, slope, cusum) over the PC's days in the window;
  * event counts: total, days with an event, busiest day, last 7 days - over the window's days on which the PC was
    covered by the source (see each builder);
  * every group has <group>__has_data (1 if the PC has any day of that source in the window) and <group>__days (days
    with data). Missing-value rule: inputs are NaN when has_data = 0 (never filled with 0); counts are 0 only on days the
    PC was covered.
"""

import json
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

from orion_ew.common import config as C
from orion_ew.data import store as ST
from orion_ew.features import features as F
from orion_ew.features import v5_dataset as V5

from orion_ew.selection import splits as _SP
OUT = _SP.outputs().get("features", C.DATA / "features")     # variant folder (v5: data/features, v5.1: data/features_v5.1)
SPAN = C.LOOKBACK - C.GAP
KEY = ["host", "ref_date", "week", "role"]
# runs/2026-10-15_label_check/DECISION.md: v5 = v4 with the store-device removal; physical damage its own flag
V5_REMOVE = {"not the PC: store device"}
DAMAGE = "physical damage"


# ------------------------------------------------------------------------------------------------------ examples
def tickets_decided_v5():
    """The ticket frame under the decided v5 labels: v4's device health minus the store-device removal; physical
    damage flagged (assign() then leaves those PCs out of examples whose label window holds the ticket)."""
    t = ST.tickets_v5(labels="v4")
    rule = t["number"].astype(str).map(ST.ticket_labels("v5").set_index("number")["label_rule"]).fillna("")
    t["is_hardware"] = t["is_hardware"].astype(bool) & ~rule.isin(V5_REMOVE | {DAMAGE})
    t["physical_damage"] = rule.eq(DAMAGE)
    return t


def examples():
    """Union of the v5-protocol examples under v4 and decided-v5 labels (assign(); no telemetry needed):
    host, ref_date, week, role, seen, label_hw_v4 / label_any_v4 / label_hw_v5 / label_any_v5 (NaN = not an example
    under that version), end_day (window end as an integer day)."""
    pm, pf = ST.usable_pcs_v5(("main",)), ST.usable_pcs_v5(("fresh",))
    out = None
    for v, t in (("v4", ST.tickets_v5(labels="v4")), ("v5", tickets_decided_v5())):
        a, _ = V5.assign(t, pm, pf, include_test=True)
        a = a[["host", "ref_date", "week", "role", "seen", "label_hw", "label_any"]].rename(
            columns={"label_hw": f"label_hw_{v}", "label_any": f"label_any_{v}"})
        out = a if out is None else out.merge(a, on=["host", "ref_date", "week", "role", "seen"], how="outer")
    out["end_day"] = [F.to_day(r) - C.GAP for r in out["ref_date"]]
    return out.sort_values(["week", "host", "ref_date"]).reset_index(drop=True)


# ---------------------------------------------------------------------------------------------------- summaries
def level_summaries(daily, metrics, keys, group, bad_low=()):
    """9 core summaries per metric over each example's window (daily: host, date, metrics)."""
    store = F.TelemetryStore(daily[["host", "date"] + metrics], metrics, set(bad_low))
    x, cov = F.feature_matrix(store, keys["host"].tolist(), keys["end_day"].tolist(), SPAN)
    cols = [f"{group}__{m}__{s}" for m in metrics for s in C.STATS]
    out = pd.DataFrame(x, columns=cols, index=keys.index)
    return _flags(out, cov, group)


def count_summaries(daily, metrics, keys, group):
    """Event-count summaries per metric: total, days with an event, busiest day, last 7 days (daily rows = covered
    days, counts already 0 on covered days without events)."""
    store = F.TelemetryStore(daily[["host", "date"] + metrics], metrics, set())
    names = ["total", "days_with", "max_day", "last7"]
    x = np.full((len(keys), len(metrics) * 4), np.nan)
    cov = np.zeros(len(keys), int)
    for i, (h, end) in enumerate(zip(keys["host"], keys["end_day"])):
        if h not in store.index:
            continue
        d, v = store.window(h, end, SPAN)
        cov[i] = len(d)
        if not len(d):
            continue
        v = np.nan_to_num(v)
        recent = d > end - 7
        x[i] = np.column_stack([v.sum(0), (v > 0).sum(0), v.max(0), v[recent].sum(0)]).ravel()
    cols = [f"{group}__{m}__{s}" for m in metrics for s in names]
    return _flags(pd.DataFrame(x, columns=cols, index=keys.index), cov, group)


def _flags(feats, cov, group):
    feats[f"{group}__days"] = cov
    feats[f"{group}__has_data"] = (cov > 0).astype(np.int8)
    return feats


def fill_counts(daily, metrics, grid):
    """Counts on covered days: rows of `daily` plus 0 on the grid days (PC-days the source covered) without a row."""
    g = grid.merge(daily, on=["host", "date"], how="left")
    g[metrics] = g[metrics].fillna(0.0).astype("float32")
    return g.sort_values(["host", "date"]).reset_index(drop=True)


def covered_grid(daily, tel_days):
    """PC-days of core telemetry in ISO weeks in which the source has at least one row for that PC."""
    wk = lambda d: d.dt.isocalendar().year.astype(str) + "-" + d.dt.isocalendar().week.astype(str)   # noqa: E731
    cov = daily[["host"]].assign(w=wk(daily["date"])).drop_duplicates()
    t = tel_days.assign(w=wk(tel_days["date"]))
    return t.merge(cov, on=["host", "w"])[["host", "date"]]


def code(values):
    """Stable integer code of a categorical value (crc32), NaN for missing."""
    return pd.Series([np.nan if (v is None or (isinstance(v, float) and np.isnan(v)) or str(v).strip() == "")
                      else float(zlib.crc32(str(v).strip().lower().encode())) for v in values])


# -------------------------------------------------------------------------------------------------- write, report
def write(group, keys, feats):
    """data/features/<group>/<week>.parquet: KEY + inputs, one file per example week."""
    d = OUT / group
    d.mkdir(parents=True, exist_ok=True)
    full = pd.concat([keys[KEY].reset_index(drop=True), feats.reset_index(drop=True)], axis=1)
    for w, part in full.groupby("week"):
        part.reset_index(drop=True).to_parquet(d / f"{w}.parquet", index=False, compression="zstd")
    return sorted(full["week"].unique())


def coverage(daily, pcs_per_week_of=None):
    """PCs and PC-days with data per ISO week of the source."""
    iso = daily["date"].dt.isocalendar()
    w = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    g = daily.assign(w=w).groupby("w")
    return {k: {"pcs": int(a), "pc_days": int(b)} for k, a, b in zip(g.size().index, g["host"].nunique(), g.size())}


def top_inputs(keys, feats, group, n=5):
    """The n inputs that separate device-health from healthy PCs most (|ROC-AUC - 0.5|), training weeks only, on rows
    with has_data, for v5 (decided) and v4 labels."""
    from sklearn.metrics import roc_auc_score
    res = {}
    has = feats[f"{group}__has_data"].to_numpy() == 1
    flags = [c for c in feats.columns if c.endswith(("has_data", "__days"))]
    cols = [c for c in feats.columns if c not in flags]          # coverage flags are ranked separately
    for v in ("v5", "v4"):
        y = keys[f"label_hw_{v}"].to_numpy()
        m = (keys["role"].to_numpy() == "train") & ~np.isnan(y.astype(float)) & has
        rows = []
        for c in cols:
            x = feats[c].to_numpy(dtype=float)[m]
            yy = y[m].astype(int)
            ok = np.isfinite(x)
            if ok.sum() < 50 or yy[ok].min() == yy[ok].max() or np.nanstd(x[ok]) == 0:
                continue
            auc = roc_auc_score(yy[ok], x[ok])
            rows.append((c, round(float(auc), 3), int(ok.sum()), int(yy[ok].sum())))
        rows.sort(key=lambda r: -abs(r[1] - 0.5))
        res[v] = [{"input": c, "auc": a, "rows": k, "device_health": p} for c, a, k, p in rows[:n]]
        res[f"{v}_rows_with_data"] = int(m.sum())
        # does having data at all separate device-health PCs (a coverage artefact, e.g. the September incident pull)?
        mm = (keys["role"].to_numpy() == "train") & ~np.isnan(y.astype(float))
        hd = feats[f"{group}__has_data"].to_numpy()[mm]
        res[f"{v}_has_data_auc"] = (round(float(roc_auc_score(y[mm].astype(int), hd)), 3)
                                    if 0 < hd.mean() < 1 else None)
    return res


def report(group, keys, feats, daily=None, extra=None):
    """Coverage per week (source days; examples with data per example week), share missing, top inputs."""
    has = feats[f"{group}__has_data"]
    per_ex_week = keys.assign(has=has.to_numpy()).groupby("week").agg(examples=("has", "size"), with_data=("has", "sum"))
    inputs = [c for c in feats.columns if c not in (f"{group}__has_data", f"{group}__days")]
    r = {"group": group, "inputs": len(inputs) + 2,
         "examples_with_data_per_week": {w: {"examples": int(a), "with_data": int(b), "share": round(b / a, 3)}
                                         for w, (a, b) in per_ex_week.iterrows()},
         "share_missing_all_inputs": round(float(feats[inputs].isna().to_numpy().mean()), 3) if inputs else None,
         "share_examples_without_data": round(float(1 - has.mean()), 3),
         "top_inputs_train": top_inputs(keys, feats, group)}
    if daily is not None:
        r["source_coverage_per_week"] = coverage(daily)
    if extra:
        r.update(extra)
    return r


def read_group(group, keys):
    """Inputs of a group from data/features/<group>/, aligned to `keys` (host, ref_date, role)."""
    f = pd.concat([pd.read_parquet(p) for p in sorted((OUT / group).glob("*.parquet"))], ignore_index=True)
    f = keys[["host", "ref_date", "role"]].merge(f.drop(columns="week"), on=["host", "ref_date", "role"], how="left")
    return f.drop(columns=["host", "ref_date", "role"]).set_index(keys.index)


def save_report(r, run_dir):
    Path(run_dir).mkdir(parents=True, exist_ok=True)
    (Path(run_dir) / f"{r['group']}.json").write_text(json.dumps(r, indent=1, default=str))
