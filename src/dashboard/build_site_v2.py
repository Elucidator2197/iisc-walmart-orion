"""Step 25-C: the dashboard site with the reasons of test weeks 16-18. New file; build_site.py (25-B), build_v6.py and the earlier builds are imported, not changed.

    PYTHONPATH=src nice -n 19 .venv/bin/python -m dashboard.build_site_v2     # rewrites dashboard_site/ and writes reports/p_25c/{per_week.csv, site_build_info.json, controls_site_v2.json}

It is build_site.py plus the test-week reasons: for weeks 16-18 the "Main reason" column and the "Reading:" line, the clickable rows (a row opens only when one of its three reasons is a daily reading, as in weeks 11-15) and
the PC of the thesis rule (page 2) come from reports/p_25c/why_test_weeks.parquet (written by docs/build_log/P_25C_scripts/e1_reasons.py after its week-15 control passed). Weeks 11-15 go through the same code as in
build_site.py, in the same order, before the read caps are lifted for the test weeks; their data files must come out byte for byte as in the 25-B site (checked by docs/build_log/P_25C_scripts/c1_checks.py).
Nothing is trained, tuned or scored here.

Test-week inputs added to the lists (all from saved files): the three reasons (why_test_weeks.parquet), the calibrated chance of each of the eight issues (results/final_v1/scores/test_v2, the saved test scores) and the
tickets of the PC in the 90 days before the Saturday (ticket population of ew.dashboard.build_cache, the same count as results/dashboard/lists.parquet; reproduced for week 15 as a control).
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import List, Optional

import numpy as np
import pandas as pd

from dashboard import build as B
from dashboard import build_site as BS
from dashboard import build_v6 as V6

ROOT = B.ROOT
SITE = BS.SITE
REP25B = ROOT / "reports" / "p_25b"
REP = ROOT / "reports" / "p_25c"
WHY = REP / "why_test_weeks.parquet"
VAL_NO, TEST_NO, KIND = BS.VAL_NO, BS.TEST_NO, BS.KIND
FIELDS = ["input", "meaning", "group", "value", "fleet", "is_yes_no", "push"]
log = BS.log

OLD_NO_EXAMPLE_JS = "esc(W.kind==='Test'?C.no_example_test:C.no_example)"
README_OLD_USE = "A row whose saved data lacks the reasons or the daily readings cannot be opened (test weeks 16-18 have no saved reasons)."
README_NEW_USE = ("A row whose reasons contain no daily reading cannot be opened (35% to 40% of the rows, depending on the week); it looks like the others. "
                  "Weeks 16-18 follow the same rules as weeks 11-15.")
README_OLD_REBUILD = """From the project folder (reads saved files only; needs the scores of `reports/p_25b/scores/`, written by `docs/build_log/P_25B_scripts/s1_score.py`, and refuses to run when its controls did not pass):

    PYTHONPATH=src nice -n 19 .venv/bin/python -m dashboard.build_site
"""
README_NEW_REBUILD = """From the project folder (reads saved files only; needs the scores of `reports/p_25b/scores/`, written by `docs/build_log/P_25B_scripts/s1_score.py`, and the test-week reasons of
`reports/p_25c/why_test_weeks.parquet`, written by `docs/build_log/P_25C_scripts/e1_reasons.py`; refuses to run when the controls of either did not pass):

    PYTHONPATH=src nice -n 19 .venv/bin/python -m dashboard.build_site_v2

## Reasons in the test weeks

The reasons of weeks 16-18 are computed like those of weeks 11-15 (the same boosters and the same Shapley method). The one difference is the "typical value" in brackets after a reading, for example "on 12% of PCs" or
"most PCs: 3.2 days": in weeks 11-15 it is the median of a weighted sample of that week, in weeks 16-18 it is the median over all PCs scored that week (the sample does not exist for the test weeks).
"""


# ------------------------------------------------------------------------------------------------ the test-week inputs
def test_scores_all() -> pd.DataFrame:
    sc = pd.concat([pd.read_parquet(p) for p in sorted((ROOT / "results" / "final_v1" / "scores" / "test_v2").glob("chunk*.parquet"))], ignore_index=True)
    sc["day"] = pd.to_datetime(sc["day"]).astype("datetime64[ns]")
    return sc


def tickets_90d(P: pd.DataFrame, keys: np.ndarray, day: pd.Timestamp):
    """The count of build_cache.py: tickets opened in the 90 days before the Saturday, all and with one of the eight issues."""
    pt = P[P["pc"].isin(set(keys))][["pc", "opened", "any_target"]]
    x = pt[(pt["opened"] >= day - pd.Timedelta(days=90)) & (pt["opened"] < day)]
    n_all, n_8 = x.groupby("pc").size(), x[x["any_target"]].groupby("pc").size()
    return n_all.reindex(keys).fillna(0).to_numpy().astype(np.int16), n_8.reindex(keys).fillna(0).to_numpy().astype(np.int16)


def test_week_list(no: int, t: dict, why: pd.DataFrame, sc_all: pd.DataFrame, P: pd.DataFrame, mask: dict, chassis_of: dict):
    """The 1% list of a test week as the 25-B site had it, plus the reasons, the eight chances and the tickets in 90 days. A PC whose model is not in the registry gets one placeholder per chassis, shown as 'Unknown model'."""
    L = pd.DataFrame({"pc_key": t["pc_key"], "issue": t["issue"], "rank": np.arange(1, t["n"] + 1)})
    L["score"] = t["chance"]
    unk = [not (isinstance(m, str) and m in mask) for m in t["model"]]
    chs = [c if isinstance(c, str) else "PC" for c in t["chassis_reg"]]
    L["model"] = [f"(unknown model)|{c}" if u else m for m, c, u in zip(t["model"], chs, unk)]
    L["chassis"] = t["chassis_reg"]
    mask2, chassis2 = dict(mask), dict(chassis_of)
    for m, c in zip(L["model"], chs):
        if m.startswith("(unknown model)|"):
            mask2[m], chassis2[m] = "Unknown model", c
    w = why[why["week"] == no].set_index(["pc_key", "issue"])
    assert w.index.is_unique and len(w) == t["n"], (no, len(w), t["n"])
    j = w.reindex(pd.MultiIndex.from_frame(L[["pc_key", "issue"]]))
    assert j["reason1_input"].notna().all(), f"week {no}: an alert has no saved reason"
    for k in (1, 2, 3):
        for f in FIELDS:
            col = j[f"reason{k}_{f}"].reset_index(drop=True)
            L[f"r{k}_{f}"] = col.astype(np.float32) if f in ("value", "fleet", "push") else col
    sc = sc_all[sc_all["day"] == t["day"]].set_index("pc_key").loc[t["pc_key"]]
    for k in range(8):
        L[f"p{k}"] = sc[f"p7d_issue{k}"].to_numpy(np.float32)
    L["tickets_90d"], L["tickets_90d_8"] = tickets_90d(P, t["pc_key"], t["day"])
    return L, mask2, chassis2


def row_test(W: BS.SiteWeek, ctx: V6.Ctx, i: int) -> dict:
    """A test-week alert with its reasons: the 25-B cells (list, chance, issue, fix, team, outcome) and the reason cells by the rule of V6.WeekRows.row."""
    x = W.row_no_reason(ctx, i)
    r = W.L.iloc[i]
    sec = None
    if not ctx.daily(r["r1_input"]):
        for k in (2, 3):
            if pd.notna(r[f"r{k}_meaning"]) and ctx.daily(r[f"r{k}_input"]):
                sec = V6.reason_line(ctx, W.n_hist, r, k)
                break
    x["reason"], x["reading"] = V6.reason_line(ctx, W.n_hist, r, 1), sec
    return x


def row_arrays_test(ctx: V6.Ctx, W: BS.SiteWeek, it, pcref: dict) -> list:
    """BS.row_arrays for a test week with reasons."""
    from dashboard import build as B_
    rows = []
    for i in range(len(W.L)):
        x = row_test(W, ctx, i)
        step = B_.FIX_NAMES.get(x["fix_code"], x["fix_code"]) if x["fix_code"] else None
        rows.append([x["rank"], it(x["chassis"]), it(x["model_mask"]), it(x["issue"]), it(x["chance_txt"]), it(x["reason"]), it(x["reading"]), it(x["fix_txt"]), it(x["team"]), it(x["status"]),
                     1 if x["status_kind"] == "good" else 0, x["issue_index"], it(step), pcref.get(i, -1)])
    return rows


def lift_caps() -> None:
    """The read-date rule the saved pipeline applies to the test Saturdays (as 25-B control (c) and the saved test scores, ew.final_v1.lift)."""
    from ew.final_v1 import settings as FINAL_S
    from ew.frame_v3b import settings as FS
    FS.LAST_READ_DAY = max(pd.Timestamp(x) for x in FINAL_S.TEST) - pd.Timedelta(days=1)
    FS.LAST_READ_WEEK = 43
    log(f"read caps lifted for the test weeks: last reading day {FS.LAST_READ_DAY.date()}, last week file W{FS.LAST_READ_WEEK}")


def patch_common() -> None:
    """The one-line message for a week without an example PC is the same for every week now (the test-week variant said the reasons were missing)."""
    p = SITE / "data" / "common.js"
    m = re.fullmatch(r"window\.ORION_COMMON=(.*);", p.read_text(encoding="utf-8"), re.S)
    c = json.loads(m.group(1))
    c.pop("no_example_test")
    BS.write_js(p, "ORION_COMMON", c)


# ------------------------------------------------------------------------------------------------ main
def main(argv: Optional[List[str]] = None) -> int:
    t0 = time.time()
    ctl = json.loads((REP25B / "controls.json").read_text())
    c15 = json.loads((REP / "control_w15.json").read_text())
    if not ctl.get("all_passed") or not c15.get("passed"):
        log("STOP: the 25-B controls or the 25-C week-15 reasons control did not pass")
        return 3
    if shutil.disk_usage(ROOT).free / 1e9 < B.MIN_FREE_GB:
        log("STOP: free disk under the floor")
        return 2
    assert OLD_NO_EXAMPLE_JS in BS.APP_JS and README_OLD_USE in BS.README and README_OLD_REBUILD in BS.README
    BS.APP_JS = BS.APP_JS.replace(OLD_NO_EXAMPLE_JS, "esc(C.no_example)")
    BS.README = BS.README.replace(README_OLD_USE, README_NEW_USE).replace(README_OLD_REBUILD, README_NEW_REBUILD)
    BS.REP = REP                                                     # write_common() keeps its temporary page files in this folder (reports/p_25c), not in 25-B's
    REP.mkdir(exist_ok=True)
    if argv and "--static-only" in argv:                              # rewrite index.html, assets/, serve.py and README.md only (the data files stay)
        BS.write_static()
        log("static files rewritten")
        return 0
    SITE.mkdir(exist_ok=True)
    for sub in ("assets", "assets/fonts", "data"):
        (SITE / sub).mkdir(exist_ok=True)
    ctx = V6.Ctx()
    args = SimpleNamespace(cache=str(ROOT / "results" / "dashboard"), numbers=str(ROOT / "reports" / "reconcile_v1"), figures=str(ROOT / "reports" / "figures_data" / "val"))
    frames = {no: V6.week_frame(iso, args) for no, iso in VAL_NO.items()}
    lists_val = {iso: frames[no][1] for no, iso in VAL_NO.items()}
    tests = BS.lists_test(ctx)
    mask = BS.mask_with_test(ctx, lists_val, tests)
    chassis_of = {m: ctx.registry.loc[ctx.registry["model"] == m, "chassis_type"].value_counts().index[0] for m in mask}
    D0 = frames[15][0]
    cls_json = json.loads((BS.SCORES / "classes.json").read_text())
    assert cls_json["fixtype"] == ctx.cls
    team_names = cls_json["team"]
    t_ix = {t: i for i, t in enumerate(D0.labels["teams"])}
    assert set(team_names) == set(D0.labels["teams"])
    teams_masked = {t: D0.teams[t_ix[t]] for t in team_names}
    from ew.dashboard import build_cache as BC
    P_all, _ = BC.load_population()
    P = P_all[P_all["opened"] < pd.Timestamp("2026-09-13")]
    why = pd.read_parquet(WHY)
    sc_all = test_scores_all()
    weeks_out, per_week, info, controls = {}, [], {}, {}
    seconds_25b = json.loads((REP25B / "scoring_info.json").read_text())["weeks"]
    # control: the two test-week inputs added here, reproduced for validation week 15 from the same saved files (the 90-day ticket count and the calibrated chances)
    L15 = frames[15][1]
    n90, n90_8 = tickets_90d(P, L15["pc_key"].to_numpy(dtype=object), D0.day)
    controls["tickets_90d_week15_equal_saved"] = bool((n90 == L15["tickets_90d"].to_numpy()).all() and (n90_8 == L15["tickets_90d_8"].to_numpy()).all())
    sv15 = pd.concat([pd.read_parquet(p) for p in sorted((ROOT / "results" / "final_v1" / "scores" / "validation_v2").glob("chunk*.parquet"))], ignore_index=True)
    sv15["day"] = pd.to_datetime(sv15["day"]).astype("datetime64[ns]")
    s15 = sv15[sv15["day"] == D0.day.to_datetime64()].set_index("pc_key").loc[L15["pc_key"].to_numpy(dtype=object)]
    dmax = float(np.abs(s15[[f"p7d_issue{k}" for k in range(8)]].to_numpy(np.float64) - L15[[f"p{k}" for k in range(8)]].to_numpy(np.float64)).max())
    controls["chances_week15_max_abs_diff_vs_saved_scores"] = dmax
    del sv15, s15
    log(f"controls of the added inputs: {controls}")
    assert controls["tickets_90d_week15_equal_saved"] and dmax < 1e-3
    lifted = False
    for no in sorted(KIND):
        tw = time.time()
        z = np.load(BS.SCORES / f"week_{no}.npz", allow_pickle=False)
        it = V6.Interner()
        if no in VAL_NO:
            W = BS.SiteWeek(ctx, no, frames[no], mask, chassis_of, z["fix"], z["team"], team_names, teams_masked)
            assert (z["pc_key"] == W.L["pc_key"].to_numpy(dtype=str)).all() and (z["issue"] == W.L["issue"].to_numpy()).all(), f"score file of week {no} is not in the order of the list"
            ser = BS.load_series(ctx, W)
            recs, pcref = [], {}
            for ri, (k, series, rep) in ser.items():
                pcref[ri] = len(recs)
                recs.append(BS.pc_record(ctx, W, ri, k, series, rep, it))
            ex_ri, ex_k, ex_series, ex_rep, ex_stats = V6.pick_example(ctx, W, P)
            example = None
            if ex_ri is not None:
                assert ex_ri in pcref and np.array_equal(np.nan_to_num(ser[ex_ri][1], nan=-1), np.nan_to_num(ex_series, nan=-1)) and ser[ex_ri][0] == ex_k, "the example PC's chart differs from the rule's pick"
                example = int(W.L["rank"].iloc[ex_ri])
            rows = BS.row_arrays(ctx, W, it, pcref, True)
            why_unclickable = {"no daily reading among the three saved reasons (no 43 daily values)": int(len(W.L) - len(ser))}
            week_info = {"example_rank": example, "example_stats": ex_stats}
        else:
            if not lifted:
                lift_caps()
                lifted = True
            t = tests[no]
            L, mask2, chassis2 = test_week_list(no, t, why, sc_all, P_all, mask, chassis_of)
            assert (z["pc_key"] == L["pc_key"].to_numpy(dtype=str)).all() and (z["issue"] == t["issue"]).all(), f"score file of week {no} is not in the order of the list"
            status = {int(rk): s for rk, s in zip(L["rank"], t["status"])}
            W = BS.SiteWeek.__new__(BS.SiteWeek)
            W.no, W.iso, W.D, W.L, W.status = no, None, SimpleNamespace(day=t["day"]), L, status
            W.ranker, W.src_word, W.mask, W.chassis_of = True, "ranker's", mask2, chassis2
            W.n_hist = int(round((t["day"] - ctx.first_ticket) / pd.Timedelta(days=1)))
            order = np.argsort(-z["fix"], axis=1, kind="stable")[:, :10]
            W.codes = [[ctx.cls[o] for o in r] for r in order]
            t3 = np.argsort(-z["team"], axis=1, kind="stable")[:, :3]
            W.teams = [[teams_masked[team_names[j]] for j in r] for r in t3]
            W.first_fix = [(V6.shown_fix(ctx, c, i) or [(None, None)])[0] for c, i in zip(W.codes, L["issue"])]
            ser = BS.load_series(ctx, W)
            recs, pcref = [], {}
            for ri, (k, series, rep) in ser.items():
                pcref[ri] = len(recs)
                recs.append(BS.pc_record(ctx, W, ri, k, series, rep, it))
            ex_ri, ex_k, ex_series, ex_rep, ex_stats = V6.pick_example(ctx, W, P_all)
            example = None
            if ex_ri is not None:
                assert ex_ri in pcref and np.array_equal(np.nan_to_num(ser[ex_ri][1], nan=-1), np.nan_to_num(ex_series, nan=-1)) and ser[ex_ri][0] == ex_k, "the example PC's chart differs from the rule's pick"
                example = int(W.L["rank"].iloc[ex_ri])
            rows = row_arrays_test(ctx, W, it, pcref)
            why_unclickable = {"no daily reading among the three reasons (no 43 daily values)": int(len(L) - len(ser))}
            week_info = {"example_rank": example, "example_stats": ex_stats}
        w = {"no": no, "kind": KIND[no], "S": it.items, "rows": rows, "pcs": recs, "example": example if example else 0}
        p = SITE / "data" / f"week_{no}.js"
        p.write_text(f"(window.ORION_WEEKS=window.ORION_WEEKS||{{}})[{no}]=" + json.dumps(w, ensure_ascii=False, separators=(",", ":")) + ";", encoding="utf-8")
        n = len(W.L)
        typical = sum(1 for c, _ in W.first_fix if c)
        per_week.append({"week": no, "kind": KIND[no], "list_size": n, "alerts_with_a_typical_fix_shown": typical, "share_typical_fix_pct": round(100 * typical / n, 1), "alerts_pointing_to_standard_steps": n - typical,
                         "share_standard_steps_pct": round(100 * (n - typical) / n, 1), "clickable_rows": len(recs), "share_clickable_pct": round(100 * len(recs) / n, 1), "example_pc_masked": (f"PC {example:,}" if example else "none met the rule"),
                         "scoring_seconds": seconds_25b[str(no)]["scoring_seconds"], "why_rows_unclickable": json.dumps(why_unclickable), "data_file_bytes": p.stat().st_size})
        info[str(no)] = {**week_info, "build_seconds": round(time.time() - tw, 1)}
        log(f"week {no}: {n:,} rows, clickable {len(recs):,}, example {per_week[-1]['example_pc_masked']}, file {p.stat().st_size / 1e6:.2f} MB, {time.time() - tw:.0f} s")
    BS.write_common()
    patch_common()
    BS.write_static()
    pd.DataFrame(per_week).to_csv(REP / "per_week.csv", index=False)
    (REP / "controls_site_v2.json").write_text(json.dumps(controls, indent=1))
    (REP / "site_build_info.json").write_text(json.dumps({"weeks": info, "seconds": round(time.time() - t0, 1)}, indent=1, default=str))
    log(f"site written to {SITE} in {time.time() - t0:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
