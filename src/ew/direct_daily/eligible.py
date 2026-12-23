"""Scorable PC-days, labels of the three windows and the training rows of direct_daily_v1.

Alert day d (every day). A PC-day is scorable when the PC is a registry-population PC with 7 or more days with readings in the 43 days ending d-1 (the weekly rule, applied every day).
Label of an issue and a window w (1, 3 or 7 days): 1 when the PC opens a ticket of the issue in [d, d+w).
Training rows (train W22-W31 = 25 May to 2 Aug): every scorable PC-day that is a case (a ticket of any of the 8 issues opened in [d, d+7), counted only up to 2 Aug so that no ticket of the validation
days chooses a training row) plus healthy PC-days matched on the same day and the same number of days with readings, HEALTHY_PER_CASE per case, each stratum weighted by healthy PC-days / rows kept
(cases weigh 1), so that the weights restore the whole-fleet rate. PC-days whose only tickets in the 7 days are of the excluded device issues are neither case nor healthy. A model of window w is fitted on
the rows with d + w <= 3 Aug only (purge: its labels never reach into the validation days). Hours, tickets and validation scoring are in the other modules.
"""

from __future__ import annotations

import json
from datetime import timedelta
from typing import Dict, Tuple

import duckdb
import numpy as np
import pandas as pd

from ew.core import paths
from ew.direct_daily import settings as S
from ew.frame_v3b import rows as RW
from ew.frame_v3b import settings as FS

RD_FIRST = S.TRAIN_FIRST - timedelta(days=S.SPAN)             # first reading day needed (12 Apr)
RD_LAST = S.VAL_LAST - timedelta(days=1)                      # last reading day needed (5 Sep): the window of 6 Sep ends there
N_AD = (S.VAL_LAST - S.TRAIN_FIRST).days + 1                  # alert days 25 May .. 6 Sep = 105
N_TRAIN_DAYS = (S.TRAIN_LAST - S.TRAIN_FIRST).days + 1        # 70
VAL_AD0 = (S.VAL_FIRST - S.TRAIN_FIRST).days                  # 70


def edir():
    return S.sub("eligible")


def universe() -> pd.Index:
    """Sorted registry-population PC keys; the position is the PC index used everywhere."""
    p = edir() / "universe.parquet"
    if p.exists():
        return pd.Index(pd.read_parquet(p)["pc_key"])
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "in_population"])
    u = pd.Index(sorted(reg.loc[reg["in_population"], "pc_key"].unique()))
    pd.DataFrame({"pc_key": u}).to_parquet(p, index=False)
    return u


def reading_matrix(con=None) -> np.ndarray:
    """bool [PC, days 12 Apr .. 5 Sep]: the PC has a row in the telemetry table that day (the count of days with readings, as in the weekly rows)."""
    f = edir() / "readings.npy"
    if f.exists():
        return np.load(f)
    u = universe()
    n_days = (RD_LAST - RD_FIRST).days + 1
    files = sorted(str(x) for x in (paths.get_fleet_store() / "telemetry").glob("2026-W*.parquet") if int(x.stem[6:8]) <= 36 and int(x.stem[:4]) == 2026)
    con = con or duckdb.connect()
    con.register("u_df", pd.DataFrame({"pc_key": u, "i": np.arange(len(u), dtype=np.int32)}))
    r = con.execute(f"SELECT u.i AS i, CAST(date_diff('day', DATE '{RD_FIRST.date()}', CAST(t.date AS DATE)) AS INTEGER) AS d FROM (SELECT DISTINCT pc_key, CAST(date AS DATE) AS date FROM read_parquet({files}) "
                    f"WHERE CAST(date AS DATE) BETWEEN DATE '{RD_FIRST.date()}' AND DATE '{RD_LAST.date()}') t JOIN u_df u USING (pc_key)").fetchnumpy()
    R = np.zeros((len(u), n_days), dtype=bool)
    R[r["i"], r["d"]] = True
    np.save(f, R)
    return R


def window_counts(R: np.ndarray) -> np.ndarray:
    """int16 [PC, alert days 25 May .. 6 Sep]: days with readings in the 43 days ending the day before the alert day."""
    cs = np.concatenate([np.zeros((R.shape[0], 1), np.int16), np.cumsum(R, axis=1, dtype=np.int16)], axis=1)
    ad = np.arange(N_AD)
    return (cs[:, ad + S.SPAN] - cs[:, ad]).astype(np.int16)


def scorable(R: np.ndarray = None) -> Tuple[np.ndarray, np.ndarray]:
    """(counts [PC, alert day], scorable bool [PC, alert day])."""
    R = reading_matrix() if R is None else R
    c = window_counts(R)
    return c, c >= S.MIN_DAYS


# ------------------------------------------------------------------------------------------------ tickets and labels
def tickets() -> pd.DataFrame:
    """The tickets of population P with a target or an excluded issue: pc, day index (days from 25 May), flags t0..t7, any_target, any_excluded."""
    p = RW.tickets_for_labels()
    d = (pd.to_datetime(p["opened"]).dt.normalize() - S.TRAIN_FIRST).dt.days.to_numpy()
    out = pd.DataFrame({"pc": p["pc"].to_numpy(), "day": d, "any_target": p["any_target"].to_numpy(bool), "any_excluded": p["any_excluded"].to_numpy(bool)})
    for i in range(S.K):
        out[f"t{i}"] = p[f"t{i}"].to_numpy(bool)
    return out


def mark(n_pc: int, pc_idx: np.ndarray, day: np.ndarray, w: int, n_days: int, cap_day: int = None) -> np.ndarray:
    """bool [PC, days 0..n_days-1]: an event on `day` marks the alert days d with d <= day < d + w. `cap_day`: events after it are ignored."""
    M = np.zeros((n_pc, n_days), dtype=bool)
    ok = pc_idx >= 0
    if cap_day is not None:
        ok &= day <= cap_day
    pi, dd = pc_idx[ok], day[ok]
    for k in range(w):
        a = dd - k
        g = (a >= 0) & (a < n_days)
        M[pi[g], a[g]] = True
    return M


def hash64(a: np.ndarray, b: np.ndarray, salt: int) -> np.ndarray:
    """splitmix64 of (a, b, salt) -> float in [0, 1)."""
    x = (a.astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15) + b.astype(np.uint64) * np.uint64(0xC2B2AE3D27D4EB4F) + np.uint64(salt)) & np.uint64(0xFFFFFFFFFFFFFFFF)
    with np.errstate(over="ignore"):
        x ^= x >> np.uint64(30)
        x *= np.uint64(0xBF58476D1CE4E5B9)
        x ^= x >> np.uint64(27)
        x *= np.uint64(0x94D049BB133111EB)
        x ^= x >> np.uint64(31)
    return (x >> np.uint64(11)).astype(np.float64) / float(1 << 53)


def build_training_rows(ratio: int = S.HEALTHY_PER_CASE, log=S.log) -> Dict[str, object]:
    """Choose the training rows (and write them with their labels). Returns a dict of counts for the build log."""
    u = universe()
    n_pc = len(u)
    cnt, scor = scorable()
    T = N_TRAIN_DAYS
    tk = tickets()
    pos = pd.Series(np.arange(n_pc), index=u)
    pci = pos.reindex(tk["pc"].to_numpy()).fillna(-1).astype(int).to_numpy()
    cap = T - 1                                                  # tickets up to 2 Aug only
    tgt = tk["any_target"].to_numpy()
    exc = (tk["any_excluded"] & ~tk["any_target"]).to_numpy()
    case = mark(n_pc, pci[tgt], tk["day"].to_numpy()[tgt], 7, T, cap)
    excl = mark(n_pc, pci[exc], tk["day"].to_numpy()[exc], 7, T, cap)
    sc = scor[:, :T]
    cn = cnt[:, :T]
    is_case = sc & case
    is_healthy = sc & ~case & ~excl
    log(f"training days {T}: scorable PC-days {int(sc.sum()):,}, cases {int(is_case.sum()):,}, healthy {int(is_healthy.sum()):,}, excluded-only {int((sc & ~case & excl).sum()):,}")
    rows = []
    salt = int(abs(hash(S.SALT)) % (2 ** 31)) if False else 20261029
    for d in range(T):
        cs = np.flatnonzero(is_case[:, d])
        hs = np.flatnonzero(is_healthy[:, d])
        rows.append(pd.DataFrame({"pc": cs, "ad": d, "cnt": cn[cs, d], "case": True, "weight": 1.0}))
        if not len(hs):
            continue
        hc = cn[hs, d]
        u_ = hash64(hs, np.full(len(hs), d), salt)
        order = np.lexsort((u_, hc))                              # by days-with-readings stratum, then by the hash
        hs, hc = hs[order], hc[order]
        ncase_by = np.bincount(cn[cs, d].astype(int), minlength=S.SPAN + 1)
        starts = np.searchsorted(hc, np.arange(S.SPAN + 2))
        keep_i, wts = [], []
        for c in range(S.MIN_DAYS, S.SPAN + 1):
            a, b = starts[c], starts[c + 1]
            nh = b - a
            k = min(nh, ratio * int(ncase_by[c]))
            if k <= 0:
                continue
            keep_i.append(np.arange(a, a + k))
            wts.append(np.full(k, nh / k))
        if keep_i:
            ki = np.concatenate(keep_i)
            rows.append(pd.DataFrame({"pc": hs[ki], "ad": d, "cnt": hc[ki], "case": False, "weight": np.concatenate(wts)}))
    tr = pd.concat(rows, ignore_index=True)
    tr["day"] = S.TRAIN_FIRST + pd.to_timedelta(tr["ad"], unit="D")
    tr["wk"] = S.week_of(tr["day"])
    tr["pc_key"] = u[tr["pc"].to_numpy()].to_numpy()
    # labels of the three windows and 8 issues, for the chosen rows
    Y = np.zeros((len(tr), len(S.WINDOWS), S.K), dtype=np.int8)
    for wi, w in enumerate(S.WINDOWS):
        for i in range(S.K):
            sel = tk[f"t{i}"].to_numpy()
            M = mark(n_pc, pci[sel], tk["day"].to_numpy()[sel], w, T, cap)
            Y[:, wi, i] = M[tr["pc"].to_numpy(), tr["ad"].to_numpy()]
    tr["ok_w1"] = tr["ad"] + 1 <= VAL_AD0
    tr["ok_w3"] = tr["ad"] + 3 <= VAL_AD0
    tr["ok_w7"] = tr["ad"] + 7 <= VAL_AD0
    d = edir()
    tr.to_parquet(d / "train_rows.parquet", index=False)
    np.save(d / "train_labels.npy", Y)
    rec = {"healthy_per_case": ratio, "training_days": T, "scorable_pcdays_train": int(sc.sum()), "cases_pcdays": int(is_case.sum()), "healthy_pcdays": int(is_healthy.sum()),
           "excluded_only_pcdays": int((sc & ~case & excl).sum()), "rows": int(len(tr)), "case_rows": int(tr["case"].sum()), "healthy_rows": int((~tr["case"]).sum()),
           "weight_sum_healthy": float(tr.loc[~tr["case"], "weight"].sum())}
    for wi, w in enumerate(S.WINDOWS):
        ok = tr[f"ok_w{w}"].to_numpy()
        rec[f"window_{w}"] = {"rows_after_purge": int(ok.sum()), "positive_rows_any_issue": int((Y[ok, wi, :].max(1) > 0).sum()), "positives_by_issue": {S.ISSUES[i]: int(Y[ok, wi, i].sum()) for i in range(S.K)}}
    (d / "train_rows_info.json").write_text(json.dumps(rec, indent=1))
    log(f"training rows: {rec['rows']:,} ({rec['case_rows']:,} case rows, {rec['healthy_rows']:,} healthy); window rows after purge {[rec[f'window_{w}']['rows_after_purge'] for w in S.WINDOWS]}")
    return rec


if __name__ == "__main__":
    import sys
    build_training_rows(int(sys.argv[1]) if len(sys.argv) > 1 else S.HEALTHY_PER_CASE)
