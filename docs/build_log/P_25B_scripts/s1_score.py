"""25-B step 2: the SAVED LTRH ranker (fix types and teams) on the whole 1% list of validation weeks 11-15 and test weeks 16-18, and the three controls. Nothing is trained, tuned or recalibrated.

Same code path as ew.final_v1.block2 / 24-E e1_score_chain.py: the extended world (kgx.world: the history-only graph of every Saturday is rebuilt from the tickets resolved before it, PCs without history are
added at query time), kgx.score (B1, B2, B3 with the saved settings, GraphH PageRank with the saved setting, the saved LightGBM LambdaRank boosters of results/kgh_v1/alerts_w15/). Validation weeks use the stored family
signals, test weeks none (as v2_test). No saved graph exists for a Saturday (only week-36 sizes), so every graph is built.

    PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/P_25B_scripts/s1_score.py

Writes only reports/p_25b/ (scores/, controls.json, s1_run.log). The final_v1 project log and the saved results are not touched.
Controls (the run stops with exit code 3 when one fails):
 (a) week 15 again: the 2,890 alerts must give the saved ranker output of results/kgh_v1/alerts_w15 (full fix and team scores, full order);
 (b) validation weeks 11-15: the ticketed alerts (alert queries of the 1% and 5% lists) recounted: right fix / right team in the top 3 against the saved per-ticket flags of reports/e2e_24e/_work/val_tickets.parquet
     (225 / 303 right fix, 332 / 486 right team) and, given the issue, against results/final_v1/kg/v2_validation_tickets.parquet;
 (c) test weeks 16-18: the same against reports/e2e_24e/_work/test_tickets.parquet and results/final_v1/kg/v2_test_primary_tickets.parquet.
"""
import json
import os
import shutil
import sys
import time
from pathlib import Path
from types import SimpleNamespace

os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
os.environ.setdefault("OMP_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[3]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from ew.final_v1 import block2 as B2  # noqa: E402
from ew.final_v1 import kgx  # noqa: E402
from ew.final_v1 import settings as FINAL_S  # noqa: E402
from ew.frame_v3b import settings as FS  # noqa: E402
from ew.kg_v2 import evaluate as E2  # noqa: E402

OUT = ROOT / "reports" / "p_25b"
SC = OUT / "scores"
SC.mkdir(parents=True, exist_ok=True)
T0 = time.time()
MIN_FREE_GB = 5.0
ALERTS = ROOT / "results" / "kgh_v1" / "alerts_w15"
E2E = ROOT / "reports" / "e2e_24e" / "_work"
FV = ROOT / "results" / "final_v1" / "kg"
VAL_ISO = {11: 32, 12: 33, 13: 34, 14: 35, 15: 36}
TEST_IDX = {16: 0, 17: 1, 18: 2}                       # index of the Saturday in test_lists5.npz
SHARE_1 = 1.0


def log(m: str) -> None:
    line = f"[{time.time() - T0:6.0f} s] {m}"
    print(line, flush=True)
    with (OUT / "s1_run.log").open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def disk() -> float:
    g = shutil.disk_usage(ROOT).free / 1e9
    assert g >= MIN_FREE_GB, f"free disk {g:.1f} GB under {MIN_FREE_GB} GB"
    return g


def lists_validation():
    """The 1% list of each validation week, in the order of the v6 pages (tie order by the raw score), from the saved lists and the saved explanation file."""
    from dashboard import build_v6 as V6
    a = SimpleNamespace(cache=str(ROOT / "results" / "dashboard"), numbers=str(ROOT / "reports" / "reconcile_v1"), figures=str(ROOT / "reports" / "figures_data" / "val"))
    out = {}
    for no, iso in VAL_ISO.items():
        D, L, status = V6.week_frame(iso, a)
        out[no] = {"pc_key": L["pc_key"].to_numpy(dtype=object), "issue": L["issue"].to_numpy(int), "day": D.day, "n": len(L)}
    return out


def lists_test():
    """The 1% list of each test week from the saved 5% lists (rank order) and the saved direct scores: the top issue of the PC (open issues masked), its calibrated chance; ties by the raw score."""
    z = np.load(E2E / "test_lists5.npz")
    out = {}
    for no, i in TEST_IDX.items():
        day = pd.Timestamp(str(z[f"sat_{i}"][0]))
        n_scored = int(z[f"n_{i}"][0])
        n1 = int(round(SHARE_1 / 100.0 * n_scored))
        keys, rank, top3 = z[f"keys_{i}"][:n1].astype(object), z[f"rank_{i}"][:n1], z[f"top3_{i}"][:n1]
        sc = pd.concat([pd.read_parquet(p) for p in sorted((ROOT / "results" / "final_v1" / "scores" / "test_v2").glob("chunk*.parquet"))], ignore_index=True)
        sc["day"] = pd.to_datetime(sc["day"]).astype("datetime64[ns]")
        sc = sc[sc["day"] == day].set_index("pc_key").loc[keys]
        iss = top3[:, 0].astype(int)
        chance = sc[[f"p7d_issue{k}" for k in range(8)]].to_numpy(np.float64)[np.arange(n1), iss]
        raw = sc[[f"raw_{k}" for k in range(8)]].to_numpy(np.float64)[np.arange(n1), iss]
        o = np.lexsort((rank, -raw, -chance))
        out[no] = {"pc_key": keys[o], "issue": iss[o], "day": day, "n": n1, "chance": chance[o], "n_scored": n_scored, "model_order_changed_by_tie_rule": int((o != np.arange(n1)).sum())}
    return out


def score(W, meta, boosters, Q, tag):
    t = time.time()
    res = kgx.score(W, Q, meta, boosters, log)
    log(f"{tag}: {len(Q):,} queries scored in {time.time() - t:.0f} s")
    return res, time.time() - t


def top_order(s):
    return np.argsort(-s, axis=1, kind="stable")


def main():
    log(f"start; free disk {disk():.1f} GB")
    meta, boosters = B2.load_models()
    W = kgx.world(now_families=True, log=log)
    fixc, teamc = list(W.target["fixtype"].classes), list(W.target["team"].classes)
    saved_cls = json.loads((ALERTS / "alerts_w15_all_classes.json").read_text())
    assert fixc == saved_cls["fixtype"] and teamc == saved_cls["team"], "classes differ from the saved ranker output"
    log("world built; classes equal the saved ones")
    LV, LT = lists_validation(), lists_test()
    controls, times, qcounts = {}, {}, {}

    # ------------------------------------------------------------------ (a) + week 15
    old = pd.read_parquet(ALERTS / "alerts_w15_all_ltrh.parquet")
    Q15 = pd.DataFrame({"pc": old["pc_key"].to_numpy(), "issue": old["issue"].to_numpy().astype(int), "day": LV[15]["day"]})
    kgx.add_pcs(W, list(Q15["pc"]), log=log)
    res15, t15 = score(W, meta, boosters, Q15, "week 15")
    sfix, steam = np.load(ALERTS / "alerts_w15_all_fix_scores.npy"), np.load(ALERTS / "alerts_w15_all_team_scores.npy")
    nf, nt = res15["fixtype"]["LTRH"], res15["team"]["LTRH"]
    a = {"alerts": int(len(Q15)),
         "fix_scores_identical": bool(np.array_equal(nf, sfix)), "fix_max_abs_difference": float(np.abs(nf - sfix).max()),
         "team_scores_identical": bool(np.array_equal(nt, steam)), "team_max_abs_difference": float(np.abs(nt - steam).max()),
         "fix_full_order_identical_alerts": int((top_order(nf) == top_order(sfix)).all(1).sum()), "team_full_order_identical_alerts": int((top_order(nt) == top_order(steam)).all(1).sum()),
         "fix_top10_identical_alerts": int((top_order(nf)[:, :10] == top_order(sfix)[:, :10]).all(1).sum()), "team_top3_identical_alerts": int((top_order(nt)[:, :3] == top_order(steam)[:, :3]).all(1).sum())}
    a["passed"] = bool(a["fix_scores_identical"] and a["team_scores_identical"] and a["fix_full_order_identical_alerts"] == len(Q15) and a["team_full_order_identical_alerts"] == len(Q15))
    controls["a_week15"] = a
    log(f"control (a) week 15: {json.dumps(a)}")
    times[15] = t15
    qcounts[15] = int(len(Q15))
    # save week 15 in the page order of v6
    ix = pd.Series(np.arange(len(Q15)), index=pd.MultiIndex.from_arrays([Q15["pc"], Q15["issue"]]))

    def save_week(no, L, res, extra=None):
        if no == 15:
            r = ix.reindex(pd.MultiIndex.from_arrays([L["pc_key"], L["issue"]])).to_numpy().astype(int)
            fx, tm = res["fixtype"]["LTRH"][r], res["team"]["LTRH"][r]
        else:
            fx, tm = res["fixtype"]["LTRH"], res["team"]["LTRH"]
        np.savez_compressed(SC / f"week_{no}.npz", pc_key=np.asarray(L["pc_key"], dtype=str), issue=np.asarray(L["issue"], dtype=np.int8), fix=fx.astype(np.float32), team=tm.astype(np.float32))
    save_week(15, LV[15], res15)

    # ------------------------------------------------------------------ validation weeks 11-14 (alerts)
    for no in (11, 12, 13, 14):
        L = LV[no]
        Q = pd.DataFrame({"pc": L["pc_key"], "issue": L["issue"], "day": L["day"]})
        kgx.add_pcs(W, list(Q["pc"]), log=log)
        res, t = score(W, meta, boosters, Q, f"week {no}")
        save_week(no, L, res)
        times[no], qcounts[no] = t, int(len(Q))

    # ------------------------------------------------------------------ (b) validation controls
    v = pd.read_parquet(E2E / "val_tickets.parquet")
    qs_e2e = v.loc[v["pred_5.0"], ["pc", "matched", "s"]].rename(columns={"matched": "issue", "s": "day"}).drop_duplicates().reset_index(drop=True)
    qs_giv = v[["pc", "first", "s"]].rename(columns={"first": "issue", "s": "day"}).drop_duplicates().reset_index(drop=True)
    Qb = pd.concat([qs_e2e, qs_giv]).drop_duplicates().reset_index(drop=True)
    Qb["day"] = pd.to_datetime(Qb["day"]).astype("datetime64[ns]")
    kgx.add_pcs(W, list(Qb["pc"]), log=log)
    resb, tb = score(W, meta, boosters, Qb, "control (b) queries")
    controls["b_validation"] = check_period("validation", v, resb, Qb, pd.read_parquet(FV / "v2_validation_tickets.parquet"), None, {"fix_1": 225, "fix_5": 303, "team_1": 332, "team_5": 486})
    log(f"control (b): {json.dumps(controls['b_validation'])}")

    # ------------------------------------------------------------------ test weeks: no family signal (as v2_test)
    # the read-date caps of the frozen feature code are lifted for the test Saturdays exactly as ew.final_v1.lift and 24-E e1_score_chain.py do (the first run of this script forgot this and differed from the saved
    # test table in one given-the-issue fix-type flag of week 18: reports/p_25b/d1_diag.json, d2_diag.json)
    FS.LAST_READ_DAY = max(pd.Timestamp(x) for x in FINAL_S.TEST) - pd.Timedelta(days=1)
    FS.LAST_READ_WEEK = 43
    B2.reset_now_families(W, False)
    for no in (16, 17, 18):
        L = LT[no]
        Q = pd.DataFrame({"pc": L["pc_key"], "issue": L["issue"], "day": L["day"]})
        kgx.add_pcs(W, list(Q["pc"]), log=log)
        res, t = score(W, meta, boosters, Q, f"week {no}")
        save_week(no, L, res)
        times[no], qcounts[no] = t, int(len(Q))
    tt = pd.read_parquet(E2E / "test_tickets.parquet")
    tt = tt[tt["wi"] < 3].reset_index(drop=True)
    qt_e2e = tt.loc[tt["pred_5.0"], ["pc", "matched", "s"]].rename(columns={"matched": "issue", "s": "day"}).drop_duplicates()
    qt_giv = tt[["pc", "first", "s"]].rename(columns={"first": "issue", "s": "day"}).drop_duplicates()
    Qc = pd.concat([qt_e2e, qt_giv]).drop_duplicates().reset_index(drop=True)
    Qc["day"] = pd.to_datetime(Qc["day"]).astype("datetime64[ns]")
    kgx.add_pcs(W, list(Qc["pc"]), log=log)
    resc, tc = score(W, meta, boosters, Qc, "control (c) queries")
    controls["c_test"] = check_period("test", tt, resc, Qc, pd.read_parquet(FV / "v2_test_primary_tickets.parquet"), None, None)
    log(f"control (c): {json.dumps(controls['c_test'])}")

    # ------------------------------------------------------------------ write
    meta_out = {"weeks": {str(n): {"alerts": LV[n]["n"] if n in LV else LT[n]["n"], "scoring_seconds": round(times[n], 1), "queries": qcounts[n]} for n in sorted(times)},
                "control_query_seconds": {"b_validation": round(tb, 1), "c_test": round(tc, 1)},
                "test_lists": {str(n): {"alerts": LT[n]["n"], "scored_pcs_that_saturday": LT[n]["n_scored"], "positions_moved_by_the_raw_score_tie_rule": LT[n]["model_order_changed_by_tie_rule"]} for n in LT},
                "fixtype_classes": fixc, "team_classes_count": len(teamc)}
    (OUT / "scoring_info.json").write_text(json.dumps(meta_out, indent=1))
    (SC / "classes.json").write_text(json.dumps({"fixtype": fixc, "team": teamc}))
    controls["all_passed"] = bool(controls["a_week15"]["passed"] and controls["b_validation"]["passed"] and controls["c_test"]["passed"])
    (OUT / "controls.json").write_text(json.dumps(controls, indent=1))
    log(f"controls passed: {controls['all_passed']}; total {time.time() - T0:.0f} s; free disk {disk():.1f} GB")
    return 0 if controls["all_passed"] else 3


def check_period(name, T, res, Q, saved_given, _unused, expected):
    """T: the saved per-ticket chain table (e2e), res: scores of Q. Recounts right fix / right team in the top 3 and compares with the saved flags and with the saved given-the-issue table."""
    qi = pd.Series(np.arange(len(Q)), index=pd.MultiIndex.from_arrays([Q["pc"], Q["issue"], pd.to_datetime(Q["day"])]))
    out = {"tickets_in_table": int(len(T))}
    ok_all = True
    for share in (1.0, 5.0):
        m = T[f"pred_{share}"].to_numpy(bool)
        idx = np.flatnonzero(m)
        r = qi.reindex(pd.MultiIndex.from_arrays([T["pc"].to_numpy()[idx], T["matched"].to_numpy()[idx], pd.to_datetime(T["s"]).to_numpy()[idx]])).to_numpy().astype(int)
        for kind, key, true_c, known_c, saved_c in (("fixtype", "fix", "true_fix", "known_fix", "okfix_all_LTRH"), ("team", "team", "true_team", "known_team", "okteam_LTRH")):
            h = E2.hit_arrays(res[kind]["LTRH"][r], T[true_c].to_numpy()[idx])["h3"]
            saved = T[saved_c].to_numpy(bool)[idx]
            right = int((h & T[known_c].to_numpy(bool)[idx]).sum())
            rec = {"predicted_tickets": int(m.sum()), "right_in_top3": right, "per_ticket_flags_identical": bool((h == saved).all()), "per_ticket_differences": int((h != saved).sum()),
                   "saved_right_in_top3": int((saved & T[known_c].to_numpy(bool)[idx]).sum())}
            if expected is not None:
                rec["expected_by_the_thesis"] = expected[f"{key}_{int(share)}"]
                rec["equals_expected"] = right == expected[f"{key}_{int(share)}"]
                ok_all &= rec["equals_expected"]
            ok_all &= rec["per_ticket_flags_identical"] and right == rec["saved_right_in_top3"]
            out[f"{key}_{share:g}pct"] = rec
    # given the issue: the saved final_v1 per-ticket table (hit at 3 and at 1 of the saved ranker, query = PC, the ticket's first issue, Saturday)
    G = saved_given.set_index("tk")
    idx = np.flatnonzero(T["tk"].isin(G.index).to_numpy())
    Tg = T.iloc[idx]
    r = qi.reindex(pd.MultiIndex.from_arrays([Tg["pc"].to_numpy(), Tg["first"].to_numpy(), pd.to_datetime(Tg["s"]).to_numpy()])).to_numpy().astype(int)
    gg = G.loc[Tg["tk"].to_numpy()]
    for kind, key in (("fixtype", "fixtype"), ("team", "team")):
        h = E2.hit_arrays(res[kind]["LTRH"][r], gg[f"true_{key}"].to_numpy())
        d3, d1 = int((h["h3"] != gg[f"h3_{key}_LTRH"].to_numpy(bool)).sum()), int((h["h1"] != gg[f"h1_{key}_LTRH"].to_numpy(bool)).sum())
        out[f"given_issue_{key}"] = {"tickets": int(len(Tg)), "hit_at_3": int(h["h3"].sum()), "saved_hit_at_3": int(gg[f"h3_{key}_LTRH"].sum()), "hit_at_3_differences": d3, "hit_at_1": int(h["h1"].sum()), "saved_hit_at_1": int(gg[f"h1_{key}_LTRH"].sum()), "hit_at_1_differences": d1}
        ok_all &= d3 == 0 and d1 == 0
    out["passed"] = bool(ok_all)
    return out


if __name__ == "__main__":
    sys.exit(main())
