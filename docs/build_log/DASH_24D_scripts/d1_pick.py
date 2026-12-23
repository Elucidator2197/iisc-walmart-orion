"""24-D item 1: the example PC by the fixed rule, and the fix / team check against the ticket that followed. Writes reports/dash_24d/_pick.json (no PC key in it: only the rank and the saved row number).

    PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/DASH_24D_scripts/d1_pick.py

Rule (owner): on validation week 15's 1% list, in rank order, the first alert where
 (a) the PC had no ticket of the same issue in the prior 14 days (primary reading: none opened or resolved in the 14 days before the Saturday, as in 23-R; the "opened only" reading is also run),
 (b) its main reasons include a daily reading with a clear change in the 43-day window (build.clear_change, as in 23-R),
 (c) a ticket of the alerted issue followed on day 1-7 after the Saturday (primary: the ticket carries the alert's issue; the looser reading "ticket in the alert's top three issues", the page's "Ticket followed", is also run).
If none in week 15, week 14, then 13 (only run if needed).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import d_common as C  # noqa: E402

B, V4 = C.B, C.V4
ROOT = C.ROOT


def main():
    import duckdb
    from ew.dashboard import build_cache as BC
    from ew.direct_daily import features as F
    cap, A, S, cls, _ = C.load_week15()
    D, status = cap["D"], cap["status"]
    L = D.L.reset_index(drop=True)                                   # the 1% list in list order (V4.main set D.L to the list rows)
    assert len(L) == 2890 and (L["rank"].to_numpy() == np.arange(1, 2891)).all()
    day = D.day
    P, _o = BC.load_population()
    P = P[(P["opened"] < pd.Timestamp("2026-09-13"))]
    P = P[P["any_target"] & P["pc"].isin(set(L["pc_key"]))]
    by_pc = {k: g for k, g in P.groupby("pc")}
    print("weeks used: validation week", D.week_no, "Saturday-based; tickets read:", len(P), flush=True)

    def ticket_flags(pc, issue):
        g = by_pc.get(pc)
        if g is None:
            return None
        return g[g[f"t{issue}"].astype(bool)]

    def prior(pc, issue, opened_only):
        t = ticket_flags(pc, issue)
        if t is None or not len(t):
            return False
        a, b = day - pd.Timedelta(days=14), day
        hit = ((t["opened"] >= a) & (t["opened"] < b)).any()
        return bool(hit or (not opened_only and ((t["resolved"] >= a) & (t["resolved"] < b)).any()))

    def followed(pc, issue):
        t = ticket_flags(pc, issue)
        if t is None or not len(t):
            return None
        w = t[(t["opened"].dt.normalize() >= day + pd.Timedelta(days=1)) & (t["opened"].dt.normalize() <= day + pd.Timedelta(days=7))].sort_values("opened")
        return None if not len(w) else w.iloc[0]

    pcs, iss = L["pc_key"].to_numpy(dtype=object), L["issue"].to_numpy(int)
    A_ = np.array([prior(p, i, False) for p, i in zip(pcs, iss)])
    A_open = np.array([prior(p, i, True) for p, i in zip(pcs, iss)])
    C_strict_t = [followed(p, i) for p, i in zip(pcs, iss)]
    C_strict = np.array([t is not None for t in C_strict_t])
    C_loose = np.array([status[int(r)][0] == "good" for r in L["rank"]])
    print(f"(a) no same-issue ticket in 14 d: {int((~A_).sum())} of 2890 (opened-only reading {int((~A_open).sum())}); (c) ticket of the alert's issue in day 1-7: {int(C_strict.sum())}; page 'Ticket followed': {int(C_loose.sum())}", flush=True)
    variants = {"primary (a opened-or-resolved, c strict)": (~A_) & C_strict, "a opened-only, c strict": (~A_open) & C_strict, "a opened-or-resolved, c loose": (~A_) & C_loose, "a opened-only, c loose": (~A_open) & C_loose}
    union = np.flatnonzero(np.logical_or.reduce(list(variants.values())))
    print("candidates passing (a)+(c) in the union of the readings:", len(union), flush=True)

    plan = F.Plan(gap=1)
    con = duckdb.connect()
    con.execute("SET memory_limit='2GB'; SET threads=1")
    found = {}                                  # row index -> (k, series, n_days) for the first reading with a clear change
    tested = {}
    step = 50
    for a0 in range(0, len(union), step):
        idx = union[a0:a0 + step]
        chunk = L.iloc[idx].reset_index(drop=True)
        Arr = F.load_arrays(con, plan, chunk["pc_key"].to_numpy(dtype=object), day - pd.Timedelta(days=43), day - pd.Timedelta(days=1))
        for j, (ri, r) in enumerate(zip(idx, chunk.itertuples(index=False))):
            rr = chunk.iloc[j]
            ks = [k for k in (1, 2, 3) if rr[f"r{k}_input"] in plan.src]
            tested[ri] = "no daily reading among the reasons" if not ks else "no clear change"
            for k in ks:
                sn, col, _ = plan.src[rr[f"r{k}_input"]]
                v = Arr[sn][j, :, plan.cols[sn].index(col)]
                if B.clear_change(v):
                    nd = int(np.isfinite(Arr["telemetry"][j, :, 0]).sum()) if "telemetry" in Arr else 0
                    found[ri] = (k, v.copy(), nd)
                    tested[ri] = "clear change"
                    break
        done = all(any(ri in found for ri in np.flatnonzero(m) if ri <= idx[-1]) for m in variants.values())
        if done:
            break
    picks = {}
    for name, m in variants.items():
        c = [ri for ri in np.flatnonzero(m) if ri in found]
        picks[name] = int(c[0]) if c else None
    print({k: (None if v is None else v + 1) for k, v in picks.items()}, "(list ranks)", flush=True)
    if picks["primary (a opened-or-resolved, c strict)"] is None:
        print("NO week-15 alert meets (a)-(c): run weeks 14 and 13")
        return 3
    ri = picks["primary (a opened-or-resolved, c strict)"]
    r = L.iloc[ri]
    k, v, nd = found[ri]
    # skipped-alerts counts above the pick (why earlier alerts were passed over)
    above = np.arange(ri)
    why = {"fails (a): same-issue ticket in prior 14 d": int(A_[above].sum()), "passes (a), no ticket of the alert's issue on day 1-7 (c)": int((~A_[above] & ~C_strict[above]).sum()),
           "passes (a)+(c), fails (b)": int((~A_[above] & C_strict[above]).sum())}
    # ---- the ticket that followed and the saved labels
    tk_row = C_strict_t[ri]
    vt = pd.read_parquet(ROOT / "results" / "final_v1" / "kg" / "validation_tickets.parquet")
    vt = vt[vt["s"] == day].set_index("tk")
    lab_fix = lab_team = None
    hit_rows = vt.loc[[tk_row["tk"]]] if tk_row["tk"] in vt.index else None
    if hit_rows is not None:
        lab_fix, lab_team = int(hit_rows["true_fixtype"].iloc[0]), int(hit_rows["true_team"].iloc[0])
    kidx = pd.Series(np.arange(len(A)), index=pd.MultiIndex.from_frame(A[["pc_key", "issue"]]))
    ai = int(kidx.loc[(r["pc_key"], int(r["issue"]))])
    order = np.argsort(-S[ai], kind="stable")
    real = [int(o) for o in order if cls[o] not in V4.NON_FIX][:3]
    teams = json.loads((V4.RES / "alerts_w15_all_classes.json").read_text())["team"]
    St = np.load(V4.RES / "alerts_w15_all_team_scores.npy")
    tord = np.argsort(-St[ai], kind="stable")[:3]
    out = {"week": int(D.week_no), "rank": int(r["rank"]), "row": int(ri), "issue": B.FULL_SHOWN[int(r["issue"])], "issue_index": int(r["issue"]), "reason_position": k,
           "reading_meaning": str(r[f"r{k}_meaning"]), "n_days_with_a_reading": nd, "series": [None if not np.isfinite(x) else float(x) for x in v],
           "ticket_label_fix_index": lab_fix, "ticket_label_team_index": lab_team,
           "ticket_fix_code": (cls[lab_fix] if lab_fix is not None and lab_fix >= 0 else None), "ticket_label_known_fix": bool(lab_fix is not None and lab_fix >= 0), "ticket_label_known_team": bool(lab_team is not None and lab_team >= 0),
           "ticket_fix_is_note_only": bool(lab_fix is not None and lab_fix >= 0 and cls[lab_fix] in C.NOTE_ONLY), "ticket_day_after_saturday": int((tk_row["opened"].normalize() - day).days),
           "ranker_real_fix_codes_top3": [cls[o] for o in real], "ranker_real_fix_places": [int(np.flatnonzero(order == o)[0]) + 1 for o in real], "ranker_raw_top3_codes": [cls[o] for o in order[:3]],
           "fix_right_at_1": bool(lab_fix is not None and lab_fix >= 0 and real[0] == lab_fix), "fix_right_at_3": bool(lab_fix is not None and lab_fix >= 0 and lab_fix in real),
           "fix_right_at_1_raw_order": bool(lab_fix is not None and lab_fix >= 0 and int(order[0]) == lab_fix), "fix_right_at_3_raw_order": bool(lab_fix is not None and lab_fix >= 0 and lab_fix in [int(o) for o in order[:3]]),
           "team_right_at_1": bool(lab_team is not None and lab_team >= 0 and int(tord[0]) == lab_team), "team_right_at_3": bool(lab_team is not None and lab_team >= 0 and lab_team in [int(o) for o in tord]),
           "skipped_above_pick": why, "variant_picks_list_rank": {kk: (None if vv is None else vv + 1) for kk, vv in picks.items()},
           "counts": {"a_pass": int((~A_).sum()), "a_pass_opened_only": int((~A_open).sum()), "c_strict": int(C_strict.sum()), "c_loose": int(C_loose.sum()), "ac_union_candidates": int(len(union))}}
    (C.OUT / "_pick.json").write_text(json.dumps(out, indent=1))
    show = {kk: vv for kk, vv in out.items() if kk != "series"}
    print(json.dumps(show, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
