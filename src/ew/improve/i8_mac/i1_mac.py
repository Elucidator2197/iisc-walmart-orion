"""I1 (triage at ticket time) on Mac tickets, no refit (step 7): the stored scores of the I1 stage (results/improve_v2/i1: text models, stack, step-21 learned ranker; validation tickets opened W32-W36) are read and cut by the
class of the PC the ticket is tied to (registry Mac, active or retired, against Windows). Hit@1 / hit@3 of team and fix type, the tickets routed right first time (hit@1) and their hours, for the stack (the I1 model), the two text
models and the step-21 ranker; sets: the 8-issue tickets (the step-21 ticket set) and all P tickets. Nothing is fitted here; ticket text is not read."""

from __future__ import annotations

import json
from typing import Dict

import numpy as np
import pandas as pd

from ew.improve.i8_mac import rows as MR
from ew.improve.i8_mac import settings as S

IDX = {"team": "team_idx", "fix": "fix_idx"}


def ranks(s: np.ndarray) -> np.ndarray:
    return np.argsort(np.argsort(-s, axis=1, kind="stable"), axis=1)


def hit_rates(scores: np.ndarray, true: np.ndarray) -> Dict[str, np.ndarray]:
    ok = true >= 0
    r = ranks(scores)
    rt = r[np.arange(len(true)), np.where(ok, true, 0)]
    return {"h1": ok & (rt == 0), "h3": ok & (rt < 3)}


def run(log=S.log) -> pd.DataFrame:
    od = S.report_dir()
    if (od / "i1_on_mac_tickets.csv").exists():
        return pd.read_csv(od / "i1_on_mac_tickets.csv")
    d = S.root().parent / "improve_v2" / "i1"
    tk = pd.read_parquet(d / "tickets.parquet")
    mac_pcs = MR.mac_set()
    cls = np.where(tk["pc"].isin(mac_pcs), "Mac", "Windows and others")
    row_of_tk = {t: i for i, t in enumerate(tk["tk"].to_numpy())}
    hrs_all = np.where(np.isnan(tk["res_hours"].to_numpy(float)), 0.0, tk["res_hours"].to_numpy(float))
    out = []
    for kind in ("team", "fix"):
        y = tk[IDX[kind]].to_numpy(int)
        ts = np.load(d / f"textscores_{kind}.npz", allow_pickle=True)
        sk = np.load(d / f"stack_{kind}.npz", allow_pickle=True)
        lt = np.load(d / f"ltr_{kind}.npz", allow_pickle=True)
        val_i = ts["val_idx"]
        models = {"stack (the I1 model)": sk["val"], "TF-IDF + LR": ts["val_a"], "MiniLM + LR": ts["val_b"]}
        rk_rows = np.array([row_of_tk.get(t, -1) for t in lt["tk_val"]])
        rk_lab = np.where(rk_rows >= 0, y[np.maximum(rk_rows, 0)], -2)
        rk_ok = rk_lab >= 0
        vpos = {int(r): j for j, r in enumerate(val_i)}
        keep = np.array([int(r) in vpos for r in rk_rows[rk_ok]])
        A_rows = rk_rows[rk_ok][keep]
        A_j = np.array([vpos[int(r)] for r in A_rows])
        rk_h = hit_rates(lt["score_val"], rk_lab)
        rk_hA = {k: v[rk_ok][keep] for k, v in rk_h.items()}
        for klass in ("Mac", "Windows and others"):
            for sset in ("8 issues (the step-21 ticket set)", "all P tickets"):
                if sset.startswith("8"):
                    rows, jj = A_rows, A_j
                    m = cls[rows] == klass
                else:
                    rows, jj = val_i, np.arange(len(val_i))
                    m = (cls[rows] == klass) & (y[rows] >= 0)
                if not m.any():
                    continue
                for name, sv in list(models.items()) + [("step-21 learned ranker", None)]:
                    if name.startswith("step-21"):
                        if not sset.startswith("8"):
                            continue
                        h1, h3 = rk_hA["h1"][m], rk_hA["h3"][m]
                    else:
                        h = hit_rates(sv[jj][m], y[rows][m])
                        h1, h3 = h["h1"], h["h3"]
                    hrs = hrs_all[rows][m]
                    out.append({"target": kind, "class": klass, "tickets_set": sset, "model": name, "tickets": int(m.sum()), "hit_at_1": float(h1.mean()), "hit_at_3": float(h3.mean()),
                                "routed_right_first_time_tickets": int(h1.sum()), "routed_right_first_time_hours": float((hrs * h1).sum()), "all_hours": float(hrs.sum())})
    df = pd.DataFrame(out)
    df.to_csv(od / "i1_on_mac_tickets.csv", index=False)
    log("I1 on Mac tickets written")
    return df
