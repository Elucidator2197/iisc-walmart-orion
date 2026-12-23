"""The rows of contest frame_v3b (frame_v3 plus the step-0 fixes of direct_v1: Wi-Fi from wireless rows only, battery limits): one row per scorable PC (registry PC with 7 or more days of readings in the 43-day input window) per Saturday S of W22-W41.

- Input window: the 43 days ending `gap` days before S (gap 1 = the headline, window ends the day before S; gap 3 = the comparison). Eligibility and the matching of healthy PCs use the days with
  readings in that window (a count of distinct reading days only; the test weeks W37-W41 are rows and counts, their reading values are never read).
- Label: a ticket of issue i in population P opened on a day in [S, S+7) (7 days). A ticket fitting two issues sets both labels. A PC whose only tickets in the window are of the excluded device issues is
  dropped (neither case nor healthy); a PC with only other tickets is healthy.
- Healthy rows: per Saturday and per number of days with readings, `healthy_per_case` x the cases of that stratum, chosen by a salted hash; weight = healthy PCs of the stratum / rows kept, cases weigh 1.
- Blocks by the week of S: train W22-W31, validation W32-W36, test W37-W41 (rows only).
- Nothing is purged: the label window of the last training Saturday (W31, 1-7 Aug) ends the day before the first validation Saturday.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Dict, Tuple

import numpy as np
import pandas as pd

from ew.core import paths
from ew.frame_v3b import settings as ST


def telemetry_files():
    return sorted(str(p) for p in (paths.get_fleet_store() / "telemetry").glob("2026-W*.parquet"))


def registry_population() -> set:
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "in_population"])
    return set(reg.loc[reg["in_population"], "pc_key"])


def tickets_for_labels() -> pd.DataFrame:
    p = ST.load_population()
    p = p[p["any_target"] | p["any_excluded"]].copy()
    p["day"] = pd.to_datetime(p["opened"]).dt.normalize()
    return p


def eligible_all(gap: int, con, log=print) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """(eligible PC-Saturdays with labels, per-Saturday counts) for all Saturdays W22-W41: pc_key, wk, ref_day, days, t0..t7, any_excluded, case.
    The telemetry files are used for the count of distinct reading days only."""
    f = ST.fv()
    tg = ST.targets()
    tcols = [f"t{i}" for i in range(len(tg))]
    pop = registry_population()
    p = tickets_for_labels()
    first_w, last_w = int(f["first_week"]), int(f["last_week"])
    start = ST.window(ST.ref_day(first_w), gap)[0]
    stop = ST.window(ST.ref_day(last_w), gap)[1]
    files = telemetry_files()
    con.execute(f"CREATE OR REPLACE TEMP TABLE tdays AS SELECT DISTINCT pc_key, CAST(date AS DATE) AS day FROM read_parquet({files}) "
                f"WHERE CAST(date AS DATE) BETWEEN DATE '{start.date()}' AND DATE '{stop.date()}'")
    horizon = int(f["horizon_days"])
    out, stats = [], []
    for w in range(first_w, last_w + 1):
        S = ST.ref_day(w)
        a, b = ST.window(S, gap)
        cov = con.execute(f"SELECT pc_key, count(*) AS days FROM tdays WHERE day BETWEEN DATE '{a.date()}' AND DATE '{b.date()}' GROUP BY 1 HAVING count(*) >= {int(f['min_days'])}").df()
        cov = cov[cov["pc_key"].isin(pop)].sort_values("pc_key", kind="mergesort").reset_index(drop=True)
        label_end = S + timedelta(days=horizon - 1)
        m = (p["day"] >= S) & (p["day"] <= label_end)
        g = p[m].groupby("pc")[tcols + ["any_excluded"]].max()
        d = cov.merge(g, left_on="pc_key", right_index=True, how="left")
        for c in tcols + ["any_excluded"]:
            d[c] = d[c].fillna(False).astype(bool)
        d["case"] = d[tcols].any(axis=1)
        d["wk"], d["ref_day"] = w, S
        out.append(d)
        stats.append({"week": ST.week_label(w), "block": ST.block_of(w), "reference_day": str(S.date()), "window": f"{a.date()}..{b.date()}", "eligible_pcs": int(len(d)), "cases": int(d["case"].sum()),
                      "dropped_excluded_only": int((d["any_excluded"] & ~d["case"]).sum()), **{f"positives_{tg[i]}": int(d[tcols[i]].sum()) for i in range(len(tg))}})
        log(f"eligible gap {gap} {ST.week_label(w)}: {len(d)} PCs, cases {int(d['case'].sum())}")
    return pd.concat(out, ignore_index=True), pd.DataFrame(stats)


def sample_rows(el: pd.DataFrame, log=print) -> pd.DataFrame:
    """The frame rows: all cases and the matched healthy PCs of every Saturday (see the module text)."""
    f = ST.fv()
    tg = ST.targets()
    tcols = [f"t{i}" for i in range(len(tg))]
    rows = []
    for w, d in el.groupby("wk", sort=True):
        S = ST.ref_day(int(w))
        block = ST.block_of(int(w))
        per_case = int(f["healthy_per_case"][block])
        salt = f"{f['sample_salt']}|{int(w)}"
        healthy = d[~d["case"] & ~d["any_excluded"]]
        keep, wt = [], []
        for days_n, grp in healthy.groupby("days"):
            n_c = int(((d["days"] == days_n) & d["case"]).sum())
            k = min(len(grp), per_case * n_c)
            if k <= 0:
                continue
            u = grp["pc_key"].map(lambda x: ST.salted_u(x, salt)).to_numpy()
            keep.append(grp.iloc[np.argsort(u, kind="mergesort")[:k]])
            wt.append(np.full(k, len(grp) / k))
        cases = d[d["case"]].copy()
        cases["weight"], cases["part"] = 1.0, "case"
        h = pd.concat(keep).assign(weight=np.concatenate(wt), part="healthy") if keep else healthy.iloc[0:0].assign(weight=1.0, part="healthy")
        r = pd.concat([cases, h], ignore_index=True)
        r["week"], r["block"] = ST.week_label(int(w)), block
        r["label_end"] = S + timedelta(days=int(f["horizon_days"]) - 1)
        rows.append(r)
        log(f"rows {ST.week_label(int(w))}: cases {len(cases)}, healthy kept {len(h)} of {len(healthy)}")
    f_ = pd.concat(rows, ignore_index=True)
    f_ = f_.rename(columns={"case": "label"})
    f_["label"] = f_["label"].astype(int)
    for c in tcols:
        f_[c] = f_[c].astype(int)
    f_["any_excluded"] = f_["any_excluded"].astype(int)
    f_["ref_day"] = pd.to_datetime(f_["ref_day"])
    f_["label_end"] = pd.to_datetime(f_["label_end"])
    f_["wk"] = f_["wk"].astype(int)
    cols = ["pc_key", "ref_day", "wk", "week", "block", "days", "label"] + tcols + ["any_excluded", "weight", "part", "label_end"]
    return f_[cols].sort_values(["ref_day", "pc_key"], kind="mergesort").reset_index(drop=True)


TEST_ROW_COLUMNS = ["pc_key", "ref_day", "wk", "week", "block", "days", "label_end"]      # no label, issue flag, weight or part (the part says case / healthy)


def copy_rows(gap: int, log=print) -> Dict[str, str]:
    """The rows of contest frame_v3b are the rows of contest frame_v3, which are the rows of issue_b2 (same PC-Saturdays, same healthy sample, same labels, same weights): the train and validation files are copied byte for byte;
    the test file is written again with TEST_ROW_COLUMNS only, so that no test label is read or kept (parquet columns are read one by one: the label columns of the test file are not opened).
    eligible_all.parquet keeps the weeks W22-W36 only (rows filtered on `wk`), saturday_counts.csv the train and validation weeks."""
    import shutil
    src = ST.result_dir().parent / str(ST.fv()["rows_from"]) / "frame" / f"gap{int(gap)}"
    d = gap_dir(gap)
    for b in ("train", "validation"):
        shutil.copy2(src / f"rows_{b}.parquet", d / f"rows_{b}.parquet")
    t = pd.read_parquet(src / "rows_test.parquet", columns=TEST_ROW_COLUMNS)
    t.to_parquet(d / "rows_test.parquet", index=False, compression="zstd")
    last = max(ST.weeks("validation"))
    el = pd.read_parquet(src / "eligible_all.parquet", filters=[("wk", "<=", last)])
    el.to_parquet(d / "eligible_all.parquet", index=False, compression="zstd")
    sc = pd.read_csv(src / "saturday_counts.csv")
    sc[sc["block"] != "test"].to_csv(d / "saturday_counts.csv", index=False)
    log(f"gap {gap}: rows copied from {ST.fv()['rows_from']}: train {len(pd.read_parquet(d / 'rows_train.parquet', columns=['pc_key'])):,}, validation "
        f"{len(pd.read_parquet(d / 'rows_validation.parquet', columns=['pc_key'])):,}, test {len(t):,} (identifiers only); eligible PC-Saturdays W22-W{last}: {len(el):,}")
    return {}


def gap_dir(gap: int):
    p = ST.frame_dir() / f"gap{int(gap)}"
    p.mkdir(parents=True, exist_ok=True)
    return p


def save_rows(gap: int, el: pd.DataFrame, rows: pd.DataFrame, stats: pd.DataFrame) -> Dict[str, str]:
    d = gap_dir(gap)
    el.to_parquet(d / "eligible_all.parquet", index=False, compression="zstd")
    stats.to_csv(d / "saturday_counts.csv", index=False)
    rec = {}
    for b in ("train", "validation", "test"):
        r = rows[rows["block"] == b].reset_index(drop=True)
        r.to_parquet(d / f"rows_{b}.parquet", index=False, compression="zstd")
    return rec


def load_rows(gap: int, block: str) -> pd.DataFrame:
    return pd.read_parquet(gap_dir(gap) / f"rows_{block}.parquet")


def load_eligible(gap: int) -> pd.DataFrame:
    return pd.read_parquet(gap_dir(gap) / "eligible_all.parquet")
