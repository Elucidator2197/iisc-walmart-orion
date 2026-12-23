"""ALLPC_FIXTYPES_V1, script c: how often the system gets the fix type and the support team right, per issue and per fix type, from the SAVED validation results of the Windows round (W32-W36,
frame_v3b world, 8 issues; step 21 / improve_v1 / improve_v2). No model is refitted: the saved score matrices of B1, B3, the learned ranker with (LTR) and without (LTRNOPR) the PageRank score, and the
saved stage-2 triage scores of I1 (stack) are read; the direct A4 naming (calibrated chances) comes from the same frame as step 21 (isotonic maps on saved out-of-fold scores, as in step 21).
Nothing of W37 or later is read. Writes reports/allpc_fixtypes_v1/table4_*.csv (aggregates only).

Run: EW_MIXED_CONTEST=mixed_v2 .venv/bin/python -I docs/build_log/ALLPC_FIXTYPES_V1_scripts/c_validation.py
"""
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("EW_MIXED_CONTEST", "mixed_v2")

import numpy as np
import pandas as pd

from ew.compare_v1 import kg as K
from ew.kg import evaluate as EV
from ew.kg_v2 import evaluate as E2

OUT = ROOT / "reports" / "allpc_fixtypes_v1"
OUT.mkdir(parents=True, exist_ok=True)
ISS8 = ["Slow / unresponsive", "Freezing / hanging", "Crash / blue screen / restart", "Boot / power", "Disk space / storage", "Driver reinstall", "Wi-Fi", "Battery / charger"]
GENERIC = ["FT01", "FT17", "FT42", "FT44", "FT47", "FT48", "FT07", "FT49", "FT50"]
KEEP = [f"FT{j:02d}" for j in range(1, 51) if f"FT{j:02d}" not in GENERIC]


def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)


def main():
    t0 = time.time()
    ctx = EV.Ctx(log)
    log(f"ctx built in {time.time() - t0:.0f} s; validation tickets {len(ctx.t):,}")
    S = ROOT / "results"
    z = np.load(S / "compare_v1" / "kg" / "reference.npz", allow_pickle=True)
    pairs0 = pd.DataFrame({"ticket": z["pair_ticket"], "issue": z["pair_issue"], "true_fixtype": z["pair_true_fixtype"], "true_team": z["pair_true_team"]})
    qk = z["pair_qk"]
    t = ctx.t
    prim = t["prim"].to_numpy()
    w = ctx.w.ctx
    H = np.where(np.isnan(w.H), 0.0, w.H)
    # saved score matrices [queries, labels]
    sc = {}
    for kind in ("fixtype", "team"):
        sc[(kind, "B1")] = np.load(S / "compare_v1" / "kg" / "scores" / f"B1_0_{kind}_V.npy")
        for m in ("B3", "LTR"):
            sc[(kind, m)] = K.chosen_scores(None, m, kind)
        sc[(kind, "LTRNOPR")] = np.load(S / "improve_v1" / "kg" / f"LTRNOPR_{kind}_V.npy")
    METH = ["B1", "B3", "LTRNOPR", "LTR"]
    NAME = {"B1": "issue popularity (B1)", "B3": "the PC's own history (B3: its last fix or team for the issue, then the hardware model)", "LTRNOPR": "learned ranker without the graph score",
            "LTR": "learned ranker with the graph score", "TRI": "stage-2 triage when the ticket opens (I1 stack)"}
    # triage scores (I1 stack, saved): rows of results/improve_v2/i1/tickets.parquet
    i1 = pd.read_parquet(S / "improve_v2" / "i1" / "tickets.parquet", columns=["tk", "fix_idx", "team_idx"])
    tri = {}
    for kind, f in (("fixtype", "stack_fix.npz"), ("team", "stack_team.npz")):
        zz = np.load(S / "improve_v2" / "i1" / f, allow_pickle=True)
        ts = np.load(S / "improve_v2" / "i1" / ("textscores_fix.npz" if kind == "fixtype" else "textscores_team.npz"), allow_pickle=True)
        tri[kind] = (zz["val"], ts["val_idx"])
    log("saved scores loaded")

    out_rows = []
    cal = ctx.F.cal[EV.ARCH["direct"]]
    ni3 = EV.named_issue(ctx, cal, 3)
    tk = t["tk"].to_numpy()
    tix = pairs0["ticket"].to_numpy()
    piss = pairs0["issue"].to_numpy()
    key = {(int(a), int(b)): k for k, (a, b) in enumerate(zip(tix, piss))}
    # the I1 stack rows of the validation tickets (positions in results/improve_v2/i1/tickets.parquet)
    for kind in ("fixtype", "team"):
        true_all = pairs0[f"true_{kind}"].to_numpy()
        given = (piss == prim[tix]) & (true_all >= 0)                   # one pair per ticket: its first issue, label known
        hit = {m: E2.hit_arrays(sc[(kind, m)][qk], true_all) for m in METH}
        flags = {m: E2.flags_for(ctx, pairs0, qk, sc[(kind, m)], kind, cal)[0] for m in METH}          # named in the top 3 and the label in the top 3 of the method for the named issue
        scores_tri, vidx = tri[kind]
        i1v = i1.iloc[vidx].reset_index(drop=True)
        lab_i1 = i1v["fix_idx" if kind == "fixtype" else "team_idx"].to_numpy()
        pos = pd.Series(np.arange(len(i1v)), index=i1v["tk"].to_numpy())
        r = pos.reindex(tk).to_numpy()
        h1_t = np.zeros(len(t), bool)
        h3_t = np.zeros(len(t), bool)
        lab_t = np.full(len(t), -3)
        ok = ~np.isnan(r)
        ri = r[ok].astype(int)
        order = np.argsort(-scores_tri[ri], axis=1, kind="stable")[:, :3]
        h1_t[ok] = order[:, 0] == lab_i1[ri]
        h3_t[ok] = (order == lab_i1[ri][:, None]).any(1)
        lab_t[ok] = lab_i1[ri]
        gi = np.flatnonzero(given)
        agree = float((lab_t[tix[gi]] == true_all[gi]).mean())
        log(f"  [{kind}] triage rows found for {float(ok.mean()):.4f} of the validation tickets; its label equals the step-21 label for {agree:.4f} of {len(gi):,} first-issue tickets")
        f_tri = np.zeros(len(t), bool)
        for t_ in np.flatnonzero(ni3 >= 0):
            if (int(t_), int(ni3[t_])) in key:
                f_tri[t_] = h3_t[t_]
        flags["TRI"] = f_tri
        hit["TRI"] = {"h1": h1_t[tix], "h3": h3_t[tix]}
        gate = w.has_row
        named_t = ni3 >= 0
        known_t = np.zeros(len(t), bool)
        known_t[tix[gi]] = True
        fix_of_t = np.full(len(t), -9)
        fx = (piss == prim[tix]) & (pairs0["true_fixtype"].to_numpy() >= 0)
        fix_of_t[tix[fx]] = pairs0["true_fixtype"].to_numpy()[fx]

        def add(group_kind, group_name, tmask):
            """tmask: validation tickets of the group (first issue, label known)."""
            pm = given & tmask[tix]
            for m in METH + ["TRI"]:
                h1 = hit[m]["h1"][pm]
                h3 = hit[m]["h3"][pm]
                sel_e = tmask & known_t & gate & named_t
                fl = flags[m] & tmask & gate
                out_rows.append({"target": kind, "group_kind": group_kind, "group": group_name, "method": m, "tickets": int(pm.sum()), "hit_at_1": float(h1.mean()), "hit_at_3": float(h3.mean()),
                                 "scorable_tickets": int((tmask & known_t & gate).sum()), "named_top3": int(sel_e.sum()), "named_top3_right_top3": int(fl.sum()), "hours_scorable": float(H[tmask & known_t & gate].sum()),
                                 "hours_named_top3": float(H[sel_e].sum()), "hours_right_top3": float(H[fl].sum())})
        add("all", "TOTAL", np.ones(len(t), bool))
        for i, nme in enumerate(ISS8):
            add("issue", nme, prim == i)
        # per fix type (the 15 largest by validation tickets): the ticket's true fix type (41 types, generic ones excluded)
        cnt = pd.Series(fix_of_t[tix[gi]]).value_counts()
        cnt = cnt[cnt.index >= 0]
        for c in cnt.index[:15]:
            add("fix type", KEEP[int(c)], fix_of_t == c)
        log(f"{kind} done")
    D = pd.DataFrame(out_rows)
    D["method_name"] = D["method"].map(NAME)
    D.to_csv(OUT / "table4_validation_windows_round.csv", index=False)
    # reproduction check against the saved step-21 / improve tables (TOTAL rows)
    for kind in ("fixtype", "team"):
        for m in METH + ["TRI"]:
            r = D[(D.target == kind) & (D.group == "TOTAL") & (D.method == m)].iloc[0]
            log(f"CHECK {kind} {m}: tickets {r.tickets}, hit@1 {r.hit_at_1:.4f}, hit@3 {r.hit_at_3:.4f}, scorable {r.scorable_tickets}, named {r.named_top3}, right {r.named_top3_right_top3}, hours {r.hours_right_top3:.0f}")
    log(f"done in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
