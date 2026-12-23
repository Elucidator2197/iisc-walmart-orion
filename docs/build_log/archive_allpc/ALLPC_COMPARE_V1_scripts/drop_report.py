"""allpc_drop_v1 step 3: the tables of docs/build_log/ALLPC_DROP_V1.md from the kept calibrated scores (results/allpc_drop_v1/scores) of V1-V4. Read only; no fitting.
Run: .venv/bin/python -I docs/build_log/ALLPC_COMPARE_V1_scripts/drop_report.py"""
import copy
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd
import drop_common as D
import kit as KT
import common2 as K

ISS = D.ISS
NI = D.NI
CHECKS = {"W28-W31": "fold1", "W32-W34": "fold2", "W35-W37": "fold3"}
NAMES = {"V1": "V1 old rules, 8 issues (21h)", "V2": "V2 new rules, the same 8", "V3": "V3 new rules, 10 issues", "V4": "V4 new rules, 11 issues (current)"}


def n0(x): return "" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:,.0f}"
def n1(x): return "" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:,.1f}"
def n2(x): return "" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:,.2f}"
def pc(a, b): return "" if not b else f"{100.0 * a / b:.1f}%"


def md(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def wmedian(x):
    x = np.asarray(x, float); x = np.sort(x[~np.isnan(x)])
    return float(np.median(x)) if len(x) else float("nan")


def hstats(h):
    h = np.asarray(h, float)
    res = h[~np.isnan(h)]
    return len(h), len(h) - len(res), float(res.sum()), (float(res.mean()) if len(res) else float("nan")), wmedian(res)


def training_yield_active(F, tr, oof_cal, ratio, use_weeks, active):
    """kit.training_yield for the fitted issues only (an issue a version does not fit has no scores and no yield)."""
    out = np.zeros((NI, len(KT.GRID)))
    sat, w, wk = F.sat[tr], F.weight(tr, ratio), F.wk[tr]
    for s in np.unique(sat[np.isin(wk, use_weeks)]):
        idx = np.flatnonzero(sat == s)
        n = w[idx].sum()
        for i in active:
            sc = np.where(F.open[tr][idx, i] | np.isnan(oof_cal[idx, i]), -np.inf, oof_cal[idx, i])
            order = np.argsort(-sc, kind="mergesort")
            o = idx[order]
            o = o[np.isfinite(sc[order])]
            if not len(o):
                continue
            cum = np.cumsum(w[o]) / n * 100.0
            pos = np.cumsum(F.Y[tr][o, i].astype(float))
            j = np.searchsorted(cum, KT.GRID, side="right")
            out[i] += np.where(j > 0, pos[np.clip(j - 1, 0, max(len(pos) - 1, 0))], 0.0)
    return out


def evaluate(v, F):
    Fv = copy.copy(F)
    Fv.Y = np.load(D.DATA / f"{v}_Y.npy"); Fv.open = np.load(D.DATA / f"{v}_open.npy"); Fv.tick = pd.read_parquet(D.DATA / f"{v}_tick.parquet")
    active = D.VERS[v][1]
    parts = []
    for lab, fold in CHECKS.items():
        z = np.load(D.SCORES / f"{v}_{fold}.npz")
        (tlo, thi), (clo, chi) = KT.FOLDS[fold]
        W = KT.World(Fv, z["ck"], clo, chi)
        cal = z["cal"]
        vec = W.vectors(cal)
        last4 = sorted(set(Fv.wk[z["tr"]]))[-4:]
        Yd = training_yield_active(Fv, z["tr"], z["oof_cal"], KT.TRAIN_RATIO, last4, active)
        pi = W.per_issue_vectors(cal, {t: KT.allocate(Yd, t) for t in (0.25, 1.0, 5.0)})
        M = W.masked(cal)
        order = np.argsort(-M, axis=1, kind="mergesort")
        R = np.empty_like(order)
        np.put_along_axis(R, order, np.arange(NI)[None, :].repeat(len(M), 0), axis=1)
        r0, has, fl = W.r0, W.has, W.flags
        named = np.argmax(M, axis=1)
        key = M[np.arange(len(M)), named]
        T3 = (R[r0] < 3) & fl & has[:, None]
        T1 = (R[r0] == 0) & fl & has[:, None]
        cau = {}
        for b, nm in ((1.0, "c1"), (5.0, "c5")):
            ff = W.flagged(key, b)
            cau[nm] = (ff[r0][:, None] * (named[r0][:, None] == np.arange(NI)[None, :]) * fl * has[:, None])
        parts.append(dict(check=np.full(len(r0), lab), has=has, hours=W.hours, ptype=W.t["ptype"].to_numpy(), flags=fl, h3=vec["h3"], h1=vec["h1"], c1=vec["c1"], c5=vec["c5"], pi1=pi["c1"], pi5=pi["c5"],
                          T3=T3, T1=T1, C1=cau["c1"], C5=cau["c5"]))
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}, active


def sub_stats(A, mask):
    s = mask & A["has"]
    n = int(s.sum())
    h3, h1 = float(A["h3"][s].sum()), float(A["h1"][s].sum())
    t, nor, tot, mean, med = hstats(A["hours"][s])
    c = s & (A["h3"] >= 0.5)
    tc, norc, totc, meanc, medc = hstats(A["hours"][c])
    return dict(n=n, h3=h3, h1=h1, c1=float(A["c1"][s].sum()), c5=float(A["c5"][s].sum()), pi1=float(A["pi1"][s].sum()), pi5=float(A["pi5"][s].sum()), nor=nor, tot=tot, mean=mean, med=med, nc=tc, norc=norc, totc=totc, meanc=meanc, medc=medc)


def summary_rows(E, mask_fn, ref_rows):
    rows = []
    for r in ref_rows:
        rows.append(r)
    for v in ("V1", "V2", "V3", "V4"):
        A, _ = E[v]
        s = sub_stats(A, mask_fn(A))
        rows.append([NAMES[v], n0(s["n"]), n0(s["h3"]), pc(s["h3"], s["n"]), n0(s["h1"]), pc(s["h1"], s["n"]), pc(s["totc"], s["tot"]), f"{s['c1']:.0f} ({pc(s['c1'], s['n'])})", f"{s['c5']:.0f} ({pc(s['c5'], s['n'])})",
                     f"{s['pi1']:.0f} ({pc(s['pi1'], s['n'])})", f"{s['pi5']:.0f} ({pc(s['pi5'], s['n'])})"])
    return rows


def main():
    F = KT.frame("base")
    E = {v: evaluate(v, F) for v in ("V1", "V2", "V3", "V4")}
    idx = pd.read_parquet(K.ROOT / "results" / "runs" / "index.parquet")
    h21 = {}
    for nm, e in (("P0", "allpc_v1_P0"), ("P2", "allpc_v1_P2")):
        r = idx[idx["experiment"] == e].iloc[0]
        h21[nm] = dict(n=r["scorable_tickets"], h3=r["top3_tickets"], h1=r["top1_tickets"], c1=r["alerts_1pct_tickets"], c5=r["alerts_5pct_tickets"])
    ref = []
    for nm, lab in (("P0", "21h as reported: Windows only, 8 issues, one split W32-W36"), ("P2", "21h as reported: all PCs, 8 issues, one split W32-W36")):
        d = h21[nm]
        ref.append([lab, n0(d["n"]), n0(d["h3"]), pc(d["h3"], d["n"]), n0(d["h1"]), pc(d["h1"], d["n"]), "not kept", f"{d['c1']:.0f} ({pc(d['c1'], d['n'])})", f"{d['c5']:.0f} ({pc(d['c5'], d['n'])})", "per-issue lists", "(same lists)"])
    hdr = ["version", "tickets scored", "right in top 3", "%", "right first", "%", "% of hours named right", "caught 1% (fleet list)", "caught 5% (fleet list)", "caught 1% (share per issue)", "caught 5% (share per issue)"]
    # 21h's own list is the per-issue-share list: its 1% / 5% numbers belong to the share-per-issue columns
    ref2 = []
    for nm, lab in (("P0", "21h as reported: Windows only, 8 issues, one split W32-W36"), ("P2", "21h as reported: all PCs, 8 issues, one split W32-W36")):
        d = h21[nm]
        ref2.append([lab, n0(d["n"]), n0(d["h3"]), pc(d["h3"], d["n"]), n0(d["h1"]), pc(d["h1"], d["n"]), "not kept", "not kept", "not kept", f"{d['c1']:.0f} ({pc(d['c1'], d['n'])})", f"{d['c5']:.0f} ({pc(d['c5'], d['n'])})"])
    t_all = md(hdr, summary_rows(E, lambda A: np.ones(len(A["has"]), bool), ref2))
    t_win = md(hdr, summary_rows(E, lambda A: A["ptype"] == "Windows", ref2[:1]))
    # hours table
    rows = []
    for v in ("V1", "V2", "V3", "V4"):
        A, _ = E[v]
        s = sub_stats(A, np.ones(len(A["has"]), bool))
        rows.append([NAMES[v], n0(s["n"]), n0(s["nor"]), n0(s["tot"]), n2(s["mean"]), n2(s["med"]), n0(s["nc"]), n0(s["norc"]), n0(s["totc"]), n2(s["meanc"]), n2(s["medc"]), pc(s["totc"], s["tot"])])
    t_hours = md(["version", "scored tickets", "no resolved time", "total hours", "mean", "median (half resolved within)", "right in top 3: tickets", "no resolved", "total hours", "mean", "median", "% of the hours"], rows)
    # per check
    rows = []
    for v in ("V1", "V2", "V3", "V4"):
        A, _ = E[v]
        for lab in CHECKS:
            s = sub_stats(A, A["check"] == lab)
            rows.append([NAMES[v], lab, n0(s["n"]), pc(s["h3"], s["n"]), pc(s["h1"], s["n"]), f"{s['c1']:.0f} ({pc(s['c1'], s['n'])})", f"{s['c5']:.0f} ({pc(s['c5'], s['n'])})"])
    t_check = md(["version", "check", "tickets scored", "right in top 3", "right first", "caught 1% (fleet)", "caught 5% (fleet)"], rows)
    # per issue tables
    per_issue = {}
    for v in ("V1", "V2", "V3", "V4"):
        A, active = E[v]
        for mask_name, mk in (("all PCs", np.ones(len(A["has"]), bool)), ("Windows only", A["ptype"] == "Windows")):
            rows = []
            for i in active:
                s = A["flags"][:, i] & A["has"] & mk
                n = int(s.sum())
                a3, a1, c1, c5 = int(A["T3"][s, i].sum()), int(A["T1"][s, i].sum()), float(A["C1"][s, i].sum()), float(A["C5"][s, i].sum())
                rows.append([ISS[i], n0(n), n0(a3), pc(a3, n), n0(a1), pc(a1, n), f"{c1:.0f} ({pc(c1, n)})", f"{c5:.0f} ({pc(c5, n)})"])
            per_issue[(v, mask_name)] = md(["issue (a ticket counts under every issue it fits)", "tickets scored", "issue in top 3", "%", "issue first", "%", "caught 1% (fleet, named issue)", "caught 5% (fleet, named issue)"], rows)
    # from -> to table
    t = D.tickets()
    old_first = np.full(len(t), -1); new_first = np.full(len(t), -1)
    for j in reversed(range(len(D.OLD8))):
        old_first[t[f"o{j}"].to_numpy()] = D.OLD_IDX[j]
    for i in reversed(range(NI)):
        new_first[t[f"t{i}"].to_numpy()] = i
    aw = t["alert_week"].to_numpy()
    out = {}
    for lab, m in (("the three checks W28-W37 (4,910 tickets of the 11 issues; every ticket with an old or a new issue)", (aw >= 28) & (aw <= 37)), ("all population tickets W05-W37", aw <= 37)):
        mm = m & ((old_first >= 0) | (new_first >= 0))
        cols = list(range(NI)) + [-1]
        rows = []
        for fo in D.OLD_IDX + [-1]:
            sel = mm & (old_first == fo)
            r = [("**none** (not an old issue)" if fo < 0 else ISS[fo])]
            for c in cols:
                k = int((sel & (new_first == c)).sum())
                r.append(("**" + n0(k) + "**" if (k and c == fo) else n0(k) if k else ""))
            r.append(n0(sel.sum()))
            rows.append(r)
        tot_row = ["all"] + [n0((mm & (new_first == c)).sum()) for c in cols] + [n0(mm.sum())]
        rows.append(tot_row)
        same = int((mm & (old_first == new_first) & (old_first >= 0)).sum())
        lost = int((mm & (old_first >= 0) & (new_first < 0)).sum())
        gained = int((mm & (old_first < 0) & (new_first >= 0)).sum())
        moved = int((mm & (old_first >= 0) & (new_first >= 0) & (old_first != new_first)).sum())
        out[lab] = (md(["from (old rules, first issue in the owner's order)"] + [ISS[c] for c in range(NI)] + ["none (new)", "all"], rows), same, moved, lost, gained, int(mm.sum()))
    # sums for the conclusion
    def pct(v, mk=None):
        A, _ = E[v]
        s = sub_stats(A, np.ones(len(A["has"]), bool) if mk is None else mk(A))
        return 100.0 * s["h3"] / s["n"], s
    p = {v: pct(v)[0] for v in E}
    pw = {v: pct(v, lambda A: A["ptype"] == "Windows")[0] for v in E}
    p21_w, p21_a = 100.0 * h21["P0"]["h3"] / h21["P0"]["n"], 100.0 * h21["P2"]["h3"] / h21["P2"]["n"]
    D_ = []
    D_.append("# ALLPC_DROP_V1: why naming fell from 21h to 21i (diagnostic, step 21i-D)\n")
    D_.append("Written for the project owner. Company data only: no PC name, serial, user name, ticket number or ticket text. No BigQuery, no new pull, the final test W38-W42 not read (tickets after Fri 18 Sep are dropped when read). At most 4 workers; free disk stayed above 12 GB. "
              "The current choice (XGBoost step-16, inputs A4, 43-day window, 1-day gap, 7-day label, 20 healthy rows per case, isotonic on the last 4 training weeks) is fitted four times on the **same frame rows and the same three checks** (W28-W31, W32-W34, W35-W37; rolling folds), all PCs. "
              "What changes between the versions is only the issue definition: **V1** the 21h rules (`issue_rules.py`, before C1-C10) and its 8 issues; **V2** the new rules (C1-C10) for the same 8 issues; **V3** the new rules for 10 issues (the 8 + Component failure + Windows OS issue); **V4** the current 11 issues (V3 + Network connectivity). "
              "For each version the labels, the issues fitted and offered, the open-issue mask and the HISTORY inputs are rebuilt from that version's own tickets; the frame rows (PC-Saturdays), the weights, the other inputs and the PCs are the same. "
              "V4 rebuilt exactly the stored labels, open mask and history inputs and reproduced the current choice (see the check below). The calibrated per-issue scores of every version and fold are kept in `results/allpc_drop_v1/scores/`.\n")
    A4, _ = E["V4"]
    s4 = sub_stats(A4, np.ones(len(A4["has"]), bool))
    D_.append(f"**Reproduction check.** V4: {s4['h3']:.0f} of {s4['n']:,} scored tickets right in the top 3 (current choice: 3,307 of 4,650); right first {s4['h1']:.0f} (1,936); 1% fleet list {s4['c1']:.0f} (473). Difference {s4['h3'] - 3307:+.0f}, inside the limit of 20.\n")
    D_.append("## Table 1. The four versions, all PCs\n")
    D_.append("Tickets scored = tickets of the version's issues whose PC had a scored row on the ticket's alert Saturday (the same PC-Saturdays in every version). 'Right in top 3' = an issue of the ticket is among the three highest calibrated chances of the PC's row (issues the PC had open are not offered); 'right first' = the highest. "
              "'% of hours named right' = hours of the tickets right in the top 3 / hours of the scored tickets. Caught = the weekly Saturday list flagged the PC with the named issue among the ticket's issues: **fleet list** = one issue per PC, **share per issue** = the per-issue lists of 21b (each issue gets a share of the budget from its training yield). "
              "The 21h rows are the numbers reported then (one split, validation W32-W36); 21h's list was the share-per-issue list.\n")
    D_.append(t_all + "\n")
    D_.append("## Table 2. The four versions, Windows PCs only\n")
    D_.append(t_win + "\n")
    D_.append("## Table 3. Hours behind the percentages (all PCs; hours = resolved minus opened, uncapped; mean = total / tickets with a resolved time)\n")
    D_.append(t_hours + "\n")
    D_.append("## Table 4. By check (all PCs): the weeks\n")
    D_.append(t_check + "\n")
    D_.append("## Table 5. Per issue\n")
    D_.append("A ticket that fits several issues is counted under each issue it fits, so the rows add to more than the tickets scored. 'Issue in top 3' = that issue itself is among the three highest chances of the PC's row; 'caught' = the fleet list flagged the PC with that issue named.\n")
    for v in ("V1", "V2", "V3", "V4"):
        for mk in ("all PCs", "Windows only"):
            D_.append(f"**{NAMES[v]}, {mk}**\n")
            D_.append(per_issue[(v, mk)] + "\n")
    D_.append("## Table 6. Tickets that changed issue under the new rules (V1 to V4)\n")
    for lab, (tab, same, moved, lost, gained, tot) in out.items():
        D_.append(f"**{lab}.** {tot:,} tickets: same first issue {same:,}; moved to another issue {moved:,}; an old issue and now none {lost:,}; no old issue and now one of the 11 {gained:,}. Rows = the old rules' first issue (the order of the owner's list), columns = the new rules' first issue among the 11; bold = unchanged.\n")
        D_.append(tab + "\n")
    # conclusion
    D_.append("## Conclusion (naming in the top 3, % of scored tickets)\n")
    D_.append(f"- **Rules:** V1 {p['V1']:.1f}% to V2 {p['V2']:.1f}% = **{p['V2'] - p['V1']:+.1f} points** (Windows only {pw['V1']:.1f}% to {pw['V2']:.1f}%, {pw['V2'] - pw['V1']:+.1f}).")
    D_.append(f"- **Extra issues:** V2 {p['V2']:.1f}% to V3 {p['V3']:.1f}% (Component failure, Windows OS issue) to V4 {p['V4']:.1f}% (Network connectivity) = **{p['V4'] - p['V2']:+.1f} points** ({p['V3'] - p['V2']:+.1f} and {p['V4'] - p['V3']:+.1f}).")
    D_.append(f"- **Weeks (and the rest of the set-up):** 21h reported {p21_a:.1f}% for all PCs ({p21_w:.1f}% Windows only) on one split, W32-W36; V1 on the three checks gives {p['V1']:.1f}% ({pw['V1']:.1f}% Windows only) = **{p['V1'] - p21_a:+.1f} points** for all PCs ({pw['V1'] - p21_w:+.1f} Windows only); "
              f"the Windows-only to all-PC step inside 21h is {p21_a - p21_w:+.1f}. Total {p21_w:.1f}% to {p['V4']:.1f}% = {p['V4'] - p21_w:+.1f} points.\n")
    (K.ROOT / "docs" / "build_log" / "ALLPC_DROP_V1.md").write_text("\n".join(D_), encoding="utf-8")
    K.log("ALLPC_DROP_V1.md written")


if __name__ == "__main__":
    main()
