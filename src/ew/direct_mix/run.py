"""Stages of direct_mix_v1 (python -m ew.direct_mix <stage>): val-scores, choice-fit, choice-score, choose, validate. Heavy stages are resumable and print their estimate first."""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew.direct import measures as DM
from ew.direct_daily import alerts as AL
from ew.direct_daily import eligible as EL
from ew.direct_daily import measures as DMS
from ew.direct_daily import score as SCR
from ew.direct_mix import choice_scores as CS
from ew.direct_mix import measures as ME
from ew.direct_mix import settings as S
from ew.direct_mix import simulate as SIM
from ew.direct_mix import sources as SRC
from ew.frame_v3b import settings as FS
from ew.frame_v3b import static as SC

ISSUES = S.ISSUES
LABEL = {"weekly": "weekly A4 (Saturday list)", "daily": "daily A4, 7-day"}


def long_tickets():
    P = FS.load_population()
    return SC.long_tickets(P, SC.open_forever(P))


# ------------------------------------------------------------------------------------------------ heavy stages
def val_scores(log=S.log) -> None:
    S.redirect()
    n = len(EL.universe())
    log(f"estimate before the heavy run: scoring about 10.1 million validation PC-days with A4 (daily, 3 windows x 8 issues, with and without the recent-change inputs) and the weekly Saturday models; "
        f"about 20 to 30 min and 2 GB of disk (score store, deleted at the end); universe {n:,} PCs; free disk {S.free_gb():.1f} GB (stop under {S.FLOOR_GB:.0f} GB)")
    SCR.score_all(["A4_base", "A4_rc"])


def choice_fit(log=S.log) -> None:
    S.redirect()
    log(f"estimate before the heavy run: 16 daily fold fits (about 10 s each) and 16 weekly fold fits plus the weekly training inputs: about 8 to 15 min and under 0.1 GB of disk; free disk {S.free_gb():.1f} GB")
    d = CS.fit_daily(log)
    w = CS.fit_weekly(log)
    (S.sub("choice") / "fit_checks.json").write_text(json.dumps({"daily_max_abs_difference_to_saved_oof": d, **w}, indent=1))


def choice_score(log=S.log) -> None:
    S.redirect()
    CS.score_choice_days(log)


# ------------------------------------------------------------------------------------------------ choices on the choice weeks
def summarize(R: Dict[str, Any]) -> Dict[str, Any]:
    return {"alerts": R["alerts"], "tickets_caught": R["TOTAL"]["caught"], "hours_caught": R["TOTAL"]["hours"], **{f"caught_{i}": R[i]["caught"] for i in ISSUES}}


def choose(log=S.log) -> Dict[str, Any]:
    t0 = time.time()
    S.redirect()
    cnt, scor = EL.scorable()
    src = SRC.ChoiceSource()
    U = ME.ChoiceUniverse(scor)
    L = long_tickets()
    n_sat = SRC.n_saturday(src, scor)
    log(f"choose: choice weeks W28-W31, scorable PCs on the four Saturdays {n_sat.tolist()}; tickets in the universe {int(U.m7.sum())} (opened 12 Jul - 2 Aug), {float(U.H[U.m7].sum()):,.0f} hours")
    base = [SIM.Setup(f"weekly|{b}", "weekly", b) for b in S.BUDGETS] + [SIM.Setup(f"daily|{b}", "daily", b) for b in S.BUDGETS]
    A = SIM.simulate(base, src, L, n_sat, log)
    R = {k: ME.counts(U, v) for k, v in A.items()}
    choices: Dict[str, Any] = {"n_sat_choice": n_sat.tolist(), "tickets_choice_universe": int(U.m7.sum())}
    dec_rows, rows = [], []
    mixes: List[SIM.Setup] = []
    for b in S.BUDGETS:
        w, d = R[f"weekly|{b}"], R[f"daily|{b}"]
        cad = tuple("D" if d[i]["caught"] > w[i]["caught"] else "S" for i in ISSUES)
        share = tuple(float(x) for x in w["alerts_by_issue"] / w["alerts"])
        for k, i in enumerate(ISSUES):
            dec_rows.append({"budget": b, "issue": i, "tickets_in_universe": w[i]["scorable"], "weekly_caught": w[i]["caught"], "daily_caught": d[i]["caught"], "cadence": "daily" if cad[k] == "D" else "Saturday",
                             "weekly_list_alerts": float(w["alerts_by_issue"][k]), "budget_share": share[k]})
        choices[f"m1_{b}"] = {"cadence": list(cad), "share": list(share)}
        mixes += [SIM.Setup(f"m1|{b}", "m1", b, cadence=cad, share=share), SIM.Setup(f"m1_allSaturday|{b}", "m1", b, cadence=("S",) * S.K, share=share),
                  SIM.Setup(f"m1_allDaily|{b}", "m1", b, cadence=("D",) * S.K, share=share)]
        for x in S.X_GRID:
            mixes += [SIM.Setup(f"m2|{b}|{x}", "m2", b, x=float(x)), SIM.Setup(f"m3|{b}|{x}", "m3", b, x=float(x))]
    A2 = SIM.simulate(mixes, src, L, n_sat, log)
    R.update({k: ME.counts(U, v) for k, v in A2.items()})
    for k, r in R.items():
        parts = k.split("|")
        rows.append({"setup": k, "kind": parts[0], "budget": parts[1], "x": float(parts[2]) if len(parts) > 2 else np.nan, **summarize(r)})
    tab = pd.DataFrame(rows)
    for b in S.BUDGETS:
        for kind in ("m2", "m3"):
            g = tab[(tab["kind"] == kind) & (tab["budget"] == b)].sort_values(["tickets_caught", "x"], ascending=[False, False])
            choices[f"{kind}_{b}"] = {"x": float(g.iloc[0]["x"]), "tickets_caught_choice_weeks": float(g.iloc[0]["tickets_caught"])}
    tab["chosen"] = [("yes" if (r.kind in ("m2", "m3") and choices[f"{r.kind}_{r.budget}"]["x"] == r.x) else "") for r in tab.itertuples()]
    out = S.report_dir()
    tab.to_csv(out / "choice_weeks_all_setups.csv", index=False)
    pd.DataFrame(dec_rows).to_csv(out / "choice_weeks_m1_cadence_and_shares.csv", index=False)
    (S.root() / "choices.json").write_text(json.dumps(choices, indent=1))
    log(f"choose: done in {time.time() - t0:.0f} s; choices {json.dumps({k: v for k, v in choices.items() if k.startswith('m')})}")
    return choices


# ------------------------------------------------------------------------------------------------ validation (once per mix)
def best_daily_of_step17() -> Dict[str, str]:
    t = pd.read_csv(S.report_dir().parent / "direct_daily_v1" / "table1_tickets_caught.csv")
    t = t[(t["issue"] == "TOTAL") & (t["cadence"] == "daily") & (t["budget"].astype(str).isin(S.BUDGETS))]
    out = {}
    for b in S.BUDGETS:
        g = t[t["budget"].astype(str) == b].sort_values("tickets_caught", ascending=False).iloc[0]
        out[b] = g["setup"]
    return out


def validate(log=S.log) -> Dict[str, Any]:
    t0 = time.time()
    S.redirect()
    choices = json.loads((S.root() / "choices.json").read_text())
    cnt, scor = EL.scorable()
    src = SRC.ValSource()
    w = DM.world(1)
    U = DMS.Universe(w)
    L = long_tickets()
    n_sat = SRC.n_saturday(src, scor)
    log(f"validate: scorable PCs on the five Saturdays {n_sat.tolist()}; universe U7 {int(U.m7.sum())} tickets, {float(U.H[U.m7].sum()):,.0f} hours")
    best = best_daily_of_step17()
    log(f"best daily setup of step 17 (tickets caught, daily only): {best}")
    # baselines through the step-17 simulator itself (they must reproduce its tables), everything else through this step's simulator
    al_setups = [AL.Setup(f"weekly|A4|w7|{b}", "A4", "weekly", "w7", b) for b in S.BUDGETS]
    for b in S.BUDGETS:
        for nm in ("daily|A4_base|w7|" + b, best[b]):
            c, f, sel, bb = nm.split("|")
            if not any(x.name == nm for x in al_setups):
                al_setups.append(AL.Setup(nm, f, c, sel, bb))
    shares = {"split_pct": np.zeros(S.K)}
    A_al = AL.simulate(al_setups, src.store, src.cal, L, n_sat, shares, log)
    mine = []
    for b in S.BUDGETS:
        m1 = choices[f"m1_{b}"]
        mine += [SIM.Setup(f"weekly|{b}", "weekly", b), SIM.Setup(f"daily|{b}", "daily", b),
                 SIM.Setup(f"m1|{b}", "m1", b, cadence=tuple(m1["cadence"]), share=tuple(m1["share"])),
                 SIM.Setup(f"m2|{b}", "m2", b, x=choices[f"m2_{b}"]["x"]), SIM.Setup(f"m3|{b}", "m3", b, x=choices[f"m3_{b}"]["x"])]
    A = SIM.simulate(mine, src, L, n_sat, log)
    # the step-17 simulator and this one must agree on the two pure setups
    agree = {}
    for b in S.BUDGETS:
        for a_nm, m_nm in ((f"weekly|A4|w7|{b}", f"weekly|{b}"), (f"daily|A4_base|w7|{b}", f"daily|{b}")):
            x = A_al[a_nm].sort_values(["ad", "pc"]).reset_index(drop=True)[["pc", "issue", "ad"]]
            y = A[m_nm].sort_values(["ad", "pc"]).reset_index(drop=True)[["pc", "issue", "ad"]]
            agree[f"{a_nm} vs {m_nm}"] = bool(len(x) == len(y) and (x.to_numpy() == y.to_numpy()).all())
    log(f"agreement of the two simulators on the pure setups: {agree}")
    res: Dict[str, Dict[str, Any]] = {}
    for nm, a in A_al.items():
        res["s17|" + nm] = ME.counts(U, a)
    for nm, a in A.items():
        res[nm] = ME.counts(U, a)
    setups: List[Dict[str, Any]] = []
    base_weekly, base_daily = {}, {}
    for b in S.BUDGETS:
        base_weekly[b] = f"s17|weekly|A4|w7|{b}"
        base_daily[b] = f"s17|{best[b]}"
        setups.append({"name": f"s17|weekly|A4|w7|{b}", "label": "weekly A4 (step 17)", "budget": b, "kind": "weekly"})
        if best[b] != f"daily|A4_base|w7|{b}":
            setups.append({"name": f"s17|daily|A4_base|w7|{b}", "label": "daily A4, 7-day (step 17)", "budget": b, "kind": "daily"})
        setups.append({"name": base_daily[b], "label": f"best daily of step 17: {best[b].split('|')[1].replace('_rc', ' + recent-change').replace('_base', '')}, {'soonest of 1/3/7' if best[b].split('|')[2] == 'soonest' else '7-day'}", "budget": b, "kind": "daily"})
        m1 = choices[f"m1_{b}"]
        setups += [{"name": f"m1|{b}", "label": "M1 per-issue cadence (" + ", ".join(f"{s}:{c}" for s, c in zip(["Slow", "Freez", "Crash", "Boot", "Disk", "Driver", "Wi-Fi", "Batt"], m1["cadence"])) + ")", "budget": b, "kind": "m1"},
                   {"name": f"m2|{b}", "label": f"M2 Saturday {choices[f'm2_{b}']['x']:.0f}% + daily top-up", "budget": b, "kind": "m2"},
                   {"name": f"m3|{b}", "label": f"M3 Saturday {choices[f'm3_{b}']['x']:.0f}% + daily jumps", "budget": b, "kind": "m3"}]
    t1 = ME.table1(U, setups, res, base_weekly, base_daily)
    t2 = ME.table2(U, setups, res)
    out = S.report_dir()
    t1.to_csv(out / "table1_tickets_caught.csv", index=False)
    t2.to_csv(out / "table2_days_of_warning.csv", index=False)
    pd.DataFrame([{"setup": k, "alerts": v["alerts"], **{f"alerts_{ISSUES[i]}": v["alerts_by_issue"][i] for i in range(S.K)}} for k, v in res.items()]).to_csv(out / "alert_counts.csv", index=False)
    ctx = {"n_sat": n_sat.tolist(), "u7": int(U.m7.sum()), "u7_hours": float(U.H[U.m7].sum()), "best_daily_step17": best, "simulators_agree": agree, "choices": choices, "calibration": "last4"}
    (out / "context.json").write_text(json.dumps(ctx, indent=1))
    pd.to_pickle({k: {kk: vv for kk, vv in v.items() if kk not in ("_caught", "_warn")} for k, v in res.items()}, S.root() / "validation_counts.pkl")
    pd.to_pickle({k: v for k, v in list(A.items())}, S.root() / "validation_alerts.pkl")
    log(f"validate: tables written in {time.time() - t0:.0f} s")
    return ctx
