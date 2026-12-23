"""Extra inputs of improve_v1, known on the alert day S (nothing dated after 6 Sep is read):

S5  history look-backs: the HISTORY inputs hx_n{w}d__{issue} (tickets of the issue in the last w days; BASE: 7, 28 and 90 days) rebuilt with other windows (30, 90, 180 days). Same rows, same other history inputs.
L1  fleet-context inputs, per issue (8), from the tickets of the 8 issues opened before S and the change tables:
      ctx_model_n7 / n28      tickets of the issue in the last 7 / 28 days on the other PCs of the same hardware model, per 1,000 PCs of that model;
      ctx_country_n7 / n28    the same for the same country (the registry has no site field; the hostname is not used);
      ctx_cohort_share        share of the fleet that changed (installed / updated) the same driver or application as this PC in the last 7 days (the PC's largest such group; 0 when it changed nothing);
      ctx_cohort_n7           tickets of the issue in the last 7 days on the other PCs of that group, per 1,000 PCs of the group.
"""

from __future__ import annotations

import time
from datetime import timedelta
from typing import List

import duckdb
import numpy as np
import pandas as pd

from ew.core import paths
from ew.frame_v3b import settings as ST
from ew.frame_v3b import static as SC
from ew.improve_v1 import settings as S

K = S.K


# ------------------------------------------------------------------------------------------------ S5
def history_windows(rows: pd.DataFrame, L: pd.DataFrame, wins=(30, 90, 180)) -> pd.DataFrame:
    """The HISTORY inputs of frame_v3b with the look-back windows (7, 28, 90) replaced by `wins`; the columns keep the BASE names (hx_n7d, hx_n28d, hx_n90d slots) so a variant swaps values only."""
    h = SC.history(rows, L)
    rows = rows.reset_index(drop=True)
    slots = (7, 28, 90)
    for slot, w in zip(slots, wins):
        for i in range(K):
            h[f"hx_n{slot}d__{i}"] = 0.0
    for S_, idx in rows.groupby("ref_day").groups.items():
        S_ = pd.Timestamp(S_)
        idx = np.asarray(idx)
        before = L[L["opened"] < S_]
        pcs = rows.loc[idx, "pc_key"].to_numpy()
        base = pd.Series(np.arange(len(idx)), index=pcs)
        sub = before[before["pc"].isin(set(pcs))]
        for slot, w in zip(slots, wins):
            s = sub[sub["opened"] >= S_ - timedelta(days=w)]
            if len(s):
                c = s.groupby(["pc", "issue"]).size()
                r = base.reindex(c.index.get_level_values(0)).to_numpy()
                for rr, ii, v in zip(r, c.index.get_level_values(1), c.to_numpy()):
                    h.iat[int(idx[int(rr)]), h.columns.get_loc(f"hx_n{slot}d__{int(ii)}")] = v
    return h.astype(np.float32)


# ------------------------------------------------------------------------------------------------ L1
def tickets_long() -> pd.DataFrame:
    P = ST.load_population()
    t = P[P["any_target"]].copy()
    t["opened"] = pd.to_datetime(t["opened"])
    parts = []
    for i in range(K):
        x = t[t[f"t{i}"].astype(bool)]
        parts.append(pd.DataFrame({"pc_key": x["pc"].to_numpy(), "issue": i, "opened": x["opened"].to_numpy()}))
    return pd.concat(parts, ignore_index=True)


def registry() -> pd.DataFrame:
    r = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model", "country", "in_population"])
    r = r[r["in_population"]].drop_duplicates("pc_key")
    r["model"] = r["model"].fillna("unknown")
    r["country"] = r["country"].fillna("unknown")
    return r


def _group_counts(tl: pd.DataFrame, reg: pd.DataFrame, key: str, S_: pd.Timestamp, days: int) -> np.ndarray:
    """[groups, 8]: tickets of each issue opened in [S - days, S) on the PCs of each group value of `key`."""
    sub = tl[(tl["opened"] >= S_ - timedelta(days=days)) & (tl["opened"] < S_)].merge(reg[["pc_key", key]], on="pc_key", how="inner")
    return sub.groupby([key, "issue"]).size().unstack(fill_value=0).reindex(columns=range(K), fill_value=0)


def context_features(rows: pd.DataFrame, log=S.log) -> pd.DataFrame:
    t0 = time.time()
    rows = rows.reset_index(drop=True)
    tl = tickets_long()
    reg = registry()
    n_in = {k: reg.groupby(k).size() for k in ("model", "country")}
    meta = rows[["pc_key"]].merge(reg, on="pc_key", how="left")
    names = [f"ctx_model_n7__{i}" for i in range(K)] + [f"ctx_model_n28__{i}" for i in range(K)] + [f"ctx_country_n7__{i}" for i in range(K)] + [f"ctx_country_n28__{i}" for i in range(K)] + \
            ["ctx_cohort_share"] + [f"ctx_cohort_n7__{i}" for i in range(K)]
    out = pd.DataFrame(0.0, index=range(len(rows)), columns=names, dtype=np.float32)
    # own tickets of the row's PC in the windows (subtracted from the group counts)
    con = duckdb.connect()
    con.execute("SET memory_limit='12GB'; SET threads=8")
    lo = pd.Timestamp(rows["ref_day"].min()) - timedelta(days=8)
    hi = pd.Timestamp(rows["ref_day"].max())
    r = paths.get_root() / "data" / "features"
    base = paths.get_root() / "data" / "incoming" / "fleet_names"
    hk = SC.host_map()
    hmap = pd.DataFrame({"host": hk.index, "pc_key": hk.to_numpy()})
    con.register("hmap", hmap)
    con.execute(f"""CREATE TEMP TABLE chg AS
        SELECT pc_key, CAST(date AS DATE) AS d, unnest(string_split(changed_names, '|')) AS nm FROM read_parquet('{r / 'backfill_vpn2_tables' / 'apps_changes.parquet'}') WHERE CAST(date AS DATE) BETWEEN DATE '{lo.date()}' AND DATE '{(hi - timedelta(days=1)).date()}'
        UNION ALL SELECT pc_key, CAST(date AS DATE), unnest(string_split(changed_names, '|')) FROM read_parquet('{r / 'backfill_vpn1_tables' / 'drivers_changes.parquet'}') WHERE CAST(date AS DATE) BETWEEN DATE '{lo.date()}' AND DATE '{(hi - timedelta(days=1)).date()}'
        UNION ALL SELECT h.pc_key, CAST(c.date AS DATE), unnest(string_split(c.changed_names, '|')) FROM read_parquet('{base / 'drivers_changes.parquet'}') c JOIN hmap h ON h.host = c.host WHERE CAST(c.date AS DATE) BETWEEN DATE '{lo.date()}' AND DATE '{(hi - timedelta(days=1)).date()}'""")
    con.register("tl_df", tl)
    con.execute("CREATE TEMP TABLE tl AS SELECT pc_key, issue, CAST(opened AS TIMESTAMP) AS opened FROM tl_df")
    for S_, idx in rows.groupby("ref_day").groups.items():
        S_ = pd.Timestamp(S_)
        idx = np.asarray(idx)
        pcs = rows.loc[idx, "pc_key"].to_numpy()
        own7 = tl[(tl["opened"] >= S_ - timedelta(days=7)) & (tl["opened"] < S_) & tl["pc_key"].isin(set(pcs))].groupby(["pc_key", "issue"]).size().unstack(fill_value=0).reindex(columns=range(K), fill_value=0)
        own28 = tl[(tl["opened"] >= S_ - timedelta(days=28)) & (tl["opened"] < S_) & tl["pc_key"].isin(set(pcs))].groupby(["pc_key", "issue"]).size().unstack(fill_value=0).reindex(columns=range(K), fill_value=0)
        o7 = own7.reindex(pcs, fill_value=0).to_numpy(float)
        o28 = own28.reindex(pcs, fill_value=0).to_numpy(float)
        for key in ("model", "country"):
            g = meta.loc[idx, key].to_numpy()
            for days, tag, own in ((7, "n7", o7), (28, "n28", o28)):
                cnt = _group_counts(tl, reg, key, S_, days).reindex(g).fillna(0).to_numpy(float) - own
                n = n_in[key].reindex(g).fillna(1).to_numpy(float)
                for i in range(K):
                    out.iloc[idx, out.columns.get_loc(f"ctx_{key}_{tag}__{i}")] = np.maximum(cnt[:, i], 0) / np.maximum(n - 1, 1) * 1000.0
        # cohort: the largest group of PCs that changed the same name in [S-7, S)
        con.execute(f"CREATE OR REPLACE TEMP TABLE w AS SELECT DISTINCT pc_key, nm FROM chg WHERE d >= DATE '{(S_ - timedelta(days=7)).date()}' AND d < DATE '{S_.date()}'")
        con.execute("CREATE OR REPLACE TEMP TABLE sz AS SELECT nm, count(*) AS n FROM w GROUP BY nm")
        con.execute("CREATE OR REPLACE TEMP TABLE top AS SELECT w.pc_key, arg_max(w.nm, sz.n) AS nm, max(sz.n) AS n FROM w JOIN sz USING (nm) GROUP BY w.pc_key")
        con.execute(f"""CREATE OR REPLACE TEMP TABLE ct AS SELECT w.nm, tl.issue, count(*) AS c FROM w JOIN tl ON tl.pc_key = w.pc_key AND tl.opened >= TIMESTAMP '{(S_ - timedelta(days=7)).date()}' AND tl.opened < TIMESTAMP '{S_.date()}'
                        WHERE w.nm IN (SELECT nm FROM top) GROUP BY 1, 2""")
        top = con.execute("SELECT * FROM top").df().set_index("pc_key")
        ct = con.execute("SELECT * FROM ct").df().pivot_table(index="nm", columns="issue", values="c", fill_value=0).reindex(columns=range(K), fill_value=0)
        t_ = top.reindex(pcs)
        has = t_["n"].notna().to_numpy()
        share = np.where(has, t_["n"].to_numpy(float) / max(len(reg), 1), 0.0)
        out.iloc[idx, out.columns.get_loc("ctx_cohort_share")] = share
        cnt = ct.reindex(t_["nm"].to_numpy()).fillna(0).to_numpy(float) - o7
        n = np.where(has, t_["n"].to_numpy(float), 1.0)
        for i in range(K):
            out.iloc[idx, out.columns.get_loc(f"ctx_cohort_n7__{i}")] = np.where(has, np.maximum(cnt[:, i], 0) / np.maximum(n - 1, 1) * 1000.0, 0.0)
        log(f"  context inputs {S_.date()}: {len(idx):,} rows ({time.time() - t0:.0f} s)")
    return out.astype(np.float32)
