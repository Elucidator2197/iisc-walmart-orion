"""allpc_drop_v1: the four versions (V1 old rules / 8 issues; V2 new rules / the same 8; V3 new rules / 10; V4 new rules / the 11) on the SAME frame rows of the 21i base frame. Shared helpers.
A version changes (a) the labels of its issues, (b) which issues are fitted and offered, (c) the HISTORY inputs and the open-issue mask, which are computed from that version's tickets only."""
import copy
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(ROOT / "src"))
import numpy as np
import pandas as pd
import common2 as K
import kit as KT
import s2_frame as S2
from ew.frame_v3b import static as SC

K.FLOOR_GB = 12.0                                   # owner, 3 Nov: stop below 12 GB
S2.patch_settings(43, 22, KT.NI)
ISS = KT.ISSUES
NI = KT.NI
OLD8 = ["Slow / unresponsive", "Driver reinstall", "Crash / blue screen / restart", "Disk space / storage", "Freezing / hanging", "Wi-Fi", "Boot / power", "Battery / charger"]
OLD_IDX = [ISS.index(n) for n in OLD8]
V3_IDX = sorted(OLD_IDX + [ISS.index("Component failure"), ISS.index("Windows OS issue")])
VERS = {"V1": ("old", OLD_IDX), "V2": ("new", OLD_IDX), "V3": ("new", V3_IDX), "V4": ("new", list(range(NI)))}
DATA = ROOT / "results" / "allpc_drop_v1" / "data"
SCORES = ROOT / "results" / "allpc_drop_v1" / "scores"
NPROC = 4


def tickets():
    t = pd.read_parquet(DATA / "tickets_dual.parquet")
    return t[~t["bulk_closed"]].reset_index(drop=True)


def flags(t, kind, active):
    Fm = np.zeros((len(t), NI), bool)
    if kind == "new":
        for i in active:
            Fm[:, i] = t[f"t{i}"].to_numpy()
    else:
        for j, i in enumerate(OLD_IDX):
            Fm[:, i] = t[f"o{j}"].to_numpy()
    return Fm


def row_key(F):
    key = pd.Series(np.arange(len(F.rows)), index=pd.MultiIndex.from_arrays([F.rows["pc_key"], pd.to_datetime(F.rows["ref_day"])]))
    return key[~key.index.duplicated()]


def labels(F, t, Fm):
    r = row_key(F).reindex(pd.MultiIndex.from_arrays([t["pc"], t["sat"]])).to_numpy()
    ok = ~np.isnan(r)
    Y = np.zeros((len(F.rows), NI), np.int8)
    for i in range(NI):
        m = ok & Fm[:, i]
        Y[r[m].astype(int), i] = 1
    return Y


def long_tickets(t, Fm):
    parts = []
    for i in range(NI):
        m = Fm[:, i]
        if m.any():
            parts.append(pd.DataFrame({"pc": t.loc[m, "pc"].to_numpy(), "issue": i, "opened": t.loc[m, "opened"].to_numpy(), "resolved": t.loc[m, "resolved"].to_numpy(), "forever": t.loc[m, "open_forever"].to_numpy()}))
    return pd.concat(parts, ignore_index=True)


def tick_table(F, t, Fm):
    m = Fm.any(1)
    tm = t[m].reset_index(drop=True)
    fm = Fm[m]
    r = row_key(F).reindex(pd.MultiIndex.from_arrays([tm["pc"], tm["sat"]])).to_numpy()
    out = pd.DataFrame({"pc": tm["pc"].to_numpy(), "S": tm["sat"].to_numpy(), "row": np.where(np.isnan(r), -1, r).astype(int), "hours": tm["h"].to_numpy(float), "ptype": tm["ptype"].to_numpy(), "opened": tm["opened"].to_numpy()})
    for i in range(NI):
        out[f"t{i}"] = fm[:, i]
    out["wk"] = pd.to_datetime(out["S"]).dt.isocalendar().week.astype(int)
    return out[(out["wk"] >= 22) & (out["wk"] <= S2.LAST_WEEK)].reset_index(drop=True)


def version_frame(F, v, with_inputs=True):
    """(Fv, active): a shallow copy of the base frame with this version's labels, open mask, tickets and (with_inputs) HISTORY inputs."""
    kind, active = VERS[v]
    t = tickets()
    Fm = flags(t, kind, active)
    Fv = copy.copy(F)
    Fv.Y = labels(F, t, Fm)
    rows = F.rows.reset_index(drop=True)
    L = long_tickets(t, Fm)
    Fv.open = SC.open_matrix(rows, L)
    Fv.tick = tick_table(F, t, Fm)
    if with_inputs:
        names = S2.history_names()
        pos = [F.colpos[c] for c in names]
        hist = SC.history(rows, L)[names].to_numpy(np.float32)
        X = F.X.copy()
        X[:, pos] = hist
        Fv.X = X
        Fv._hist = (pos, hist)
    return Fv, active
