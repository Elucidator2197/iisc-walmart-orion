"""Block 1 of step 22-W: the RECONCILE_V1 definition (reproduced exactly in Part 0) for any list of Saturdays, direct model and simple rules.

Base = scorable tickets of the 8 issues (the PC was scored on that Saturday) opened day 1 to day 7 after a Saturday of the period; a ticket is PREDICTED when its PC is on that Saturday's list AND one of its
issues is in the PC's top 3 (issues already open on the PC are never offered). A list of s% is the top s% of the Saturday's scored PCs by their highest calibrated chance. Hours = resolved minus opened, no cap;
a ticket without a resolved time counts as a ticket with no hours. Intervals: 95%, 1,000 PC resamples (Poisson(1), seed 7), paired for differences.
Period 'validation' keeps the cut of RECONCILE_V1 (tickets opened before 12 Sep). Outputs: reports/final_v1/<period>/*.csv and reports/figures_data/final_v1/<period>/*.csv
"""

from __future__ import annotations

import json
import math
from typing import Dict, List

import duckdb
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from ew.dashboard import build_cache as BC
from ew.dashboard import settings as DSET
from ew.direct_daily import eligible as EL
from ew.final_v1 import settings as S

K = S.K
SHARES = [0.1, 0.25, 1.0, 5.0]
GRID = [round(x, 1) for x in np.arange(0.1, 10.0 + 1e-9, 0.1)] + [float(x) for x in range(11, 101)]
SHORT = DSET.SHORT
ISSUES = DSET.ISSUES


def sat_of(day: pd.Series) -> pd.Series:
    return day - pd.to_timedelta((day.dt.weekday - 5) % 7, unit="D")


class Boot:
    def __init__(self, T: pd.DataFrame, n: int = 1000, seed: int = 7):
        self.codes, self.pcs = pd.factorize(T["pc"])
        self.BW = np.random.RandomState(seed).poisson(1.0, size=(n, len(self.pcs))).astype(np.float32)

    def dist(self, v):
        return self.BW[:, self.codes] @ np.asarray(v, np.float32)

    def ci(self, v):
        b = self.dist(v)
        return float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


class Week:
    pass


class Period:
    def __init__(self, name: str, set_name: str, sats: List[pd.Timestamp], cut: pd.Timestamp, log=S.log):
        self.name, self.sats, self.cut, self.log = name, sats, cut, log
        self.uni = EL.universe()
        self.pos_of = pd.Series(np.arange(len(self.uni)), index=self.uni)
        P, order = BC.load_population()
        self.P, self.order = P, order
        self.forever = set(json.loads(BC.FOREVER.read_text()))
        tt = P[P["any_target"]].copy()
        tt = tt[tt["opened"] < cut].reset_index(drop=True)
        self.FL = tt[[f"t{i}" for i in range(K)]].to_numpy(bool)
        tt["hours"] = tt["res_hours"].astype(float)
        tt["n_issues"] = self.FL.sum(1)
        tt["first"] = BC.first_issue(self.FL, order)
        self.tt = tt
        sc = pd.concat([pd.read_parquet(p, columns=["pc_key", "day"] + [f"p7d_issue{i}" for i in range(K)]) for p in sorted(S.sub("scores", set_name).glob("chunk*.parquet"))], ignore_index=True)
        sc["day"] = pd.to_datetime(sc["day"]).astype("datetime64[ns]")
        self.weeks: List[Week] = []
        for s in sats:
            d = sc[sc["day"] == s]
            W = Week()
            W.s, W.keys = s, d["pc_key"].to_numpy()
            W.n = len(W.keys)
            W.C = d[[f"p7d_issue{i}" for i in range(K)]].to_numpy(np.float64)
            W.pos = self.pos_of.reindex(W.keys).to_numpy()
            W.O = BC.open_matrix(P, self.forever, s, W.keys)
            M = np.where(W.O, -np.inf, W.C)
            key = M.max(1)
            o = np.lexsort((W.pos, -key))
            W.rank = np.empty(W.n, int)
            W.rank[o] = np.arange(W.n)
            W.top3 = np.argsort(-M, axis=1, kind="stable")[:, :3]
            self.weeks.append(W)
            log(f"{name}: {s.date()} {W.n:,} scored PCs")
        self.NSC = np.array([W.n for W in self.weeks])
        self._rules()
        self._tickets()

    def nl(self, share: float) -> np.ndarray:
        return np.array([int(round(share / 100.0 * n)) for n in self.NSC])

    # ---------------------------------------------------------------------------------------------------- simple rules
    def _rules(self):
        POSA = np.empty(K)
        POSA[self.order] = np.arange(K)
        rng = np.random.RandomState(0)
        tt = self.tt
        used = self._disk()
        for W in self.weeks:
            s = W.s
            x = tt[(tt["opened"] >= s - pd.Timedelta(days=90)) & (tt["opened"] < s)]
            cnt = x.groupby("pc").size().reindex(W.keys).fillna(0).to_numpy()
            tie = rng.permutation(W.n)
            r = np.empty(W.n, int); r[np.lexsort((tie, -cnt))] = np.arange(W.n); W.rank_a = r          # most tickets of the 8 issues in the last 90 days
            u = used[s].reindex(W.keys).to_numpy()
            r = np.empty(W.n, int); r[np.lexsort((tie, -np.where(np.isnan(u), -np.inf, u)))] = np.arange(W.n); W.rank_b = r      # lowest free disk share (highest used share)
            A = np.tile(8.0 - POSA, (W.n, 1))
            B = A.copy()
            before = tt[tt["opened"] < s].sort_values("opened", ascending=False)
            ix = pd.Series(np.arange(W.n), index=W.keys)
            before = before[before["pc"].isin(ix.index)]
            seen, per = set(), {}
            for pc, fl in zip(before["pc"].to_numpy(), before[[f"t{i}" for i in range(K)]].to_numpy(bool)):
                for i in np.flatnonzero(fl):
                    if (pc, i) in seen:
                        continue
                    seen.add((pc, i))
                    n = per.get(pc, 0)
                    per[pc] = n + 1
                    B[ix[pc], i] = 1000.0 - n
            W.ruleB = np.where(W.O, -np.inf, B)                                                            # naming rule b: the PC's last 3 issues, then the training order
            D = B.copy()
            D[:, 4] = 5000.0                                                                               # the disk list names Disk space / storage first, then rule b
            W.ruleD = np.where(W.O, -np.inf, D)
            W.top3_B = np.argsort(-W.ruleB, axis=1, kind="stable")[:, :3]
            W.top3_D = np.argsort(-W.ruleD, axis=1, kind="stable")[:, :3]
        self.log(f"{self.name}: simple rules built")

    def _disk(self):
        from ew.frame_v3b import features as FE
        spec = FE.specs()["telemetry"]
        con = duckdb.connect()
        con.execute(f"SET memory_limit='3GB'; SET threads=1; SET preserve_insertion_order=false; SET temp_directory='{S.sub('_tmp')}'")
        allk = np.unique(np.concatenate([W.keys for W in self.weeks]))
        con.register("pcs_df", pd.DataFrame({"pc_key": allk}))
        con.execute("CREATE OR REPLACE TEMP TABLE pcs AS SELECT * FROM pcs_df")
        out = {}
        for W in self.weeks:
            s = W.s
            df = FE.read_days(con, spec, ["disk_pct"], s - pd.Timedelta(days=7), s - pd.Timedelta(days=1), "pcs")
            df["day"] = pd.to_datetime(df["day"])
            df["disk_pct"] = pd.to_numeric(df["disk_pct"], errors="coerce")
            df = df[df["disk_pct"].notna()].sort_values("day").drop_duplicates("pc_key", keep="last")
            out[s] = df.set_index("pc_key")["disk_pct"]
        return out

    # ---------------------------------------------------------------------------------------------------- tickets
    def _tickets(self):
        tt = self.tt
        day = tt["opened"].dt.normalize()
        s = sat_of(day - pd.Timedelta(days=1))
        d = (day - s).dt.days
        keep = s.isin(self.sats) & (tt["opened"] < self.cut)
        T = tt[keep].copy()
        T["s"], T["d"] = s[keep], d[keep]
        T["wi"] = T["s"].map({x: i for i, x in enumerate(self.sats)}).astype(int)
        T["FLi"] = list(self.FL[np.flatnonzero(keep.to_numpy())])
        r = np.full(len(T), -1)
        for i, W in enumerate(self.weeks):
            m = (T["wi"] == i).to_numpy()
            r[m] = pd.Series(np.arange(W.n), index=W.keys).reindex(T.loc[m, "pc"]).fillna(-1).to_numpy().astype(int)
        T["row"] = r
        T["scor"] = r >= 0
        T = T.reset_index(drop=True)
        F = np.stack(T["FLi"].to_numpy())
        n = len(T)
        rk = np.full(n, -1); h3 = np.zeros(n, bool); h1 = np.zeros(n, bool); hB3 = np.zeros(n, bool); hB1 = np.zeros(n, bool); hD3 = np.zeros(n, bool)
        rka = np.full(n, -1); rkb = np.full(n, -1)
        for i, W in enumerate(self.weeks):
            m = ((T["wi"] == i) & T["scor"]).to_numpy()
            if not m.any():
                continue
            rr = T.loc[m, "row"].to_numpy()
            f = F[m]
            rk[m], rka[m], rkb[m] = W.rank[rr], W.rank_a[rr], W.rank_b[rr]
            ok = np.take_along_axis(f, W.top3[rr], axis=1); h3[m], h1[m] = ok.any(1), ok[:, 0]
            ok = np.take_along_axis(f, W.top3_B[rr], axis=1); hB3[m], hB1[m] = ok.any(1), ok[:, 0]
            ok = np.take_along_axis(f, W.top3_D[rr], axis=1); hD3[m] = ok.any(1)
        T["rk"], T["rk_a"], T["rk_b"], T["h3"], T["h1"], T["hB3"], T["hB1"], T["hD3"] = rk, rka, rkb, h3, h1, hB3, hB1, hD3
        T["rand3"] = 1 - np.array([math.comb(8 - m_, 3) / 56 for m_ in T["n_issues"]])
        self.T, self.F, self.sc = T, F, T["scor"].to_numpy()
        self.hrs = np.nan_to_num(T["hours"].to_numpy(float))
        self.has_hours = T["hours"].notna().to_numpy()
        self.bt = Boot(T)
        reg = BC.registry(np.unique(T["pc"].to_numpy()))
        tower = pd.read_csv(DSET.REP / "examiner_21q" / "q8_top_models_driver.csv")["model"].iloc[0]
        self.tower = (reg["model"].reindex(T["pc"]).to_numpy() == tower)
        # repeat: another ticket of the PC sharing an issue, opened in the 14 days before the Saturday (and before it)
        by_pc: Dict[str, List[int]] = {}
        for r_, p in enumerate(tt["pc"].to_numpy()):
            by_pc.setdefault(p, []).append(r_)
        opened = tt["opened"].to_numpy("datetime64[ns]")
        rep = np.zeros(n, bool)
        for j, (p, s_, tk, f) in enumerate(zip(T["pc"].to_numpy(), T["s"].to_numpy("datetime64[ns]"), T["tk"].to_numpy(), F)):
            lo = s_ - np.timedelta64(14, "D")
            for r_ in by_pc.get(p, []):
                if tt["tk"].iat[r_] == tk or not (self.FL[r_] & f).any():
                    continue
                if lo <= opened[r_] < s_:
                    rep[j] = True
                    break
        self.rep = rep
        self.log(f"{self.name}: tickets day 1-7: {n:,}; scorable {int(self.sc.sum()):,}; without a resolved time: {int((~self.has_hours).sum())}")

    # ---------------------------------------------------------------------------------------------------- measures
    def on_list(self, share: float, rk: np.ndarray) -> np.ndarray:
        return self.sc & (rk >= 0) & (rk < self.nl(share)[self.T["wi"].to_numpy()])

    def predicted(self, share: float, which: str = "direct") -> np.ndarray:
        if which == "direct":
            return self.on_list(share, self.T["rk"].to_numpy()) & self.T["h3"].to_numpy()
        if which == "rule_a":                                   # list by most tickets in 90 days, naming by the PC's last 3 issues
            return self.on_list(share, self.T["rk_a"].to_numpy()) & self.T["hB3"].to_numpy()
        if which == "rule_a_model_naming":
            return self.on_list(share, self.T["rk_a"].to_numpy()) & self.T["h3"].to_numpy()
        if which == "rule_b":                                   # list by lowest free disk, naming Disk first then the PC's last issues
            return self.on_list(share, self.T["rk_b"].to_numpy()) & self.T["hD3"].to_numpy()
        raise ValueError(which)

    def fmt(self, v, hours=False):
        v = np.asarray(v, float)
        x = self.hrs * v if hours else v
        lo, hi = self.bt.ci(x)
        return float(x.sum()), lo, hi
